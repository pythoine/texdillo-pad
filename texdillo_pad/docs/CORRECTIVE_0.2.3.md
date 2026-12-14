# Texdillo Pad 0.2.3 — Diagnostics / QPdfView Recovery Corrective

Fedora Portable testing reproduced the same SIGABRT in 0.2.1 and 0.2.2. The native stack remained inside `QPdfView` → `QAbstractScrollAreaPrivate::layoutChildren_helper` → `QWidgetPrivate::setVisible`, proving that the 0.2.1 resident-view overlay and 0.2.2 dock-animation suppression did not close the fault.

0.2.3 restores `pdf_preview.py` to the 0.2.0 stacked placeholder/view lifecycle, then guards the specific Diagnostics geometry transition instead of changing global window behaviour. If a ready PDF is loaded, Texdillo records page/location/zoom state and detaches the `QPdfDocument` from `QPdfView`. The dock visibility change is queued to the next event-loop turn. A bounded 50 ms geometry probe waits for two consecutive identical central/viewport samples (maximum ten probes), then reattaches the same document, restores Continuous/Single Page mode and zoom mode/factor, and jumps back to the saved page/location.

The Diagnostics title-bar close is intercepted and routed through the same guarded transition. F4, Library alphabetisation, compiler behaviour, print rendering, source editor behaviour and public README content remain otherwise unchanged.
