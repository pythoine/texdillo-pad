# Texdillo Pad 0.1.2 — 0.0.6 Audit Closure and Test-Effectiveness Record

This record supersedes the provisional 0.1.0 closure statement. It maps every original finding from the Texdillo Pad 0.0.6 whole-source audit exactly once and distinguishes implementation closure from regression-test closure.

| Original finding | Implementation resolution | Test-effectiveness closure |
|---|---|---|
| Multi-window preference overwrite | 0.0.7 shared `PreferenceStore` with delta reconciliation | 0.0.7 behavioural merge tests |
| Command Library import truncation | 0.0.7 transactional import planning and capacity rejection | 0.0.7 limit/duplicate/conflict tests |
| External deletion/rename-away save safety | 0.0.7 explicit Save Version As / Recreate Original / Cancel flow | 0.1.2 actual Save-path Qt tests for Cancel, Recreate and Save Version As |
| Testing-language overstatement | 0.0.7 source/off-screen/live validation wording separated | 0.1.2 canonical validator separates pure, Qt, static and manual evidence |
| Python/Qt UTF-16 offset mismatch | 0.0.8 canonical `utf16_positions.py` boundary | 0.1.2 Qt cursor/find/highlighter/status integration tests |
| Replace behaved as Replace All | 0.0.8 one-match Replace and separate Replace All | 0.1.2 behavioural Qt Replace/Replace All/Undo/Unicode tests |
| Fraction/list insertion caret errors | 0.0.8 marker-based deterministic caret placement | 0.1.2 actual `QTextCursor` position tests |
| Failed compiler generations accumulated | 0.0.9 common completion-path pruning to newest three | 0.1.2 Qt compiler finalisation tests for success/failure/Biber/cancel/error plus de-duplication |
| Application source owned packaging mechanics | 0.0.9 packaging tree removed; central packaging policy established | 0.0.9 release gate rejects reintroduction |
| Packaged/frozen Documentation path assumptions | 0.0.9 packaging-independent documentation resolver | 0.1.2 source/resource/executable/install/missing/precedence tests |
| Suite routing omitted `.sty` / `.cls` | 0.0.9 routing parity with `.tex/.sty/.cls/.bib` runtime support | 0.0.9 exact manifest/runtime parity test |
| Generated cache/build debris shipped outside inventory | 0.0.9 release gate rejects caches/build debris; manifest covers shipped tree | 0.0.9 gate proven to reject generated caches |
| Package-specific Ribbon QSS omitted the Insert page | 0.0.9 package-specific QSS removed with application-owned packaging | 0.0.9 source gate verifies old packaging/QSS coupling is absent |
| AppMenu Only lacked TeX-engine selection | 0.1.0 Build → TeX Engine submenu synchronised with Ribbon/preference | 0.1.2 actual QAction/combo/preference/compiler-path and restart tests |
| Keyboard Shortcuts dialog was incomplete/manual | 0.1.0 live QAction shortcut discovery | 0.1.2 exact eligible-QAction ↔ shortcut-row parity test |
| Ribbon/AppMenu QA was predominantly static | 0.1.0 functional Qt tests introduced | 0.1.2 stronger action/persistence/scroll/wheel/touch-policy tests plus mandatory zero-skip canonical Qt validation |
| Internal documentation was stale | 0.1.0 architecture/feature/QA/release documentation reconciliation | 0.1.2 closure record and validation language reconciled |

## Acceptance meaning

The original audit is implementation-closed by 0.1.0 and regression-test-closed only when the 0.1.2 **canonical validation** passes on a PyQt6-capable host with **zero skipped Qt tests**.

A source-only validation run on a host without PyQt6 is useful development evidence but is not canonical 0.1.2 release-acceptance evidence.

Live touchscreen hardware, KDE Plasma global-menu integration and centrally produced package validation remain separate manual/integration evidence. Texdillo Pad remains experimental and has not been extensively tested across the real-world LaTeX ecosystem.


## 0.1.2 identity correction

The canonical repository is `https://github.com/pythoine/texdillo-pad/`. In 0.1.2 the repository-derived value `io.github.suite_pythoine.TexdilloPad` was recorded as the desktop identity; the Pythoine Universal metadata audit later identified that as a desktop/AppStream conflation, and 0.1.4 corrects `desktop_id` to the actual desktop basename `texdillopad`. Author/publisher/configuration ownership remains `brunonlinespace`. This metadata correction does not change the audit-remediation implementation introduced by 0.1.1.
