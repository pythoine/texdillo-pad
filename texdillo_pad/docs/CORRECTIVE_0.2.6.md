# 0.2.6 — Native PDF Lifecycle Corrective

Parent: exact 0.2.5 source SHA-256 `d14d911e9443b7edc641ea668dcc687cf6dc7fdafbdcb0788126ed257cb26956`.

- One resident QPdfView; placeholder overlay does not participate in layout sizing. User view-mode visibility remains supported.
- A real empty QPdfDocument, owned by the view, replaces the active attachment before clearing; no unverified null-pointer detachment call.
- A separate candidate is checked for Ready, page count, backing file and request ownership before swap. Transient page/zoom notifications are suppressed; existing Fit Width behavior is retained.
- Retirement monitoring starts before close. Application-owned documents remain strongly held until Null; print rendering borrows the document until painting finishes. Independent storage protects active/candidate/retiring and output paths, including across modal output dialogs.
- Shutdown cancels timers, retires requests, closes Diagnostics, detaches/retires PDFs and stops the compiler. Application quit also runs resource shutdown. Unreleased preview files are intentionally left in their private temporary directory if the event loop ends before release; no timeout deletes them.
- Detached Diagnostics, artwork, compilation policy, print rendering limits, and source/runtime identities are unchanged. Root README changes version only.

HIGH-04 remains open pending actual native evidence. The empty attachment, hidden view replacement, retirement behavior and real rendering must be exercised on a Qt-capable Fedora desktop and packaged runtime. No claim of native crash resolution is made by static or pure tests alone.
