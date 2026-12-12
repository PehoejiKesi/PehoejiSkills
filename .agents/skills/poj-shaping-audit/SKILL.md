---
name: poj-shaping-audit
description: Diagnose POJ text rendering in built fonts using Unicode normalization, HarfBuzz geometry, visual specimens and target-engine fallback checks. Use when evaluating coverage or investigating missing, floating, doubled or colliding marks.
---

# Audit POJ shaping

Record the exact font file, face, weight or axis settings and failing string. Preserve its original code points. Compare NFC and NFD from the same input. For toned dotted o, also try the typed sequence with U+0358 before the tone. Avoid NFKC for these samples because it folds ⁿ into an ordinary n.

## Reproduce on the built face

From the PehoejiFont repository root, set `font` to the built TTF and run the following with Python, fontTools, uharfbuzz and Pillow available.

```sh
out=$(mktemp -d)
python tools/poj_font_audit.py "$font" > "$out/coverage.json"
python tools/poj_shape_test.py "$font" > "$out/shape.json"
python tools/poj_specimen.py "$out" "$font"
```

Open the generated PNG. In another repository, use its equivalent shaping and specimen tools. Exercise a e i o u o͘ and their capitals, with tones. Include Ó͘ Ō͘ A̍ I̍ M̍ N̍g, m̍ n̍ ḿ m̄ m̂ n̂ ǹ n̄, ⁿ and i̋. Compare paired NFC/NFD rows and read the following line at normal size for overhang, punctuation and double-hyphen spacing.

> Chhù-piⁿ tńg--khì-o͘h, saⁿ-koan lóng hó-sè, kiⁿ-á-ji̍t chin hoaⁿ-hí!

For tone 8, compare `i i̍ í ì î`, `I I̍ Í Ì Î`, `a a̍ á à â`, and the full uppercase row `A̍ E̍ I̍ O̍ U̍ O̍͘ M̍ N̍g Ṳ̍ O̤̍` in the same face at reading and display sizes. Check that the stroke is vertical, clears the base and sits within the family's native accent height band. Read `ji̍t` and `Mi̍h` in context to check the gap above i at normal size. Also test toned vowels before `ⁿ` (`piⁿ íⁿ îⁿ īⁿ i̍ⁿ éⁿ óⁿ o͘ⁿ`), toned coastal vowels (`kŏ̤ Ŏ̤ O̤̍ Ṳ̍`), and every user-facing OpenType feature the font defines (`smcp`, `c2sc`, `salt`, `swsh`, `titl`, `fina`, `ss01`–`ss20`). Do not treat `--features=case` applied to lowercase letters or `--features=-ccmp`/`-liga` as POJ defects.

## Locate the failure

- **Missing ink or unexpected style.** Check cmap coverage and glyph zero in the shaped output. In a browser or native app, inspect which face drew each run. A fallback font can disguise a missing character. For colour fonts (`COLR`/`SVG`), also verify colour rendering so outline-only edits do not diverge from colour layers.
- **Wrong placement.** Inspect pen positions, offsets, advances and ink bounds for the failing cluster and its neighbor. Check the actual base and mark in the applicable lookup. A feature tag alone says little about coverage. Zero offsets can be intentional (negative-LSB marks) and bounding-box overlaps need visual confirmation.
- **Different normalization results.** Compare the visible outlines, glyph offsets and total advance. Different glyph counts can produce equivalent output. Check whether partially composed bases such as `Ŏ` and `obreve` still accept the right-hand dot (`U+0358`) and bottom diaeresis (`U+0324`).
- **Monospace width breaks.** On fixed-width faces, verify every `o͘`/`O͘` tone cluster and `ⁿ` matches the exact ASCII cell width; the full-cell visual gap around `ⁿ` is by design.
- **Feature interactions.** Under `smcp`/`c2sc`, verify POJ precomposed glyphs (`Obreve`, `Obreve_uni0358`, `Ṳ`/`ṳ`) convert to small caps. Under `fina`/`swsh`/`titl`/`ss##`, verify marks attach cleanly to alternate glyphs and `fina` does not fire mid-word before combining marks or `ⁿ`.
- **Engine-specific failure.** Replay the same strings and face in the affected renderer. On macOS the repository's tools/poj_coretext_compare.py compares CoreText runs with HarfBuzz and records fallback fonts. Report which engines and instances were exercised.

After a repair, rerun the original failing string and the full specimen against the rebuilt artifact. Record the string, input form, face and visual evidence with the result.
