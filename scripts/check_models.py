"""Opt-in CPU model smoke test. This is not the MemoryMesh engine."""
from __future__ import annotations

import time


def main() -> int:
    try:
        import torch
        from sentence_transformers import CrossEncoder, SentenceTransformer
        from sentence_transformers import util
    except ImportError as exc:
        print(f"Model dependencies unavailable: {exc}")
        return 1

    embedding_name = "sentence-transformers/all-MiniLM-L6-v2"
    nli_name = "cross-encoder/nli-deberta-v3-small"
    examples = [
        "Server A uses Python 3.10.",
        "Server A runs Python version 3.10.",
        "Server A uses Python 3.12.",
        "The cafeteria opens at 9 AM.",
    ]
    print(f"Python/PyTorch: {torch.__version__}; CUDA available: {torch.cuda.is_available()}")
    try:
        started = time.perf_counter()
        embedder = SentenceTransformer(embedding_name, device="cpu", trust_remote_code=False)
        embeddings = embedder.encode(examples, convert_to_tensor=True)
        print(f"Embedding model: {embedding_name}")
        print(f"Embedding dimension: {embeddings.shape[-1]}")
        print(f"Embedding load+encode seconds: {time.perf_counter() - started:.3f}")
        print(f"Similarity paraphrase: {util.cos_sim(embeddings[0], embeddings[1]).item():.4f}")
        print(f"Similarity version change: {util.cos_sim(embeddings[0], embeddings[2]).item():.4f}")
        print(f"Similarity unrelated: {util.cos_sim(embeddings[0], embeddings[3]).item():.4f}")

        started = time.perf_counter()
        classifier = CrossEncoder(nli_name, device="cpu", trust_remote_code=False)
        pairs = [
            ("Server A currently runs Python 3.10.", "Server A currently uses Python version 3.10."),
            ("Server A exclusively uses Python 3.10 in production.", "Server A exclusively uses Python 3.12 in production."),
            ("Server A runs Python 3.10.", "The cafeteria opens at 9 AM."),
        ]
        scores = classifier.predict(pairs, apply_softmax=True)
        print(f"NLI model: {nli_name}")
        print(f"NLI label mapping: {classifier.model.config.id2label}")
        print(f"NLI load+predict seconds: {time.perf_counter() - started:.3f}")
        for index, score in enumerate(scores, start=1):
            best = int(score.argmax())
            print(f"Pair {index}: label={classifier.model.config.id2label.get(best, str(best))}; scores={score.tolist()}")
    except Exception as exc:  # diagnostic must report, not hide, model failures
        print(f"Model smoke test failed: {type(exc).__name__}: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
