# Evaluation Plan

Baseline: conventional append-only semantic retrieval that returns top similar memories without temporal/context/provenance lifecycle resolution. Compare against MemoryMesh on a held-out, fictional, versioned infrastructure fixture set with documented labels. Split data by scenario/source to prevent duplicate leakage.

Measure duplicate precision/recall/F1, contradiction classification precision/recall/F1, temporal query correctness, context-resolution correctness, provenance completeness, explanation coverage, latency distribution, and human-review rate. Report sample size, configuration/model versions, hardware limits, failures, and confidence intervals where feasible; never claim improvement before execution. Test intentional conflicts: Python 3.10→3.12, dev vs production, future migration, weak-source contradiction, equal-source dispute, and late historical event. Fix random seeds where applicable; version fixtures/policies and save raw outputs.
