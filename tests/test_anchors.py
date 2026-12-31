"""계산에 넣은 자리의 목록이 근거 없는 자리를 받아들이지 않는지 본다."""
from pathlib import Path
from unittest import mock
import contextlib
import io
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import anchors as a

GOOD = [{"이름": "유성(柳城)", "북위": 41.2, "동경": 120.3, "갈래": "거리로 구함", "근거": "거리를 푼 값", "쓰는_곳": []},
        {"이름": "낙양", "북위": 34.6, "동경": 112.4, "갈래": "지금 자리에 고정한 곳", "근거": "고정한 세 곳", "쓰는_곳": []}]


class Anchors(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "anchors.json"

    def write(self, items: list) -> Path:
        self.path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        return self.path

    def bad(self, word: str, **change) -> None:
        with self.assertRaises(ValueError) as err:
            a.load(self.write([GOOD[1], {**GOOD[0], **change}]))
        self.assertIn(word, str(err.exception))

    def test_good_list_is_found_by_name(self) -> None:
        self.assertEqual(set(a.load(self.write(GOOD))), {"유성(柳城)", "낙양"})

    def test_all_five_kinds_pass(self) -> None:
        self.assertEqual(len(a.load(self.write([{**GOOD[0], "이름": k, "갈래": k} for k in a.KINDS]))), 5)

    def test_kind_outside_the_five(self) -> None:
        self.bad("다섯 갈래에 없다", 갈래="통설의 자리")

    def test_empty_reason(self) -> None:
        self.bad("근거를 적지 않았다", 근거="  ")
        self.bad("근거를 적지 않았다", 근거=None)

    def test_no_coordinates(self) -> None:
        self.bad("좌표", 북위=None)
        self.bad("좌표", 동경="120.3")

    def test_same_name_twice(self) -> None:
        self.bad("겹친다", 이름="낙양")

    def test_get_stops_on_unknown_name(self) -> None:
        self.write(GOOD)
        self.assertEqual(a.get("낙양", self.path)["북위"], 34.6)
        with self.assertRaises(KeyError):
            a.get("대방", self.path)

    def test_main_counts_each_kind(self) -> None:
        (self.path.parent / "data").mkdir()
        self.path = self.path.parent / "data/anchors.json"
        out = io.StringIO()
        with mock.patch.object(a, "ROOT", self.path.parent.parent), contextlib.redirect_stdout(out):
            self.assertEqual(a.main(), 1)  # 파일이 없으면 떨어진다
            self.write(GOOD)
            self.assertEqual(a.main(), 0)
        self.assertIn("거리로 구함 1\n새긴 글이 나온 곳 0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
