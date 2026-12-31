"""시대마다 모든 나라를 한 판에 놓은 자리의 검사. 실제로 했던 잘못을 떨어뜨리는지 본다."""
from pathlib import Path
import copy
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import anchors
import check_eras as c
import check_maps as m

ERAS = json.loads((ROOT / "data/eras.json").read_text(encoding="utf-8"))
PASSAGES = m.Data().passages
ANCHORS = anchors.load(ROOT / "data/anchors.json")


class CheckEras(unittest.TestCase):
    def bad(self, change, word: str) -> None:
        e = copy.deepcopy(ERAS)
        change(e)
        got = c.check(e, PASSAGES, ANCHORS)
        self.assertTrue(any(word in g for g in got), f"{word!r}을(를) 잡지 못함: {got}")

    def test_published_places_pass(self) -> None:
        self.assertEqual(c.check(ERAS, PASSAGES, ANCHORS), [])

    def test_border_of_the_size_record_must_hold(self) -> None:
        """169번. 크기를 적은 글의 "서쪽은 백제"가 다른 글에 밀려서는 안 된다."""
        def swap(e):
            p = e["갈래"]["나"]["보기"]["660"]
            p["백제"] = [p["신라"][0], p["신라"][1] + 6]
        self.bad(swap, "신라의 서쪽이 백제")

    def test_size_of_another_time_must_be_told(self) -> None:
        """117번, 163번. 다른 때의 크기를 말없이 쓰지 않는다."""
        self.bad(lambda e: e["때"]["660"]["나라"]["백제"].pop("빌린_크기"), "다른 때의 크기")

    def test_land_goes_on_unless_lost(self) -> None:
        """150번. 잃거나 옮겼다는 글이 없으면 앞의 땅이 이어진다."""
        def move(e):
            for n, p in e["갈래"]["다"]["보기"]["557"].items():
                p[1] -= 8
        self.bad(move, "이어지지 않는다")

    def test_recorded_loss_allows_only_half(self) -> None:
        """잃은 기록이 있는 사이만 절반쯤 이어져도 된다. 적지 않으면 떨어뜨린다."""
        def forget(e):
            for t in e["때"].values():
                t.pop("바뀜", None)
        self.bad(forget, "이어지지 않는다")

    def test_side_must_be_in_the_text(self) -> None:
        self.bad(lambda e: e["때"]["660"]["사방"][0].update(쪽="동북"), "라는 말이")

    def test_rectangle_does_not_hold_a_neighbor(self) -> None:
        """네모로 본 갈래에서는 이웃이 땅 안에 통째로 들면 "서쪽"으로 세지 않는다."""
        def inside(e):
            e["갈래"]["가"]["감쌈"] = False
            p = e["갈래"]["가"]["보기"]["660"]
            p["백제"] = [p["신라"][0], p["신라"][1] - 0.5]
        self.bad(inside, "신라의 서쪽이 백제")


if __name__ == "__main__":
    unittest.main()
