# 0.2.5 — Compiler State & Detached Diagnostics Restoration

Built from 0.2.4; original Diagnostics icons and compact error parser recovered from 0.2.3. Diagnostics is a modeless, editor-owned native window, opened only by the user (F4, Build menu, Home and View Ribbon). Title: `filename.tex — Diagnostics — Texdillo Pad`. No dock, persisted visibility or PDF geometry manipulation.

The compile coordinator tracks document identity, context, source revision, request identity and pending manual/live builds. Candidate PDFs use independent session storage and are validated in an unattached document before being swapped into the preview. Previous PDF survives rejected or failed builds; stale output requires confirmation. Path/engine changes invalidate the context. Manual builds remain available during a build and override automatic requests. Failed builds never suppress unchanged-source retry.

HIGH-01/02/03/05 and MED-01/02 targeted; snapshot retry corrected. Native PDF lifecycle HIGH-04 remains open. Native Qt and real Fedora desktop validation required before acceptance. Remaining findings are outside scope.
