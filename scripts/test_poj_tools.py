#!/usr/bin/env python3
"""Tests of the shared POJ tools on small fonts that are built here (no font file needed).

    python3 scripts/test_poj_tools.py            needs fontTools and uharfbuzz; the tests of apple_check.py run on macOS with the Swift compiler only
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poj-shared/tools"), str(ROOT / "scripts")]
import apple_check  # noqa: E402
import mark_order  # noqa: E402
import mark_place  # noqa: E402
import sync_poj_skills  # noqa: E402
import text_check  # noqa: E402

LETTERS = "aeioumnhAEIOUMNH"
MARKS = {"acute": 0x301, "grave": 0x300, "circumflex": 0x302, "macron": 0x304, "caron": 0x30C, "line": 0x30D, "dot": 0x358}
ANCHORS = """
languagesystem DFLT dflt; languagesystem latn dflt;
%s
feature mark { lookup MARKS { %s } MARKS; } mark;
"""


def rect(*boxes):
    pen = TTGlyphPen(None)
    for x0, y0, x1, y1 in boxes:
        pen.moveTo((x0, y0))
        for p in ((x0, y1), (x1, y1), (x1, y0)):
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()


def font(before="", after="", without=(), sup_advance=260, change=None):
    """Letters are blocks, marks are bars; `before` / `after` = feature code before / after the mark lookup; without = letters that have no anchor for the caron"""
    glyphs, cmap, adv = {".notdef": rect((50, 0, 450, 700)), "space": rect()}, {32: "space"}, {".notdef": 500, "space": 250}
    for c in LETTERS:
        name, top = c if c.islower() else c + ".up", 500 if c.islower() else 700
        glyphs[name] = rect((50, 0, 450, top), (200, top + 100, 300, top + 200)) if c == "i" else rect((50, 0, 450, top))
        cmap[ord(c)], adv[name] = name, 500
    glyphs["dotlessi"], cmap[0x131], adv["dotlessi"] = rect((50, 0, 450, 500)), "dotlessi", 500
    for i, (n, cp) in enumerate(MARKS.items()):
        glyphs[n] = rect((-40, 0, 40, 80)) if n == "dot" else rect((-100 + 3 * i, 0, 100 - 3 * i, 60))
        cmap[cp], adv[n] = n, 0
    glyphs["nsup"], cmap[0x207F], adv["nsup"] = rect((20, 300, 240, 600)), "nsup", sup_advance
    glyphs["Nsup"], cmap[0x1D3A], adv["Nsup"] = rect((20, 300, 240, 650)), "Nsup", sup_advance
    glyphs["hyphen"], cmap[0x2D], adv["hyphen"] = rect((40, 220, 260, 280)), "hyphen", 300
    if change:
        change(glyphs, adv)
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (a, getattr(fb.font["glyf"][n], "xMin", 0) or 0) for n, a in adv.items()})
    fb.setupHorizontalHeader(ascent=1000, descent=-200)
    fb.setupNameTable({"familyName": "Poj Test", "styleName": "Regular", "psName": "PojTest-Regular", "uniqueFontIdentifier": "PojTest", "fullName": "Poj Test", "version": "1.0"})
    fb.setupOS2()
    fb.setupPost()
    letters = [c if c.islower() else c + ".up" for c in LETTERS] + ["dotlessi"]
    top = lambda n: 740 if n.endswith(".up") else 540
    rules = [f"markClass {m} <anchor 0 0> @{'DOT' if m == 'dot' else 'CARON' if m == 'caron' else 'TOP'};" for m in MARKS]
    bases = []
    for n in letters:
        bases.append(f"pos base {n} <anchor 250 {top(n)}> mark @TOP <anchor 510 {top(n) - 100}> mark @DOT"
                     + (";" if n.split(".")[0] in without else f" <anchor 250 {top(n)}> mark @CARON;"))
    soft = "feature ccmp { sub i' [acute grave circumflex macron caron line] by dotlessi; } ccmp;"
    fea = ANCHORS % ("\n".join(rules) + soft + before, "\n".join(bases)) + after
    addOpenTypeFeaturesFromString(fb.font, fea)
    out = io.BytesIO()
    fb.save(out)
    return out.getvalue()


def kinds(f):
    return [mark_order.real(lk)[0] for lk in f["GPOS"].table.LookupList.Lookup]


def check(data):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "test.ttf"
        p.write_bytes(data)
        return text_check.check(p)


KERN = "feature kern { pos o nsup -40; pos o acute 0; } kern;"
SHIFT = "feature c2sc { lookup S { pos acute <0 30 0 0>; } S; } c2sc;"


class MarkOrder(unittest.TestCase):
    def test_marks_go_behind_kerning(self):
        f = TTFont(io.BytesIO(font(after=KERN)))
        self.assertEqual(kinds(f), [4, 2])
        self.assertTrue(mark_order.apply(f))
        self.assertEqual(kinds(f), [2, 4])
        self.assertFalse(mark_order.apply(f), "a second run has nothing to do")

    def test_placement_only_rules_keep_their_place(self):
        """A rule that only shifts a mark must not go in front of the mark lookup: its shift would be lost (Alexandria, O̤̊ under c2sc)."""
        f = TTFont(io.BytesIO(font(after=SHIFT)))
        self.assertEqual(kinds(f), [4, 1])
        self.assertIsNone(mark_order.order(f))
        f = TTFont(io.BytesIO(font(after=SHIFT + KERN)))
        self.assertEqual(kinds(f), [4, 1, 2])
        self.assertEqual(mark_order.order(f), [2, 0, 1])
        mark_order.apply(f)
        self.assertEqual(kinds(f), [2, 4, 1])
        at = {r.FeatureTag: r.Feature.LookupListIndex for r in f["GPOS"].table.FeatureList.FeatureRecord}
        self.assertEqual((at["kern"], at["mark"], at["c2sc"]), ([0], [1], [2]))

    def test_context_rule_counts_by_what_it_calls(self):
        wide = "lookup W { pos o <0 0 60 0>; } W; feature kern { lookup C { pos o' lookup W nsup; } C; } kern;"
        still = "lookup P { pos acute <0 20 0 0>; } P; feature kern { lookup C { pos o acute' lookup P; } C; } kern;"
        f = TTFont(io.BytesIO(font(after=wide)))
        w = dict(zip(range(9), mark_order.widths(f["GPOS"].table.LookupList.Lookup)))
        self.assertEqual([k for k, v in w.items() if v], [i for i, k in enumerate(kinds(f)) if k in (1, 8)])
        self.assertIsNone(mark_order.order(TTFont(io.BytesIO(font(after=still)))))


class Unwritten(unittest.TestCase):
    def test_clusters(self):
        for t in ("ṳ̋", "o̤̊", "o̊͘", "ő͘", "y̆", "a̋ⁿ", "åⁿ"):
            self.assertTrue(mark_place.unwritten(t), t)
        for t in ("ṳ̊", "o̊", "ŏ͘", "a̋", "n̊g", "sîⁿ", "fi̍t", "o̍͘h", "ô̤", "ǒ͘"):
            self.assertFalse(mark_place.unwritten(t), t)


class RunningText(unittest.TestCase):
    def test_clean_font_is_quiet(self):
        r = check(font())
        for key in ("hyphen_under", "dot_shape", "raised_n_size", "word_marks", "tone6_beside", "tone6_touch", "tone6_faults", "tone6_raised_n", "tone6_optional", "line_breaks"):
            self.assertEqual(r[key], [], key)

    def test_hyphen_under_the_raised_n(self):
        r = check(font(sup_advance=100))
        self.assertIn("aⁿ-", [x[0] for x in r["hyphen_under"]])
        self.assertLess(r["hyphen_under"][0][1], text_check.UNDER)

    def test_caron_without_anchor_is_named(self):
        r = check(font(without=("M",)))
        self.assertEqual([x[0] for x in r["tone6_beside"]], ["M̌"])

    def test_caron_that_runs_into_its_letter(self):
        def lower(glyphs, adv):
            glyphs["caron"] = rect((-80, -90, 80, 40))
        r = check(font(change=lower))
        self.assertIn("ǎ", [x[0] for x in r["tone6_touch"]])
        self.assertEqual(r["tone6_beside"], [])

    def test_caron_that_runs_into_the_raised_n(self):
        def wide(glyphs, adv):  # a caron with wide arms, at the height of the raised n
            glyphs["caron"] = rect((-300, 20, 300, 60))
        r = check(font(change=wide))
        self.assertIn("ǎⁿ", [x[0] for x in r["tone6_raised_n"]])

    def test_gap_in_printed_lines(self):
        def lines(glyphs, adv):
            for n in list(glyphs):
                if adv.get(n):
                    glyphs[n] = rect((0, -200, adv[n], -190), (0, 300, adv[n], 310), (100, 0, 200, 250))
        self.assertEqual(check(font(change=lines))["line_breaks"], [])
        cut = "feature kern { pos h o 60; } kern;"
        self.assertIn("hǒ", [x[0] for x in check(font(change=lines, after=cut))["line_breaks"]])

    def test_raised_n_of_full_height(self):
        def tall(glyphs, adv):
            glyphs["nsup"] = rect((20, 100, 240, 600))
        self.assertEqual([x[:2] for x in check(font(change=tall))["raised_n_size"]], [["ⁿ", "size"]])


@unittest.skipIf(apple_check.tool()[0] is None, "macOS with the Swift compiler only")
class Apple(unittest.TestCase):
    def test_marks_before_kerning_differ_and_mark_order_cures_it(self):
        before = font(after="lookup W { pos o <0 0 120 0>; } W; feature kern { lookup C { lookupflag IgnoreMarks; pos o' lookup W h; } C; } kern;")
        f = TTFont(io.BytesIO(before))
        mark_order.apply(f)
        out = io.BytesIO()
        f.save(out)
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.ttf", Path(tmp) / "b.ttf"
            a.write_bytes(before)
            b.write_bytes(out.getvalue())
            self.assertGreater(apple_check.check(a)["worst"], apple_check.HARD)
            self.assertLess(apple_check.check(b)["worst"], apple_check.SEEN)


class Packages(unittest.TestCase):
    def test_every_package_brings_what_its_tools_import(self):
        """A tool that imports a sibling which is not in the package fails only at the user's."""
        import re
        shared = {p.stem for p in (ROOT / "poj-shared/tools").glob("*.py")}
        for skill, spec in sync_poj_skills.POJ_SKILLS.items():
            have = {Path(t).stem for t in spec["tools"]}
            for t in sorted(have):
                text = (ROOT / "poj-shared/tools" / f"{t}.py").read_text(encoding="utf-8")
                need = {n for line in re.findall(r"(?:^|[;:\n])\s*(?:import|from)\s+([\w, ]+)", text) for n in re.split(r"[ ,]+", line.split(" import")[0].split(" as ")[0])} & shared
                self.assertLessEqual(need, have, f"{skill}: {t}.py")


class GuideLines(unittest.TestCase):
    def test_printed_lines_are_not_ink(self):
        import context_sweep
        bar = lambda y, w: [(0, y), (w, y), (w, y + 10), (0, y + 10)]
        dot = [(200, 536), (287, 536), (287, 635), (200, 635)]
        keep = context_sweep._without_guide_lines
        self.assertEqual(keep([dot, bar(-900, 600), bar(0, 600), bar(500, 600)], 1000), [dot])
        self.assertEqual(len(keep([dot, bar(0, 600), bar(500, 600)], 1000)), 3)   # an equals sign is ink


if __name__ == "__main__":
    unittest.main()
