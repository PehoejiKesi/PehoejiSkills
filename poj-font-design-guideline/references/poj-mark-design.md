---
name: poj-mark-design
description: Add or repair Pe̍h-ōe-jī glyphs and OpenType mark attachment in Latin font sources. Use for dotted o, tone marks, soft-dotted i, or superscript nasal design across typefaces.
---

# Design POJ marks in the source font

Start with the family's editable sources and normal build. Trace one working accented vowel from outline and anchors through the compiled font. Reuse its component, anchor naming and feature-generation conventions across the affected masters.

## Draw from the family's own forms

- **Dot above right (U+0358).** Start with the family's accent dot or i dot. Compare size and weight with its accents at reading size. Give the dot its own upper-right attachment on o and O so a centered tone can coexist with it. Test Ó͘ and Ō͘ against a following letter. Raising the dot above the entire accented outline can leave it floating.
- **Vertical line above (U+030D).** Draw an upright stroke with parallel sides and terminals that match the family. Use the family's acute, grave and circumflex as references for stroke length and the top edge of the finished cluster. Aim for the same accent height band on lowercase and uppercase bases. On dotless i, keep enough space above the stem to distinguish the stroke from a tittle at reading size. Center it optically over both narrow i and wide m.
- **Superscript n (U+207F).** Match the family's superior letters in height, stroke weight and sidebearings; keep its top within the ascender where possible without colliding with preceding marks. Give ⁿ its own advance. Read both plain (`piⁿ`, `saⁿ-koan`, `hoaⁿ-hí`) and toned (`tīⁿ`, `íⁿ`, `îⁿ`, `éⁿ`, `óⁿ`, `o͘ⁿ`) clusters: in italic, script, or tight faces, add `IgnoreMarks` GPOS `PairPos` kerns (or contextual kerns) before `U+207F` so overhanging tones never touch `ⁿ`, and tuck a following hyphen beneath high-sitting `ⁿ` when `saⁿ-koan` opens a visible hole.
- **Monospace families.** Every glyph—including all `o͘`/`O͘` tone ligatures and `ⁿ`—must preserve the exact cell width. Tuck the upper-right dot over the right shoulder inside the cell and shift or redraw colliding tones slightly left rather than widening the advance.

## Wire the marks into shaping

In an anchor-based design, classify combining marks in GDEF and give them zero advance. Use GPOS mark-to-base for independent top and upper-right positions. Use mark-to-mark where one mark actually attaches to another. Inspect the bases that reach positioning after substitution, including accented o/O (especially `obreve`/`Obreve` with `U+0324`), dotless i, uppercase coastal `O̤`/`Ṳ` with `U+030D` (ensuring `ccmp` maps `U+030D` to its `.case` form and GPOS anchors it), and any composed glyph that can still receive a tone.

For i̍ and i̋, use the family's soft-dotted substitution so only the tone remains above the stem. Keep required composition in `ccmp` when adding substitution rules. Check every user-facing OpenType feature the family provides (`smcp`, `c2sc`, `salt`, `swsh`, `titl`, `fina`, `ss01`–`ss20`):
- Wire every `.sc`, `.ss##`, `.salt`, `.swsh`, `.titl` and `.fina` alternate of `i`, `o`, `m`, `n`, `Obreve`, `Obreve_uni0358`, `ṳ`/`Ṳ` into POJ ligatures or mark anchors so marks never detach or leave a tittle behind.
- In contextual `fina` lookups, set `IgnoreMarks` and include `U+207F` and POJ bases in the lookahead so mid-word swashes never fire before combining marks or `ⁿ`.
- **GPOS-less fonts:** Adding a `GPOS` table (even just `kern`) to a font that previously had none disables HarfBuzz's fallback mark positioning for unanchored marks; either add complete `GPOS` mark anchors or place spacing pairs in a legacy `kern` table.
- **Colour fonts (`COLR`/`CPAL`/`SVG`):** Mirror every `glyf` outline or advance edit into the `COLR` layers and `SVG` documents and verify with a colour renderer.
- **Webfont sync:** When installing regenerated `.woff2` files to both site and family folders, copy one encoded `.woff2` rather than re-encoding twice (which changes the `head` modified timestamp).

Test with all supported features enabled and compare NFC, NFD and dot-first specimens with the original family's accents at reading and display sizes. Check the widest and narrowest bases, capitals (including `A̍ E̍ I̍ O̍ U̍ O̍͘ M̍ N̍g Ṳ̍ O̤̍` on one line) and connected text. For variable sources, inspect relevant axis extremes and an intermediate instance before settling on anchor positions.
