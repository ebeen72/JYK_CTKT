"""다른 때의 기록으로 판정하지 않았는지 보는 검사(src/check_periods.py)의 시험."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_periods as c

DOC = """| 때 | 결과 | 까닭 |
|---|---|---|
| 5세기 | 맞지 않음 | {note}크기가 다르다 [가](#w1-1) |

<a id="w1-1"></a>

> 東西四百五十里

- **때** : {when}
"""


class PeriodTest(unittest.TestCase):
    def run_doc(self, when, note=""):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.md"
            p.write_text(DOC.format(when=when, note=note), encoding="utf-8")
            return c.check(p)

    def test_other_period_is_reported(self):
        self.assertEqual(len(self.run_doc("북주 때(557~581년)")), 1)

    def test_same_period_passes(self):
        self.assertEqual(self.run_doc("472년"), [])

    def test_marked_line_passes(self):
        self.assertEqual(self.run_doc("북주 때(557~581년)", "때가 다르다. "), [])

    def test_years(self):
        self.assertEqual(c.years("진나라 때(265~420년)"), (265, 420))
        self.assertEqual(c.years("기원전 2세기"), (-200, -101))
        self.assertIsNone(c.years("때를 모름"))

    def test_records_of_other_times_are_not_set_against_each_other(self):
        """163번. 때가 다르면 땅의 주인이 바뀐 것일 수 있다."""
        def run(a, b, text):
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "x.md"
                p.write_text(f"{text}\n\n<a id=\"w1-1\"></a>\n\n> 甲\n\n- **때** : {a}\n\n<a id=\"w1-2\"></a>\n\n> 乙\n\n- **때** : {b}\n", encoding="utf-8")
                return c.clashes(p)[0]
        clash = "- 두 글은 요서에서 부딪친다([가](#w1-1), [나](#w1-2))."
        self.assertEqual(len(run("진나라 때(265~420년)", "435년", clash)), 1)
        self.assertEqual(run("402년", "진나라 때(265~420년)", clash), [])
        self.assertEqual(run("진나라 때(265~420년)", "435년", "- 두 글은 때가 달라 부딪치지 않는다([가](#w1-1), [나](#w1-2))."), [])

    def test_topics_have_no_cross_period_judgement(self):
        found = [x for p in sorted(c.TOPICS.glob("*.md")) for x in c.check(p) + c.clashes(p)[0]]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
