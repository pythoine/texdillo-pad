# Texdillo Pad command icon family

These are the packaged command icons used by Texdillo Pad 0.1.5.

- `light/`: light application theme — dark-charcoal monochrome glyphs on transparent backgrounds.
- `dark/`: dark application theme — silver/off-white monochrome glyphs on transparent backgrounds.
- Each family contains 68 action-specific 64×64 RGBA PNGs.
- The two variants use the same geometry and command semantics; only the monochrome foreground treatment changes.
- Every icon-bearing QAction has its own asset key. Unrelated commands no longer reuse another command's glyph.

Texdillo Pad selects the family from the active application palette and applies the same QAction icon to both Ribbon and application-menu surfaces. The application logo is separate and unchanged.
