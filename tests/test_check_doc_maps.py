from pathlib import Path
import contextlib
import io
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_doc_maps as c  # noqa: E402

TOP = "---\ntitle: {t}\n---\n\n## 한눈에 보기\n\n![모아 보기](a.svg)\n\n"


class DocMaps(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        self.svg("a.svg", "25,265")

    def tearDown(self):
        self.dir.cleanup()

    def svg(self, name, when=""):
        (self.root / name).write_text(f'<svg{f" data-years=\"{when}\"" if when else ""}></svg>', encoding="utf-8")

    def run_on(self, body, title="백제의 땅", name="새_문서"):
        path = self.root / f"{name}.md"
        path.write_text(TOP.format(t=title) + body, encoding="utf-8")
        return c.check(path)

    def test_one_map_is_not_enough(self):
        """199번에서 있었던 일: 첫머리에만 지도가 있고 때마다의 지도가 없는 문서"""
        out = self.run_on("### 49년: 하북을 치다\n\n글\n\n### 3세기: 동쪽\n\n글\n")
        self.assertEqual(len(out), 2)
        self.assertIn("이 때의 지도가 없다", out[0])

    def test_map_for_each_period_passes(self):
        self.svg("b.svg", "49,49")
        self.assertEqual(self.run_on("### 49년: 하북을 치다\n\n![49년](b.svg)\n\n### 3세기\n\n![3세기](a.svg)\n"), [])

    def test_map_of_another_period_fails(self):
        self.svg("b.svg", "600,660")
        self.assertIn("겹치지 않는다", self.run_on("## 4세기\n\n![다른 때](b.svg)\n")[0])

    def test_map_without_years_is_accepted(self):
        self.svg("b.svg")
        self.assertEqual(self.run_on("## 4세기\n\n![때 없음](b.svg)\n"), [])

    def test_reason_must_be_written(self):
        self.assertEqual(self.run_on("## 6세기\n\n지도 없음: 크기와 자리를 적은 글을 찾지 못했다.\n"), [])
        self.assertEqual(len(self.run_on("## 6세기\n\n지도 없음: 없음\n")), 1)

    def test_no_map_at_top_and_missing_file(self):
        path = self.root / "땅.md"
        path.write_text("---\ntitle: 신라의 땅\n---\n\n## 한눈에 보기\n\n글\n\n![x](없는_파일.svg)\n\n## 다음\n", encoding="utf-8")
        (self.root / "자리.md").write_text("---\ntitle: 낙랑의 자리\n---\n\n글뿐\n", encoding="utf-8")
        self.assertIn("그림 파일이 없다", c.check(path)[0])
        path.write_text("---\ntitle: 신라의 땅\n---\n\n## 한눈에 보기\n\n글\n\n## 다음\n\n![x](a.svg)\n", encoding="utf-8")
        self.assertIn('"한눈에 보기"에 지도가 없다', c.check(path)[0])
        self.assertIn("지도가 하나도 없다", c.check(self.root / "자리.md")[0])

    def test_source_headings_and_other_subjects_are_left_alone(self):
        self.assertEqual(self.run_on("### 3. 1370년에 요동을 우리 강역이라고 하였다\n\n글\n\n### 207년의 길\n\n글\n"), [])
        self.assertEqual(self.run_on("### 49년\n\n글\n", title="왕의 이름", name="왕의_이름"), [])

    def test_periods(self):
        when = lambda h: c.years(c.DATED.match(h))
        self.assertEqual(when("### 2세기: 선비"), (101, 200))
        self.assertEqual(when("## 385~435년: 요동"), (385, 435))
        self.assertEqual(when("## 기원전 2세기"), (-200, -101))

    def test_repository_and_backlog(self):
        """실제 문서가 모두 통과하고, 밀린 목록에는 지금도 지도가 없는 문서만 있다. 목록은 줄기만 한다."""
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = c.main([])
        self.assertEqual(code, 0, out.getvalue())
        self.assertLessEqual(len(c.BACKLOG), 24)
        have = {p.stem for p in (c.ROOT / "topics").glob("*.md")}
        self.assertEqual((c.BACKLOG | set(c.EXEMPT)) - have, set())


if __name__ == "__main__":
    unittest.main()
