from pathlib import Path
import contextlib
import io
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_carry as c  # noqa: E402


def box(x, y, w=200, h=200):
    return f"M{x},{y}L{x + w},{y}L{x + w},{y + h}L{x},{y + h}Z"


THREE = (("고구려", box(0, 0)), ("백제", box(300, 0)), ("신라", box(600, 0)))
SAMHAN = ("삼한", box(0, 300, 400, 400))


def svg(lands, notes=(), op="0.4"):
    """땅의 목록과 설명 줄로 만든 작은 지도."""
    g = "".join(f'<g data-kind="guess" data-land="{n}" data-nation="{n}"><path d="{d}" fill="#888" opacity="{op}"/></g>' for n, d in lands)
    return f'<svg xmlns="http://www.w3.org/2000/svg" data-years="1,9">{g}<g data-kind="ui">{"".join(f"<text>{t}</text>" for t in notes)}</g></svg>'


class Carry(unittest.TestCase):
    def pair(self, before, after, *notes):
        a, b = c.Map(svg(before)), c.Map(svg(after, notes))
        return c.alone(b) + c.between(a, b)

    def test_same_land_passes(self):
        self.assertEqual(self.pair([*THREE, SAMHAN], [*THREE, SAMHAN]), [])

    def test_nation_disappears(self):
        """있었던 일: 3세기의 삼한이 4세기 지도에서 사라졌다"""
        out = self.pair([*THREE, SAMHAN], THREE)
        self.assertEqual(len(out), 1)
        self.assertIn("삼한: 앞 지도에 있던 땅이 하나도 없다", out[0])

    def test_only_new_land_is_painted(self):
        """있었던 일: 백제가 새로 차지한 요서만 칠하고 본디 땅을 지웠다"""
        out = self.pair(THREE, [THREE[0], ("백제", box(-400, 0)), THREE[2]])
        self.assertEqual(len(out), 1)
        self.assertIn("백제: 앞 지도에 있던 땅의 100%가 없다", out[0])
        self.assertEqual(self.pair(THREE, [*THREE, ("백제", box(-400, 0))]), [])

    def test_carry_line_passes(self):
        self.assertEqual(self.pair([*THREE, SAMHAN], THREE, "이어짐: 삼한, 009년에 백제가 마한을 아우름"), [])
        self.assertEqual(self.pair(THREE, [("고구려", box(0, 900)), *THREE[1:]], "이어짐: 고구려, 2세기에 선비가 하북의 북쪽을 가짐"), [])

    def test_line_must_name_the_same_nation(self):
        """땅에는 삼한이라고 달고 줄에는 마한이라고 적으면 알 수 없다"""
        self.assertIn("'이어짐: 삼한,", self.pair([*THREE, SAMHAN], THREE, "이어짐: 마한, 4세기에 백제가 아우름")[0])
        self.assertEqual(len(self.pair([*THREE, SAMHAN], THREE, "겹친 곳: 백제와 삼한, 009년에 백제가 마한을 아우름")), 1)

    def test_line_needs_year_and_reason(self):
        lands = [*THREE, SAMHAN]
        self.assertEqual(self.pair(lands, THREE, "이어짐: 삼한, 백제가 아우름"), ["'이어짐: 삼한' 줄에 해가 없다"])
        self.assertEqual(self.pair(lands, THREE, "이어짐: 삼한"), ["'이어짐: 삼한' 줄에 해가 없다"])
        self.assertEqual(self.pair(lands, THREE, "이어짐: 삼한, 12345년에 백제가 아우름"), ["'이어짐: 삼한' 줄에 해가 없다"])
        self.assertEqual(self.pair(lands, THREE, "이어짐: 삼한, 4세기에"), ["'이어짐: 삼한' 줄에 까닭이 없다"])

    def test_every_line_is_looked_at(self):
        out = self.pair([*THREE, SAMHAN], THREE, "이어짐: 삼한, 신라가 아우름", "이어짐: 삼한, 009년에 백제가 아우름")
        self.assertEqual(out, ["'이어짐: 삼한' 줄에 해가 없다"])

    def test_four_tenths_is_the_limit(self):
        # 땅의 45%가 사라진 지도가 통과한 일이 있어 절반에서 열에 넷으로 조였다
        self.assertEqual(self.pair([*THREE, SAMHAN], [*THREE, ("삼한", box(0, 300, 240, 400))]), [])
        self.assertIn("삼한", " ".join(self.pair([*THREE, SAMHAN], [*THREE, ("삼한", box(0, 300, 200, 400))])))

    def test_pieces_are_added_together(self):
        """한 나라의 땅이 여럿이고 서로 겹쳐도 합쳐서 센다"""
        parts = [("삼한", box(0, 300, 250, 400)), ("삼한", box(150, 300, 250, 400))]
        self.assertEqual(self.pair([*THREE, SAMHAN], [*THREE, *parts]), [])
        self.assertEqual(c.lost(c.Map(svg([SAMHAN])), c.Map(svg(parts)))["삼한"], (0.0, []))

    def test_faint_land_counts_and_hidden_land_does_not(self):
        a = c.Map(svg(THREE))
        self.assertEqual(c.between(a, c.Map(svg(THREE, op="0.05"))), [])
        self.assertEqual(len(c.between(a, c.Map(svg(THREE, op="0")))), 3)

    def test_label_is_not_land(self):
        text = svg(THREE).replace("</svg>", '<g data-kind="guess" data-role="mark" data-nation="삼한"><text>삼한(추정)</text></g></svg>')
        self.assertIn("삼한", c.between(c.Map(svg([*THREE, SAMHAN])), c.Map(text))[0])

    def test_heir_named_in_the_line_is_counted(self):
        a, b = c.Map(svg([*THREE, SAMHAN])), [*THREE, ("백제", SAMHAN[1])]
        self.assertEqual(c.lost(a, c.Map(svg(b)))["삼한"], (1.0, []))
        self.assertEqual(c.lost(a, c.Map(svg(b, ["이어짐: 삼한, 009년에 백제가 아우름"])))["삼한"], (0.0, ["백제"]))

    def test_three_nations_on_every_map(self):
        self.assertIn("신라의 땅이 없다", c.alone(c.Map(svg(THREE[:2])))[0])
        self.assertEqual(c.alone(c.Map(svg(THREE[:2], ["신라: 자리를 적은 글을 찾지 못해 그리지 않음"]))), [])
        self.assertEqual(len(c.alone(c.Map(svg(THREE[:2], ["신라: 그리지 않음"])))), 1)
        self.assertEqual(len(c.alone(c.Map(svg(THREE[:2], ["백제: 신라와 겹쳐 그리지 않음"])))), 1)

    def test_unreadable_path_is_reported(self):
        self.assertIn("읽지 못한다", c.alone(c.Map(svg([*THREE, ("삼한", "M0,0h50v50h-50Z")])))[0])


