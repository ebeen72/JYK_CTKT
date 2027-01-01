"""원문의 크기를 옅은 네모로 깐 지도에 거는 규칙. 임시 폴더의 작은 자료로만 본다."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_maps as c

FILES = {"passages.jsonl": {"원문": "方二千里", "책": "삼국지", "쓰임": [{"번호": "글1", "해": [1, 300], "언제": "3세기", "종류": ["크기"]}]},
         "solved_places.json": {"고을": {"가운데": [37.0, 121.0]}}, "map_places.json": {"새긴 글": {}, "도시": {}}}
LAND = "M-600,-800L200,-800L200,500L-600,500Z"  # 동쪽 200km부터는 바다
SQUARE = "M-320,-160L320,-160L320,160L-320,160Z"  # 2,000 × 1,000리, 1리 0.32km
ON_LAND = "M-320,-160L200,-160L200,160L-320,160Z"
AT = 'data-kind="guess" data-src="글1" data-loc="solved:가운데"'
PALE = f'<g {AT} data-size="부여"><path d="{SQUARE}" fill="red" opacity=".2"/></g>'
DARK = f'<g {AT} clip-path="url(#c1)" data-role="base" data-land="부여" data-size="ew=2000;ns=1000;km=0.32,0.32" data-fill="81" data-box="-320,-160,320,160"><path d="{ON_LAND}" fill="red" opacity=".5" filter="url(#soft)"/></g>'
TEXT = f'<g {AT} data-land="부여"><text x="0" y="0">부여(추정)</text><text x="0" y="30">원문의 크기 가운데 뭍 81%</text><text x="0" y="60">크기가 모자람</text></g>'


def svg(body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" data-years="100,200" viewBox="0 0 1000 947"><svg viewBox="-640 -820 1500 1420">'
            f'<defs><clipPath id="c1"><path d="{LAND}"/></clipPath><filter id="soft"><feGaussianBlur stdDeviation="34"/></filter></defs>'
            f'<g data-kind="base"><path d="{LAND}" fill="green"/></g>{body}</svg></svg>')


class NewMaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "data").mkdir()
            for name, v in FILES.items():
                (Path(tmp) / "data" / name).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
            cls.data = c.Data(Path(tmp))

    def good(self, body: str) -> None:
        self.assertEqual(c.check(svg(body), self.data), [])

    def bad(self, body: str, word: str) -> None:
        got = c.check(svg(body), self.data)
        self.assertTrue(any(word in g for g in got), f"{word!r}을(를) 잡지 못함: {got}")

    def test_good_map_passes(self) -> None:
        self.good(PALE + DARK + TEXT)

    def test_old_map_is_not_touched(self) -> None:
        """값이 나라 이름인 data-size가 없으면 새 규칙을 걸지 않는다."""
        old = DARK.replace(' data-fill="81" data-box="-320,-160,320,160"', ' data-box="640,320"').replace("km=0.32,0.32", "km=0.25,0.32")
        self.good(old + TEXT.replace("원문의 크기 가운데 뭍 81%", "").replace("크기가 모자람", ""))

    def test_painted_land_is_measured(self) -> None:
        """모자란 것은 글로 적었으면 되고, 넘치는 것은 떨어진다. 크기를 달지 않은 바탕의 땅도 떨어진다."""
        self.bad(PALE + DARK.replace("ew=2000", "ew=1000") + TEXT, "동서 1000리인데")
        self.bad(PALE + DARK.replace(' data-size="ew=2000;ns=1000;km=0.32,0.32"', "") + TEXT, "원문의 크기(data-size)가 없다")

    def test_place_from_the_dropped_lanes_is_refused(self) -> None:
        """한 나라를 한 지역에 놓고 처음부터 끝까지 묶어 푼 자리(joint)는 자리의 근거가 되지 못한다(210번)."""
        self.bad(PALE + DARK.replace("solved:가운데", "joint:가/100/부여") + TEXT, "자리의 근거를 확인할 수 없다")

    def test_carried_land_needs_a_reason(self) -> None:
        """앞 시기의 땅은 네모가 없어도 되지만, 그렇게 적지 않으면 크기 검사를 피하는 길이 된다(209번 감시)."""
        old = f'<g data-kind="guess" data-src="글1" data-loc="solved:가운데" clip-path="url(#c1)" data-role="neighbor" data-land="삼한"><path d="{ON_LAND}" fill="red" opacity=".2" filter="url(#soft)"/></g>'
        say = lambda t: f'<g data-kind="guess" data-src="글1" data-loc="solved:가운데" data-nation="삼한"><text x="0" y="200">삼한{t}(추정)</text></g>'
        words = lambda t, o=old: [z for z in c.check(svg(PALE + DARK + TEXT + o + say(t)), self.data) if "삼한" in z and "겹치" not in z]
        self.assertEqual(words("의 앞 시기 땅"), [])
        self.assertTrue(any("까닭" in z for z in words("")))
        self.assertTrue(any("진하게" in z for z in words("의 앞 시기 땅", old.replace('opacity=".2"', 'opacity=".65"'))))

    def test_square_for_every_land(self) -> None:
        other = '<g data-kind="guess" data-src="글1" data-loc="solved:가운데" data-land="삼한"><text x="0" y="0">삼한</text></g>'
        self.bad(PALE + DARK + TEXT + other, "삼한: 원문의 크기를 깐 네모(data-size)가 0개다")
        self.bad(PALE + PALE + DARK + TEXT, "부여: 원문의 크기를 깐 네모(data-size)가 2개다")
        self.bad(PALE + DARK.replace(' data-land="부여"', ' data-nation="부여"'), "나라(data-land)가 없다")
        self.bad(PALE, "칠한 땅(data-land)이 없다")

    def test_square_is_pale_and_drawn(self) -> None:
        self.bad(PALE.replace('opacity=".2"', 'opacity=".9"') + DARK + TEXT, "네모를 진하게 칠했다")
        self.bad(PALE.replace(f'd="{SQUARE}"', 'd=""') + DARK + TEXT, "그린 것(path)이 없다")

    def test_fill_is_written(self) -> None:
        self.bad(PALE + DARK.replace(' data-fill="81"', "") + TEXT, "뭍의 비율(data-fill)이 없거나")
        self.bad(PALE + DARK.replace('data-fill="81"', 'data-fill="181"') + TEXT, "뭍의 비율(data-fill)이 없거나")

    def test_box_is_inside_the_map(self) -> None:
        self.bad(PALE + DARK.replace("-320,-160,320,160", "-660,-160,-20,160") + TEXT, "지도 밖으로 나간다")
        self.bad(PALE + DARK.replace("-320,-160,320,160", "640,320") + TEXT, "x0,y0,x1,y1이 아니다")

    def test_box_holds_the_square(self) -> None:
        self.bad(PALE + DARK.replace("-320,-160,320,160", "-300,-160,320,160") + TEXT, "data-box 밖으로 나간다")

    def test_box_is_the_recorded_size(self) -> None:
        """네모의 크기는 그때의 1리로 잰 원문의 크기여야 한다."""
        self.bad(PALE + DARK.replace("-320,-160,320,160", "-400,-200,400,200") + TEXT, "바탕의 땅이 원문의 크기가 아니다")

    def test_going_out_of_the_map_is_no_excuse(self) -> None:
        self.bad(PALE + DARK + TEXT + '<g data-kind="ui"><text x="0" y="590">지도 밖으로 더 나감: 부여</text></g>', "'지도 밖으로 더 나감'이라고 적었다")

    def test_percent_is_told_and_same(self) -> None:
        self.bad(PALE + DARK + TEXT.replace("원문의 크기 가운데 뭍 81%", ""), "뭍 N%'라고 적지 않았다")
        self.bad(PALE + DARK + TEXT.replace("뭍 81%", "뭍 95%"), "글에는 뭍 95%인데 data-fill은 81")

    def test_percent_may_stand_in_the_notes(self) -> None:
        note = '<g data-kind="ui"><text x="0" y="590">{}: 원문의 크기 가운데 뭍 81%, 크기가 모자람</text></g>'
        plain = TEXT.replace("원문의 크기 가운데 뭍 81%", "").replace("크기가 모자람", "")
        self.good(PALE + DARK + plain + note.format("부여"))
        self.bad(PALE + DARK + plain + note.format("다른 나라"), "뭍 N%'라고 적지 않았다")

    def test_shortage_is_told_under_90(self) -> None:
        self.bad(PALE + DARK + TEXT.replace("크기가 모자람", ""), "'크기가 모자람'이라고 적지 않았다")
        self.good(PALE + DARK.replace('data-fill="81"', 'data-fill="90"') + TEXT.replace("81%", "90%").replace("크기가 모자람", ""))
        self.bad(PALE + DARK.replace('data-fill="81"', 'data-fill="89"') + TEXT.replace("81%", "89%").replace("크기가 모자람", ""), "'크기가 모자람'이라고 적지 않았다")

    def test_li_of_each_time(self) -> None:
        self.assertEqual(c.li_of({"1리_km": 0.4, "때": {"100": {"1리_km": 0.32}, "200": {}}}, "100"), 0.32)
        self.assertEqual(c.li_of({"1리_km": 0.4, "때": {"200": {}}}, "200"), 0.4)
        self.assertEqual(c.li_of({"때": {}}, "100"), 0.355)


if __name__ == "__main__":
    unittest.main()
