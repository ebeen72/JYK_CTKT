import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import sources  # noqa: E402

# AGENTS.md 0절의 크기 표: 나라, 때, 책, 원문
SIZES = [
    ("고조선", "기원전 2세기", "사기", "方數千里"),
    ("부여", "3세기", "삼국지", "方可二千里"), ("부여", "2세기", "후한서", "二千里"),
    ("삼한", "2세기", "후한서", "地合方四千餘里"), ("삼한", "3세기", "삼국지", "方可四千里"),
    ("고구려", "2세기", "후한서", "地方二千里"), ("고구려", "3세기", "삼국지", "方可二千里"),
    ("고구려", "435년", "위서", "東西二千里"),
    ("고구려", "600년", "수서", "東西二千里"), ("고구려", "600년", "통전", "東西六千里"),
    ("고구려", "7세기", "구당서", "東西三千一百里南北二千里"), ("고구려", "7세기", "괄지지", "東西千三百里南北二千里"),
    ("백제", "5세기", "송서", "遼西"), ("백제", "6세기", "주서", "東西四百五十里南北九百餘里"),
    ("신라", "7세기", "구당서", "東西千里南北二千里"), ("신라", "7세기", "신당서", "三千里"),
    ("발해", "700년", "구당서", "地方二千里"), ("발해", "7세기", "신당서", "地方五千里"),
]


class SourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = sources.load()

    def test_when(self):
        self.assertEqual(sources.parse_when("7세기"), (601, 700))
        self.assertEqual(sources.parse_when("기원전 2세기"), (-200, -101))
        self.assertEqual(sources.parse_when("642년"), (642, 642))

    def test_every_size_record_is_found_by_nation_time_book_and_text(self):
        for nation, when, book, text in SIZES:
            with self.subTest(nation=nation, when=when, book=book):
                kind = "" if book == "송서" else "크기"
                found = sources.find(self.items, nation, when, kind, text)
                self.assertTrue(any(f"『{book}』" in i["책"] for i in found))

    def test_record_of_another_time_is_not_returned(self):
        for nation, when, book, text in [("고구려", "642년", "위서", "東西二千里"), ("신라", "3세기", "구당서", "東西千里"),
                                         ("백제", "3세기", "주서", "東西四百五十里"), ("발해", "6세기", "구당서", "地方二千里")]:
            with self.subTest(nation=nation, when=when):
                found = sources.find(self.items, nation, when, "크기", text)
                self.assertFalse(any(f"『{book}』" in i["책"] for i in found))

    def test_ids_are_unique_and_fields_are_filled(self):
        ids = [i["번호"] for i in self.items]
        self.assertEqual(len(ids), len(set(ids)))
        for item in self.items:
            self.assertTrue(item["책"] and item["쓰임"], item["번호"])
            self.assertTrue(set(sum((u["종류"] for u in item["쓰임"]), [])) <= set(sources.KINDS), item["번호"])

    def test_page_is_built_from_the_list(self):
        self.assertEqual(sources.PAGE.read_text(encoding="utf-8"), sources.render(self.items))
        self.assertFalse(re.search(r"codex|agy|advisor|서브에이전트|khistory|local_sources|C:/", sources.PAGE.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