class Files(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def write(self, name, text):
        (self.root / name).write_text(text, encoding="utf-8")
        return str(self.root / name)

    def main(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = c.main(list(argv))
        return code, out.getvalue()

    def test_series_in_number_order(self):
        for name in ("묶음_10_6세기", "묶음_2_2세기", "묶음_1_49년", "묶음_모아_보기", "다른_묶음_1_49년"):
            self.write(f"{name}.svg", svg(THREE))
        self.assertEqual([p.stem for p in c.series("묶음", self.root)], ["묶음_1_49년", "묶음_2_2세기", "묶음_10_6세기"])

    def test_arguments_are_joined_in_the_given_order(self):
        a, b = self.write("a.svg", svg([*THREE, SAMHAN])), self.write("b.svg", svg(THREE))
        code, out = self.main(a, b)
        self.assertEqual(code, 1)
        self.assertIn("떨어짐 b.svg", out)
        self.assertEqual(self.main(b, a)[0], 0)

    def test_no_maps_is_a_failure(self):
        old, c.PREFIXES = c.PREFIXES, ("없는_묶음",)
        self.addCleanup(setattr, c, "PREFIXES", old)
        self.assertEqual(self.main()[0], 1)


class RepositoryMaps(unittest.TestCase):
    def test_repository_series(self):
        """실제 묶음이 모두 이어진다. 떨어지면 지도의 설명에 "이어짐:" 줄을 적거나 땅을 되살린다."""
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = c.main([])
        self.assertEqual(code, 0, out.getvalue())


class NoRecordIsNotLoss(unittest.TestCase):
    def test_not_finding_a_record_is_not_a_reason(self):
        """204번 무렵 있었던 일: '이때의 글을 찾지 못함'이라고만 적고 예와 옥저의 땅을 지웠다"""
        ok = lambda why: not c.UNKNOWN.search(why) or bool(c.CHANGED.search(why))
        self.assertFalse(ok("245년 뒤 이때의 글을 찾지 못함"))
        self.assertFalse(ok("313년 그 뒤의 주인은 모름"))
        self.assertTrue(ok("494년에 왕이 고구려에 항복함"))
        self.assertTrue(ok("345년에 모용씨가 빼앗음. 나머지 땅의 주인은 적혀 있지 않음"))


if __name__ == "__main__":
    unittest.main()
