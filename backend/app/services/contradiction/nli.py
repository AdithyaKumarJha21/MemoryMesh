from __future__ import annotations

import math
import threading
import time
from pathlib import Path
from typing import Callable

import numpy as np

from app.schemas.contradiction import NliLabel, NliPrediction


class NliUnavailableError(RuntimeError):
    """Raised when a real local NLI model cannot be used."""


class NliService:
    EXPECTED_LABELS = {0: "contradiction", 1: "entailment", 2: "neutral"}

    def __init__(self, model_name: str = "cross-encoder/nli-deberta-v3-small", revision: str = "fa2804872c3b4bd748f38c0185cc85775361e735", cache_folder: str | Path = "model_cache", local_files_only: bool = True, loader: Callable | None = None):
        self.model_name, self.revision = model_name, revision
        self.cache_folder, self.local_files_only = str(cache_folder), local_files_only
        self._loader, self._model, self._lock = loader, None, threading.Lock()

    def _load(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    try:
                        if self._loader:
                            model = self._loader()
                        else:
                            from sentence_transformers import CrossEncoder
                            cache_root = Path(self.cache_folder)
                            # HF_HOME contains a `hub/` cache; CrossEncoder expects that hub directory.
                            cache_dir = cache_root / "hub" if (cache_root / "hub").exists() else cache_root
                            model = CrossEncoder(self.model_name, device="cpu", revision=self.revision, cache_folder=str(cache_dir), local_files_only=self.local_files_only, trust_remote_code=False)
                        labels = {int(key): str(value).casefold() for key, value in model.model.config.id2label.items()}
                        if labels != self.EXPECTED_LABELS:
                            raise NliUnavailableError(f"unexpected NLI label mapping: {labels}")
                        self._model = model
                    except NliUnavailableError:
                        raise
                    except Exception as error:
                        raise NliUnavailableError(f"NLI model unavailable ({self.model_name}@{self.revision}): {error}") from error
        return self._model

    def availability(self) -> tuple[bool, str | None]:
        try:
            self._load()
            return True, None
        except NliUnavailableError as error:
            return False, str(error)

    def predict(self, premise: str, hypothesis: str) -> NliPrediction:
        if not premise.strip() or not hypothesis.strip():
            raise ValueError("premise and hypothesis must not be empty")
        model = self._load()
        started = time.perf_counter()
        try:
            import torch
            with torch.no_grad():
                scores = np.asarray(model.predict([(premise, hypothesis)], apply_softmax=True)[0], dtype=float)
        except Exception as error:
            raise NliUnavailableError(f"NLI inference failed: {error}") from error
        if scores.shape != (3,) or not np.isfinite(scores).all() or np.any(scores < 0) or np.any(scores > 1) or not math.isclose(float(scores.sum()), 1.0, abs_tol=1e-4):
            raise NliUnavailableError("NLI returned invalid class scores")
        label = NliLabel(self.EXPECTED_LABELS[int(scores.argmax())])
        return NliPrediction(premise=premise, hypothesis=hypothesis, predicted_label=label, contradiction_score=float(scores[0]), entailment_score=float(scores[1]), neutral_score=float(scores[2]), model_identifier=self.model_name, model_revision=self.revision, duration_seconds=time.perf_counter() - started)

    def predict_many(self, pairs: list[tuple[str, str]], max_batch_size: int = 16) -> list[NliPrediction]:
        if len(pairs) > max_batch_size:
            raise ValueError(f"batch exceeds maximum of {max_batch_size}")
        return [self.predict(premise, hypothesis) for premise, hypothesis in pairs]
