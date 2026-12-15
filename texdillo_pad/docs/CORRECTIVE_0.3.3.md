# 0.3.3 — Embedded Diagnostics Restoration Candidate

Exact parent: 0.3.2, SHA-256 `6a2afd75bdd3790941cfa60b092e64363407342f55b96cb7dc275004406803b9`.

- A permanent vertical splitter contains the existing document/Library workspace and a child console. Initially hidden, the pane opens using an approximately 200px allocation, subject to normal splitter constraints; its last height is remembered for this window. Dragging commits on release (`setOpaqueResize(False)`).
- The existing F4 QAction is the sole keyboard toggle. Existing Copy Log and Close controls, shared palette/highlighter, read-only text and build record ownership remain. No floating mode or new preferences.
- No Diagnostics-specific PDF suspend/resume, reload, timer or runtime reparenting. The PDF engine, compiler, coordinator, persistence and source/output engines remain unchanged.
- Historical detached-only test assertions are migrated to embedded ownership and normal resize/restore behaviour, retaining identity and isolation checks. The `test_corrective_029.py` architecture test remains byte-identical, including the reported Python 3.14 compatibility failure.
- This candidate requires actual native desktop stress validation. See QA.md and the external validation report; no milestone acceptance is claimed.
