---
name: poj-shaping-audit
description: Diagnose POJ text rendering in built fonts using Unicode normalization, HarfBuzz geometry, visual specimens and target-engine fallback checks. Use when evaluating coverage or investigating missing, floating, doubled or colliding marks.
---

# Audit POJ shaping

Record the exact font file, face, weight or axis settings and failing string. Preserve its original code points. Compare NFC and NFD from the same input. For toned dotted o, also try the typed sequence with U+0358 before the tone. Avoid NFKC for these samples because it folds ⁿ into an ordinary n.

## Reproduce on the built face

Generate the plates and shaping results with the command in the main skill. Exercise a e i o u o͘ and their capitals, with tones. Include Ó͘ Ō͘ A̍ I̍ M̍ N̍g, m̍ n̍ ḿ m̄ m̂ n̂ ǹ n̄, ⁿ and i̋. Compare paired NFC/NFD rows and read the following line at normal size for overhang, punctuation and double-hyphen spacing.

> Chhù-piⁿ tńg--khì-o͘h, saⁿ-koan lóng hó-sè, kiⁿ-á-ji̍t chin hoaⁿ-hí!

For tone 8, compare `i i̍ í ì î`, `I I̍ Í Ì Î` and `a a̍ á à â` in the same face at reading and display sizes. Check that the stroke is vertical, clears the base and sits within the family's native accent height band. Read `ji̍t` and `Mi̍h` in context to check the gap above i at normal size.

## Locate the failure

- **Missing ink or unexpected style.** Check cmap coverage and glyph zero in the shaped output. In a browser or native app, inspect which face drew each run. A fallback font can disguise a missing character.
- **Wrong placement.** Inspect pen positions, offsets, advances and ink bounds for the failing cluster and its neighbor. Check the actual base and mark in the applicable lookup. A feature tag alone says little about coverage. Zero offsets can be intentional and bounding-box overlaps need visual confirmation.
- **Different normalization results.** Compare the visible outlines and total advance. Different glyph counts can produce equivalent output. Check whether a partially composed base such as Ŏ still accepts the right-hand dot.
- **Engine-specific failure.** Replay the same strings and face in the affected renderer. On macOS compare the CoreText runs with HarfBuzz and record any fallback fonts. Report which engines and instances were exercised.

After a repair, rerun the original failing string and the full specimen against the rebuilt artifact. Record the string, input form, face and visual evidence with the result.
