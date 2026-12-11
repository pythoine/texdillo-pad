# Texdillo Pad 0.1.3 — Public README reconciliation

## Purpose

The root `README.md` is the public GitHub-facing product README. In 0.1.3 it is re-edited against the original 0.0.5 public-facing structure and voice rather than treated as a release log or audit record.

No removed public-README text is discarded: the exact 0.1.2 root README is preserved verbatim as `docs/PUBLIC_README_0.1.2_ARCHIVE.md`.

## Retained public product updates

The 0.1.3 public README keeps current facts that materially affect users:

- current version and Suite Pythoine repository/Issues URLs;
- `.tex`, `.sty`, `.cls`, `.bib` editing and the existing integrated PDF workflow;
- Replace All and its shortcut;
- the accepted single-row Ribbon and persistent AppMenu Only mode;
- Build → TeX Engine access in the native menu;
- the live-action Keyboard Shortcuts dialog;
- the current four-item source layout;
- central administration of platform packaging;
- concise source/static and canonical validation entrypoints.

## Material moved out of the public README

The following detail present in 0.1.2 is retained in internal documentation rather than the public README:

- multi-window preference merge implementation detail;
- transactional 200-command Command Library import behaviour and conflict accounting;
- missing-backing-file Save Version As / Recreate Original / Cancel remediation wording;
- detailed Ribbon overflow/wheel/touch mechanics;
- detailed AppMenu persistence implementation wording;
- release-specific zero-skip canonical-validation acceptance narrative;
- the 0.1.2 repository-identity corrective section;
- audit/remediation lineage and maturity/testing-status language.

The exact former wording remains available in `PUBLIC_README_0.1.2_ARCHIVE.md`; the engineering/audit context also remains in `ARCHITECTURE.md`, `QA.md`, `RELEASE_NOTES.md` and the audit-closure records.

## Public README policy after 0.1.3

The root README should remain an evergreen public product document. Release-history, audit evidence, validation limitations and implementation-remediation detail belong under `texdillopad/docs/`. Future root-README changes should be limited to explicit user-authorised content corrections and ordinary version updates.
