"""Strictly local CPU NLI diagnostic for the pinned public model revision."""
import time

from sentence_transformers import CrossEncoder
MODEL = "cross-encoder/nli-deberta-v3-small"
REVISION = "fa2804872c3b4bd748f38c0185cc85775361e735"
PAIRS = [
    ("Server A currently uses Python 3.10.", "Server A currently runs Python version 3.10."),
    ("Server A exclusively uses Python 3.10 in production.", "Server A exclusively uses Python 3.12 in production."),
    ("Server A runs Python 3.10.", "The cafeteria opens at 9 AM."),
    ("Alice is the sole manager of Payment Service.", "Bob is the sole manager of Payment Service."),
    ("Server A uses Python 3.10 in development.", "Server A uses Python 3.12 in production."),
    ("Server A does not use Python 3.12.", "Server A uses Python 3.12."),
    ("Server A used Python 3.10 in January 2026.", "Server A uses Python 3.12 in December 2026."),
]

started = time.perf_counter()
model = CrossEncoder(
    MODEL,
    device="cpu",
    revision=REVISION,
    local_files_only=True,
    trust_remote_code=False,
)
print("model", MODEL, "revision", REVISION, "load_seconds", time.perf_counter() - started)
print("labels", model.model.config.id2label)
for index, (premise, hypothesis) in enumerate(PAIRS, start=1):
    started = time.perf_counter()
    scores = model.predict([(premise, hypothesis)], apply_softmax=True)[0]
    label = model.model.config.id2label[int(scores.argmax())]
    print(index, label, scores.tolist(), "seconds", time.perf_counter() - started)
