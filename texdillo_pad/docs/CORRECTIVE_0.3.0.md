# Texdillo Pad 0.3.0 — WP01 Source and Output Integrity

Parent: exact 0.2.9 source (SHA-256 `ba6a699a83b01f9ab5266fcbd37b21f752b2c338655e962cad34c199c73849fa`).

Scope: fresh audit findings R-H01, R-H03 and R-M04 only.

- Open reads bounded bytes from one descriptor, compares initial/final descriptor and path identities, retries detected inconsistency at most three times and returns content-bound SHA-256. Failed reads do not commit editor state. Source saves return the verified signature of their own committed bytes; post-commit external changes are reported without adopting them. Rename verifies backing content and identity, including symlinks.
- Compiler requests retain encoding, BOM and newline policy and hash the serialized bytes. A strict shared serializer preserves save semantics including the 25 MiB limit. Unrepresentable characters fail compilation without starting TeX. The process pipeline remains unchanged.
- PDF export uses unique sibling staging, full copy, metadata preservation, fsync, identity/ownership recheck and atomic replacement. Refuses symlink/special-file destinations and current preview storage. Directory-sync failure after commit is reported separately from a pre-commit failure.

Portable identity checks cannot provide an atomic compare-and-swap against hostile concurrent filesystem changes. Linux pure fault-injection and real TeX fixture tests are available; native Qt integration and Windows/packaged validation remain required. No changes to trust policy, bibliography recursion, Library hardening, PDF view or Diagnostics.
