"""문서의 표가 자료의 수와 다르거나, 한 자료를 두 번 옮긴 것을 떨어뜨리는지 본다."""
from pathlib import Path
import contextlib
import io
import json
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_tables as c

ERAS = {
    "때": {"660": {"이름": "600~660년"}},
    "가능한_짝의_수": {"1리 0.25km, 뭍 65%": {"네모": {"같은 때": {"하북·산동": 3529, "요동": 311}, "675년까지": {}}},
                   "1리 0.45km, 뭍 65%": {"네모": {"같은 때": {"요동": 7}, "675년까지": {"요동": 2}}}},
    "대해를_바다로_정하지_않은_수": {"1리 0.25km, 뭍 65%": {"네모": {"같은 때": {"하북·산동": 16462}, "675년까지": {"요동": 5}}}},
    "갈래": {"가": {"이름": "갈래 가: 하북", "채움": {"660": {"신라": {"뭍": 68, "동서": 100, "남북": 91}}}}},
}
HEAD = "| 1리와 뭍 | 모양 | 같은 때 | 675년까지 |\n|---|---|---|---|\n"
ROW = "| 1리 0.25km, 뭍 65% | 네모 | 하북·산동 3,529, 요동 311 | 없음 |\n"
SEA = '<a id="t-pairs-sea"></a>\n\n' + HEAD + ROW + "| 1리 0.45km, 뭍 65% | 네모 | 요동 7 | 요동 2 |\n"
NOSEA = '<a id="t-pairs-nosea"></a>\n' + HEAD + "| 1리 0.25km, 뭍 65% | 네모 | 하북·산동 16,462 | 요동 5 |\n"
FILL = '<a id="t-fill"></a>\n\n| 갈래 | 때 | 나라 | 원문의 크기 | 뭍 | 동서 | 남북 |\n|---|---|---|---|---|---|---|\n| 가 | 600~660년 | 신라 | 1,000 × 2,000리 | **68%** | 100% | 91% |\n'


class CheckTables(unittest.TestCase):
    def good(self, text: str) -> None:
        self.assertEqual(c.check(text, ERAS), [])

    def bad(self, text: str, word: str) -> None:
        got = c.check(text, ERAS)
        self.assertTrue(any(word in g for g in got), f"{word!r}을(를) 잡지 못함: {got}")

    def test_good_tables_pass(self) -> None:
        self.good(SEA + "\n글\n\n" + NOSEA + "\n" + FILL)

    def test_turned_table_passes(self) -> None:
        self.good('<a id="t-fill"></a>\n\n| 때 | 신라 |\n|---|---|\n| 660 | 뭍 68%, 동서 100%, 남북 91% |\n')

    def test_other_number(self) -> None:
        self.bad(SEA.replace("3,529", "3,528"), "하북·산동 3,528이(가) 자료와 다르다. 자료는 3,529")
        self.bad(FILL.replace("68%", "86%"), "자료는 68")

    def test_number_not_in_the_data(self) -> None:
        self.bad(SEA.replace("| 없음 |", "| 한반도 4 |"), "읽을 수 없다")
        self.bad(SEA.replace("| 없음 |", "| 요동 4 |"), "요동 4은(는) 자료에 없다")

    def test_dropped_number(self) -> None:
        """자료에는 있는데 "없음"처럼 빠진 것."""
        self.bad(SEA.replace("하북·산동 3,529, ", ""), "하북·산동 3,529이(가) 표에 없다")
        self.bad(NOSEA.replace("요동 5", "없음"), "요동 5이(가) 표에 없다")

    def test_unknown_column(self) -> None:
        self.bad(FILL.replace("| 뭍 |", "| 물 |"), "자료의 무엇인지 알 수 없다")

    def test_same_table_twice(self) -> None:
        """둘째 표의 줄이 모두 첫째 표에 있던 것. 닻이 없어도 잡는다."""
        plain = SEA.split("\n\n", 1)[1]
        self.bad(plain + "\n바다로 정하지 않은 것:\n\n" + HEAD + ROW, "글자까지 같다(본문 1줄)")
        self.bad(plain + "\n글\n\n" + plain, "글자까지 같다(본문 2줄)")
        self.good(plain + "\n글\n\n" + HEAD + ROW.replace("311", "312"))

    def test_tables_without_numbers_may_repeat(self) -> None:
        color = "| 색 | 뜻 |\n|---|---|\n| 초록 | 고구려 |\n"
        self.good(color + "\n글\n\n" + color)

    def test_anchor_needs_its_table(self) -> None:
        self.bad('<a id="t-fill"></a>\n\n글\n\n' + FILL.split("\n\n", 1)[1], "바로 뒤에 표가 없다")
        self.bad(FILL.replace("t-fill", "t-pair"), "모르는 표의 닻")
        self.bad(FILL + "\n" + FILL, "겹친다")

    def test_no_data_for_the_anchor(self) -> None:
        self.assertIn("자료가 data/eras.json에 없다", " ".join(c.check(FILL, {"때": {}, "갈래": {}})))

    def test_main_reads_the_documents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(c, "ROOT", Path(tmp)), contextlib.redirect_stdout(io.StringIO()):
            for d in ("data", "topics"):
                (Path(tmp) / d).mkdir()
            (Path(tmp) / "data/eras.json").write_text(json.dumps(ERAS, ensure_ascii=False), encoding="utf-8")
            (Path(tmp) / "topics/글.md").write_text(SEA, encoding="utf-8")
            self.assertEqual(c.main([]), 0)
            (Path(tmp) / "topics/글.md").write_text(SEA.replace("311", "312"), encoding="utf-8")
            self.assertEqual(c.main([]), 1)


if __name__ == "__main__":
    unittest.main()
