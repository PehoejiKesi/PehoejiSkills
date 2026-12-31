# PehoejiSkills

Fourteen agent skills for Taigi POJ & Hakka Pha̍k-fa-sṳ font engineering, Taigi language processing, and document publishing. The nine language and publishing skills come from [Taigibun Agent Skills](https://github.com/Taigibun/taigibun-agent-skills).

## Skills Included

### POJ & Pha̍k-fa-sṳ font engineering

See the [offline Why & How visual guide](docs/skill-guide.html) for the full Unicode background, Hakka Pha̍k-fa-sṳ support (`U+030A`, `ṳ/Ṳ`, `fi̍t/fi̊`), defect taxonomy (`I-01`–`I-11`), and 3-stage auto-refinement pipeline.

* [poj-auto-refine](poj-auto-refine/SKILL.md) orchestrates the closed 3-stage loop (Stage 1 POJ + Pha̍k-fa-sṳ build + Stage 2 2-part visual audit + fresh-critic multi-round refinement up to 5 rounds). [Download the skill](poj-auto-refine.skill).
* [poj-mark-design](poj-mark-design/SKILL.md) adds/repairs Taigi POJ, Coastal (`o̤/ṳ`), KPL Tone 9 (`i̋/I̋`), superscript nasal (`ⁿ/ᴺ`), and Hakka Pha̍k-fa-sṳ (`U+030A` ring above, `ṳ/Ṳ` all tones, `y/Y`, `fi̍t/fi̊` shield) glyphs and OpenType anchors across TTF, OTF (`CFF `), Han-Lo CJK (`vmtx`), monospace, colour, and variable fonts. [Download the skill](poj-mark-design.skill).
* [poj-font-design-guideline](poj-font-design-guideline/SKILL.md) generates the 10 HarfBuzz PNG plates and 2-part offline HTML report with fallback-blocked interactive specimens (`PojTofuTrap`) and copyable repair prompts. [Download the skill](poj-font-design-guideline.skill).
* [poj-shaping-audit](poj-shaping-audit/SKILL.md) runs deterministic `NFC`/`NFD`/dot-first/tone-first normalization parity and context × feature HarfBuzz sweeps across POJ and Pha̍k-fa-sṳ. `text_check.py` checks running text (hyphen after `ⁿ`, marks inside words, tone 6); `apple_check.py` compares Apple's engine with HarfBuzz on macOS. [Download the skill](poj-shaping-audit.skill).
* [poj-webfont-subsetting](poj-webfont-subsetting/SKILL.md) preserves POJ & Pha̍k-fa-sṳ clusters through WOFF2 encoding/subsetting and verifies semantic `glyf`/OpenType table parity, HarfBuzz shaping parity, and zero `.notdef` counts. [Download the skill](poj-webfont-subsetting.skill).

### Pipeline
*   **taigi-doc-pipeline**: The end-to-end orchestrator. Legacy Word `.doc` → fixed Unicode text → structured Markdown → GenYoMin2 TW `.docx` → outlined PDF, with the `NN_<title>_<descriptor>` naming convention, all five stage scripts, the stage-2 Kotlin fixer, and notes on what `textutil` does to old Word files.

### Language & Orthography
*   **taigi-roman-orthography-converter**: Conversion between POJ/KPL and Input/Unicode formats, tone placement rules, and the KonvertToPoj API.
*   **taigi-han-lo-formatter**: Han-lo spacing, hyphen and punctuation rules, plus how to protect English words, abbreviations and decimal points from the normalizer.
*   **taigi-legacy-encoding-converter**: Recovery of legacy Taigi encodings: number formats, font hacks (TP tws21.ttf, HOTSYS, CTS) and Big5-era kana stranded in the Private Use Area.

### Document & Typography
*   **taigi-document-structurer**: Heuristics and a script that turn flat Taigi text into Markdown with YAML title/author, part and chapter headings, and verse line blocks.
*   **taigi-document-typesetter**: The correct pandoc invocation for POJ text (smart punctuation off), a GenYoMin2 TW reference.docx builder, and per-run font/kinsoku patching.
*   **taigi-docx-typography-expert**: OpenXML line breaking for mixed-script text: native non-breaking hyphens, kinsoku, element-order traps.
*   **taigi-pdf-outliner**: docx → font-independent PDF through Microsoft Word (AppleScript) and Ghostscript outlining. Explains why LibreOffice must not be used for this font.

### Reference
*   **taigi-terminology-guide**: Standardized Taigi technical and linguistic terms.

## Installation

### With `npx skills` (recommended)

Requires Node.js 22.20 or later. No clone needed — install all fourteen skills into your project, or one skill at a time:

```sh
# All fourteen skills
npx skills add PehoejiKesi/PehoejiSkills --skill '*' -y

# One skill only
npx skills add PehoejiKesi/PehoejiSkills --skill taigi-roman-orthography-converter -y

# List the skills in this repo without installing
npx skills add PehoejiKesi/PehoejiSkills --list
```

This installs the skills for Claude Code, Codex, Antigravity, Cursor, OpenCode and 40+ other agents (`.agents/skills/`, `.claude/skills/`), and writes a `skills-lock.json` pinning the exact commit. Check for updates and update them with:

```sh
npx skills check
npx skills update
```

### By cloning

Clone the collection and open it as your workspace.

```sh
git clone https://github.com/PehoejiKesi/PehoejiSkills.git
cd PehoejiSkills
```

Codex and Antigravity discover the skills in `.agents/skills/`. Claude Code discovers them in `.claude/skills/`. For example, invoke `$poj-mark-design` in Codex or `/poj-mark-design` in Claude Code and Antigravity.

To use an individual skill in another project, copy its entire directory, following links so that scripts, references and assets travel with it. For example, from that project's root, with PehoejiSkills cloned alongside it:

```sh
mkdir -p .agents/skills .claude/skills
cp -RL ../PehoejiSkills/.agents/skills/taigi-doc-pipeline .agents/skills/
ln -s ../../.agents/skills/taigi-doc-pipeline .claude/skills/taigi-doc-pipeline
```

For Gemini CLI, install an individual skill from the local clone, for example:

```sh
gemini skills install ./taigi-roman-orthography-converter --scope user
```

## Workflow Example: Publishing a Taigi Book

`taigi-doc-pipeline` runs these in order; each stage has its own skill with the detailed rules:

1.  **Extract**: `textutil` turns the legacy `.doc` into UTF-8 text (`01_<title>_raw.txt`).
2.  **Fix**: `taigi-legacy-encoding-converter` recovers font-hack text and PUA kana; `taigi-han-lo-formatter` normalizes tone marks, Han-lo spacing and punctuation (`02_<title>_fixed.txt`).
3.  **Structure**: `taigi-document-structurer` inserts YAML title/author, headings and verse blocks (`03_<title>_structured.md`).
4.  **Typeset**: `taigi-document-typesetter` and `taigi-docx-typography-expert` produce a Word document with GenYoMin2 TW, non-breaking hyphens and kinsoku (`04_<title>_typeset.docx`).
5.  **Outline**: `taigi-pdf-outliner` exports through Microsoft Word and vectorizes every glyph with Ghostscript, so the PDF renders without the font installed (`05_<title>_outlined.pdf`).

## Prerequisites

*   **macOS** for stages 1 and 5: `textutil` (built in) and **Microsoft Word for Mac** driven by AppleScript (first run asks for Automation permission).
*   **pandoc** and **Ghostscript**: `brew install pandoc ghostscript`. **poppler** for rendering checks: `brew install poppler`.
*   **Python 3** (standard library only) for the structurer and typesetter scripts.
*   **fontTools, uharfbuzz, Pillow, shapely and skia-pathops** for the POJ font skills; the Swift compiler (`xcode-select --install`) for `apple_check.py`.
*   **JDK 17 or 21** for the stage-2 Kotlin fixer, with the `KonvertToPOJ` and `KonvertLegacyPOJ` repositories as git submodules (they are not on Maven Central).
*   **GenYoMin2 TW** fonts from https://github.com/ButTaiwan/genyo-font installed in `~/Library/Fonts/`.
*   **LibreOffice** only if you want `.odt` copies. Do not use it for PDF.

## Contributing

We welcome contributions! Please submit a pull request or open an issue to suggest improvements or add new skills.
