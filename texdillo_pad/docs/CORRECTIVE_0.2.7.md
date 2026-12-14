# 0.2.7 — Build Reliability & Editor Correctness

Parent: exact 0.2.6 source SHA-256 `20c746b7791d199f710dbef59900aaa422bf2149484eb95e78774ea1215b6e39`.

- Diagnostics is a parentless, non-modal normal top-level window, explicitly owned and disposed of by its editor. It does not count towards application quit-on-last-window. Original artwork, F4, title, placements and log processing remain intact. Automatic log updates do not activate it. Actual stacking remains compositor-controlled and requires desktop validation.
- MED-03: Full Build detects Biber or BibTeX from generated controls independently of executable availability; required missing tools and unreadable controls fail the pipeline explicitly. Biber takes precedence. Quick Compile remains unchanged.
- MED-04: all 15 direct LaTeX insertion QActions follow the existing source language model; BibTeX Library and generic editing remain available.
- MED-05: System editor appearance updates via coalesced palette/style/colour-scheme events, with a recursion guard and no redundant scheme reapplication. Explicit themes remain fixed.
- MED-06: cache Python code-point count on content changes and document replacement; cursor movement uses the cache.
- LOW-01: blank-only selections are commented instead of being misclassified as already commented; mixed-selection policy is unchanged.

PDF lifecycle, preview storage, compile coordinator, preferences and artwork are frozen. Root README changes only version and the two required bibliography-tool statements. No packaging infrastructure.

Source candidate; native desktop, Qt behaviour and real TeX toolchain validation remain required before formal closure.
