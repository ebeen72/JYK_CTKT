"""닻과 채움을 적는 새 꼴의 자료(data/eras.json)에 거는 규칙. 작은 자료로만 본다."""
from pathlib import Path
import copy
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_eras as c

PASSAGES = {"글1": {"해": [[1, 300]], "글": "夫餘 方二千里 南與高句驪接"}}
OLD = {
    "1리_km": 0.355,
    "때": {"100": {"이름": "2세기", "해": [100, 200],
                 "나라": {"부여": {"크기": [2000, 2000], "크기_원문": "글1"}, "고구려": {"크기": [2000, 2000], "크기_원문": "글1"}},
                 "사방": [{"갑": "부여", "쪽": "남", "을": "고구려", "닿음": True, "원문": "글1"}]}},
    "갈래": {"가": {"감쌈": False, "이어짐": True, "보기": {"100": {"부여": [46.5, 121.0], "고구려": [40.5, 121.0]}}}},
}
FULL = {"뭍": 97, "동서": 100, "남북": 88}
NEW = copy.deepcopy(OLD)
NEW["때"]["100"].update({"1리_km": 0.32, "닻": ["유성(柳城)"], "크기_없음": ["옥저"]})
NEW["갈래"]["가"]["채움"] = {"100": {"부여": FULL, "고구려": dict(FULL, 뭍=0)}}
ANCHORS = {"유성(柳城)": {}}


class NewEras(unittest.TestCase):
    def bad(self, change, word: str) -> None:
        e = copy.deepcopy(NEW)
        change(e)
        got = c.check(e, PASSAGES, ANCHORS)
        self.assertTrue(any(word in g for g in got), f"{word!r}을(를) 잡지 못함: {got}")

    def test_good_new_data_passes(self) -> None:
        self.assertTrue(c.fresh(NEW))
        self.assertEqual(c.check(NEW, PASSAGES, ANCHORS), [])

    def test_old_data_does_not_need_fill_or_anchors(self) -> None:
        self.assertFalse(c.fresh(OLD))
        self.assertEqual(c.check(OLD, PASSAGES), [])
        e = copy.deepcopy(OLD)
        e["때"]["100"]["사방"].append({"갑": "마한", "쪽": "남", "을": "고구려", "닿음": False, "원문": "글1"})
        self.assertEqual(c.check(e, PASSAGES), [])  # 사방에만 나온 이름은 옛 꼴에서 보지 않는다

    def test_each_sign_makes_it_new(self) -> None:
        for change in (lambda e: e["때"]["100"].update({"1리_km": 0.32}), lambda e: e["때"]["100"].update({"닻": []}), lambda e: e["갈래"]["가"].update({"채움": {}})):
            e = copy.deepcopy(OLD)
            change(e)
            self.assertTrue(any("채움이 없다" in g for g in c.check(e, PASSAGES)))

    def test_every_shown_land_has_fill(self) -> None:
        self.bad(lambda e: e["갈래"]["가"]["채움"]["100"].pop("고구려"), "고구려의 채움이 없다")

    def test_fill_is_a_whole_percent(self) -> None:
        for v in (101, -1, 96.5, "97", None, True):
            self.bad(lambda e: e["갈래"]["가"]["채움"]["100"].update(부여=dict(FULL, 동서=v)), "동서이(가) 0~100")

    def test_anchor_must_be_listed(self) -> None:
        self.bad(lambda e: e["때"]["100"]["닻"].append("왜국"), "닻 왜국이(가) data/anchors.json에 없다")
        self.bad(lambda e: e["때"]["100"].pop("닻"), "목록(닻)이 없다")

    def test_land_without_size_is_told(self) -> None:
        def side(e, name):
            e["때"]["100"]["사방"].append({"갑": name, "쪽": "남", "을": "고구려", "닿음": False, "원문": "글1"})
        self.bad(lambda e: side(e, "마한"), "마한: 사방에 있는데 크기도 없고")
        self.bad(lambda e: e["때"]["100"]["나라"]["부여"].pop("크기"), "부여: ")
        e = copy.deepcopy(NEW)
        side(e, "옥저")  # 크기_없음에 적은 나라
        side(e, "유성")  # 닻으로 놓은 자리
        self.assertEqual(c.check(e, PASSAGES, ANCHORS), [])

    def test_land_without_size_is_not_shown(self) -> None:
        self.bad(lambda e: e["갈래"]["가"]["보기"]["100"].update(옥저=[40, 127]), "크기의 기록이 없는 옥저")

    def test_li_of_each_time_is_used(self) -> None:
        """1리가 0.32km면 맞닿고, 0.2km면 두 땅이 떨어진다."""
        self.bad(lambda e: e["때"]["100"].update({"1리_km": 0.2}), "부여의 남쪽이 고구려")
        self.bad(lambda e: e["때"]["100"].update({"1리_km": "0.32"}), "1리_km가 0보다 큰 수가 아니다")
        self.assertEqual(c.M.li_of(NEW, "100"), 0.32)
        self.assertEqual(c.M.li_of({"때": {"100": {}}}, "100"), 0.355)

    def test_unknown_side_or_name_is_told(self) -> None:
        self.bad(lambda e: e["때"]["100"]["사방"][0].update(쪽="위"), "글을 볼 수 없다")


if __name__ == "__main__":
    unittest.main()
