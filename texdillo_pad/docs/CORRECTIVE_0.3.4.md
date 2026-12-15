# 0.3.4 — Compact Diagnostics Presentation

Parent: exact 0.3.3, SHA-256 `2919bcf4cc67b086da5040f0104fa4d7ffeff08eebfa8be1260468eb985ab53a`.

User-approved scope: remove the metadata rows above the console; place Diagnostics and the single-line engine/build/result (including earlier-revision/context status) in the existing button row beneath it. Preserve full document and build-source paths in escaped tooltips. Status may clip on a narrow window; its complete text remains in the tooltip. Keep Copy Log and Close on the right. Use 4px margins/spacing and request 150px initial pane height; actual height is constrained by Qt layout. Existing session height memory, F4, non-opaque dragging, console font, wrapping, colours, highlighting, record identity and log copying remain unchanged.

No PDF, compiler, preference, Library or source I/O changes; no trust-policy or Python 3.14 test corrective. Public README version only. Native visual/resize checks require a Qt desktop. This is a candidate, not milestone acceptance.
