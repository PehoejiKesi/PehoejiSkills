---
name: poj-font-design-guideline
description: Inspect a TTF or OTF font or a folder of fonts for POJ shaping, drawing style and spacing. Give direct feedback and generate one offline HTML report per font with visual evidence and AI repair prompts.
---

# Review POJ fonts

You are the reviewer. Use this skill when given one face or a folder. Run the helpers from the skill directory. Python 3.9+ and the HarfBuzz commands `hb-view`, `hb-shape` and `hb-subset` are required.

## Prepare the evidence

Choose a scratch directory for intermediates and a separate destination for finished HTML files. Run:

```sh
python3 tools/prepare.py INPUT --out WORK
```

For an original to compare, add `--original ORIGINAL`. For a folder batch, match original files by relative path. Each candidate gets its own directory under WORK, retaining its relative path and extension. Review every emitted evidence.json. Report any files that fail preparation. The default instance is covered. Use corresponding exported instances for other axis locations.

## Inspect and decide

Open every PNG in the evidence manifest. Use the row labels, face fingerprint, normalization forms and shaping failures to identify what the pictures show. Review the [mark design](references/poj-mark-design.md) and [shaping](references/poj-shaping-audit.md) criteria. The [tone matrix](data/poj-guidelines.json) identifies dictionary records for real words, including coastal examples. Keep KPL double acute supplementary.

- Compare o͘/O͘ at reading and enlarged sizes. Bring the dot as near the upper-right curve as possible while retaining visible background and separate contours. Differentiate a floating dot, optical merging, physical contact, tone collisions and spacing before h in o͘h.
- Check U+0324 and ṳ with top tones (including toned coastal forms kŏ̤, Ŏ̤ and uppercase tone-8 O̤̍, Ṳ̍), soft-dotted i, syllabic nasals (including capital M̄-sī) and superscript ⁿ after both plain and toned vowels (piⁿ, tīⁿ, íⁿ, îⁿ, éⁿ, óⁿ, o͘ⁿ). Read whole lines across the following letter, hyphen or punctuation. Compare NFC, NFD and dot-first forms for equivalent ink and advance.
- Check the emitted `features.png` plate and `evidence.json` fields (`warnings`, `feature_signals`, `monospace`, `tables`):
  - Verify POJ marks and small-cap/alternate substitutions under every supported user-facing feature (`smcp`, `c2sc`, `salt`, `swsh`, `titl`, `fina`, `ss01`–`ss20`).
  - For monospace fonts (`monospace` present), verify every `o͘`/`O͘` tone form and `ⁿ` matches the exact cell width and aligns on the grid; do **not** report the full-cell `ⁿ` spacing gap as a defect (it is by design).
  - For colour fonts (`tables.colr` or `tables.svg`), verify that colour rendering matches the plain outlines (e.g. `COLR` layers and `SVG` documents were updated together with `glyf`).
- Compare new drawings with original native donors at equal size and weight. Inspect dot diameter, line width, contrast, slant, terminal cuts, corners and serifs. If the original is unavailable, identify the native glyphs used and the limit on your conclusion.
- Calibrate severity: report a finding only for a defect a careful reader or type designer would actually see (colliding, detached, vanished or misread marks such as i̍ reading as í or plain i; visible holes or crowding in o͘h, saⁿ-koan or tńg--khì; clearly off-weight/off-style marks; broken OpenType feature alternates). Do **not** report sub-perceptual numeric differences, native donor limitations unchanged from the pre-POJ original, findings that appear only when `case` is applied to lowercase letters, or findings that require disabling `ccmp`/`liga`.
- Give each guideline a verdict supported by a specific observation. Glyph zero, a normalization advance mismatch, or a monospace cell-width break is an issue. Inspect advisory `warnings` (`zero-offset combining mark`, `glyph/offset differs`) visually before deciding, because negative-LSB marks can intentionally use zero offsets. Use inconclusive when the evidence cannot resolve a design question. Cite actual visible evidence and distinguish proposed source diagnoses from verified causes.

## Write findings and deliver the report

For each manifest write a UTF-8 review.json with these fields:

- `evidence_sha256` is the SHA-256 of the exact evidence.json file bytes (available via `shasum -a 256`).
- `summary` and `limitations` are prose. Name the renderer, checked instances and available donor evidence.
- `checks` maps **every** ID in the manifest’s `groups` to an object with `status` (pass, issue or inconclusive) and `observation`.
- `findings` is an array. For each distinct defect supply `groups` (all affected guideline IDs), `sample` (an exact specimen from an affected group), `image` (an exact manifest PNG filename), `observation`, `fix` (a concrete source edit or investigation) and `retest` (an observable acceptance test). Every issue guideline needs a finding. Use an empty array for a clean review.

```sh
python3 tools/report.py WORK/FACE/evidence.json WORK/FACE/review.json --out REPORTS/FACE.html
```

Mirror relative paths in REPORTS for a folder input. The helper fills the fixed website template, embeds the plates and generates the per-issue and combined repair prompts. Open each finished HTML file offline. Verify that its verdicts, images, prompts and scope correspond to the font. Deliver the HTML files and summarize the actual findings to the user.

Inspect the report’s consonant and final inventory, marked-letter rows, word spacing and both versions of the article. The demo embeds a subset of the fingerprinted candidate. Use the fallback-free HarfBuzz plates to confirm suspected browser fallback. For moved fonts or earlier manifests, pass `--font PATH` to report.py.

## Sample text copyright

© Tân Lûi (陳雷). Permission to use this POJ and Han-Lo sample was granted only to Tá-káu Tâi-gí-bûn Chhiok-chìn Hia̍p-hōe (打狗台語文促進協會). The passage is not free to reuse. Keep the notice beside the sample in every report. Forks must remove the passage from the demo data, example, generated reports and packaged skill. [Original copyright notice](https://github.com/PehoejiKesi/PehoejiLayoutScript/blob/layout-script-0.9.0/README.md#sample-text-copyright)
