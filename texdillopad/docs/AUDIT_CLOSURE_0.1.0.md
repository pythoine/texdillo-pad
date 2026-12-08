# Texdillo Pad 0.1.0 — 0.0.6 Audit Closure

This record maps each finding from the Texdillo Pad 0.0.6 whole-source audit to the corrective release that closes it.

| Original finding | Resolution |
|---|---|
| Multi-window preference overwrite | 0.0.7 shared `PreferenceStore` with delta reconciliation |
| Command Library import truncation | 0.0.7 transactional import planning and capacity rejection |
| External deletion/rename-away save safety | 0.0.7 explicit Save Version As / Recreate Original / Cancel flow |
| Testing-language overstatement | 0.0.7 source/off-screen/live validation wording separated |
| Python/Qt UTF-16 offset mismatch | 0.0.8 canonical `utf16_positions.py` boundary |
| Replace behaved as Replace All | 0.0.8 one-match Replace and separate Replace All |
| Fraction/list insertion caret errors | 0.0.8 marker-based deterministic caret placement |
| Failed compiler generations accumulated | 0.0.9 common completion-path pruning to newest three |
| Application source owned packaging mechanics | 0.0.9 packaging tree removed; central packaging policy established |
| Packaged/frozen Documentation path assumptions | 0.0.9 packaging-independent documentation resolver |
| Suite routing omitted `.sty` / `.cls` | 0.0.9 routing parity with `.tex/.sty/.cls/.bib` runtime support |
| Generated cache/build debris shipped outside inventory | 0.0.9 release gate rejects caches/build debris; manifest covers shipped tree |
| AppMenu Only lacked TeX-engine selection | 0.1.0 Build → TeX Engine submenu synchronised with Ribbon/preference |
| Keyboard Shortcuts dialog was incomplete/manual | 0.1.0 live QAction shortcut discovery |
| Ribbon/AppMenu QA was predominantly static | 0.1.0 source-contract plus bundled off-screen Qt interface tests |
| Internal documentation was stale | 0.1.0 architecture/feature/QA/release documentation reconciliation |

Audit closure means the known findings above have implemented corrective paths and regression coverage. It does **not** mean Texdillo Pad is broadly production-tested. The application remains experimental and live desktop/touchscreen and centrally produced package validation remain separate evidence requirements.
