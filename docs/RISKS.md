# Risks

| Risk | Severity/likelihood | Mitigation/fallback |
|---|---|---|
| Six-day scope | High/high | P0 first; defer P1/P2; fixed demo fixtures |
| Python 3.14/model wheels | High/medium | validate early; use supported Python env or lightweight fallback |
| NLI artifact retrieval incomplete | Medium/high | retry only with diagnosed cache/network method; use no mock inference; retain documented pending status |
| Local host alias CORS mismatch | Low/medium | permit only localhost/127.0.0.1 development aliases; test both before demo |
| Unknown RAM/GPU | Medium/medium | CPU-small models, lazy load, bounded fixtures |
| NLP false contradictions | High/medium | require structured/time/context policy; review queue |
| Ambiguous extraction | High/medium | preserve raw text; confidence; correction/review |
| Temporal bugs | High/medium | half-open intervals and focused fixtures |
| Graph inconsistency | Medium/low | derive/rebuild from SQLite |
| License/model restrictions | High/medium | verify before use; replace model |
| Demo/portal gaps | High/medium | checklist, backups, verify portal early |
| No auth on MVP | High if exposed | local-only demo; do not publicize write endpoints |
