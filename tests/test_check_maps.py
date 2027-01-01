"""지도 검사가, 실제로 했던 잘못을 모두 떨어뜨리는지 본다."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_maps as c

DATA = c.Data()
DATA.passages.update({
    "글-4세기": {"해": [[265, 420]], "언제": "진나라 때", "종류": {"그 밖"}, "글": "在遼東之東千里", "책": "진서"},
    "글-6세기": {"해": [[557, 581]], "언제": "북주 때", "종류": {"크기"}, "글": "東四百八十里 東千三百里", "책": "주서"},
    "글-사방": {"해": [[557, 581]], "언제": "북주 때", "종류": {"크기"}, "글": "地方千里 東四百八十里", "책": "주서"},
    "글-때모름": {"해": [[600, 660]], "언제": "해 없음", "종류": {"크기"}, "글": "", "책": "구당서"},
    "글-뒤의책": {"해": [[557, 581]], "언제": "560년", "종류": {"싸움"}, "글": "", "책": "삼국사기"},
})
VIEW = (-640, -820, 1500, 1420)
LAND = "M-600,-800L400,-800L400,500L-600,500Z"  # 네모난 땅. 오른쪽과 아래는 바다


def svg(body: str, years: str = "557,581", extra: str = "") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" data-years="{years}" viewBox="0 0 1000 947"><svg viewBox="{" ".join(map(str, VIEW))}">'
            f'<defs><clipPath id="c1"><path d="{LAND}"/></clipPath><filter id="soft"><feGaussianBlur stdDeviation="34"/></filter></defs><g data-kind="base"><path d="{LAND}" fill="var(--land)"/></g>'
            f'<g clip-path="url(#c1)">{body}</g>{extra}</svg></svg>')


def rect(cx: float, cy: float, w: float, h: float) -> str:
    return f"M{cx - w / 2},{cy - h / 2}L{cx + w / 2},{cy - h / 2}L{cx + w / 2},{cy + h / 2}L{cx - w / 2},{cy + h / 2}Z"


X, Y = c.project(*DATA.solved["柳城"])
HELD = f'<g data-kind="place" data-role="held" data-src="글-6세기" data-loc="solved:柳城"><circle cx="{X:.0f}" cy="{Y:.0f}" r="8"/></g>'
GOOD = f'<g data-kind="record" data-role="base" data-src="글-6세기" data-loc="solved:柳城" data-size="ew=450;ns=900;km=0.355,0.375" data-box="159.75,319.5"><path d="{rect(X, Y, 165, 330)}" fill="var(--b)" opacity=".9" filter="url(#soft)"/><text x="{X}" y="{Y}">땅</text></g>' + HELD


class CheckMaps(unittest.TestCase):
    def bad(self, text: str, word: str) -> None:
        got = c.check(text, DATA)
        self.assertTrue(any(word in g for g in got), f"{word!r}을(를) 잡지 못함: {got}")

    def test_good_map_passes(self) -> None:
        self.assertEqual(c.check(svg(GOOD), DATA), [])

    def test_other_period_record(self) -> None:
        """다른 때의 기록으로 그린 것(117번)."""
        self.bad(svg(GOOD.replace("글-6세기", "글-4세기")), "때가 지도의 때와 다르다")

    def test_source_without_reason_for_place(self) -> None:
        """원문은 달았으나 한반도에 놓은 까닭이 원문에 없던 것(124번)."""
        self.bad(svg(GOOD.replace(' data-loc="solved:柳城"', "")), "자리의 근거")

    def test_chosen_place_drawn_as_record(self) -> None:
        self.bad(svg(GOOD.replace("solved:柳城", "chosen:柳城;통설의 자리에 놓음")), "정한 자리를 기록처럼")

    def test_line_over_sea(self) -> None:
        """바다 위에 그은 선과 점선(125번)."""
        fan = '<g data-kind="guess" data-src="글-6세기" data-loc="chosen:柳城;동쪽 천여 리의 띠"><path d="M300,0L700,0L700,300Z" fill="none" stroke="red" stroke-dasharray="9 9"/><text x="0" y="0">추정</text></g>'
        self.bad(svg("", extra=fan), "점선")
        self.bad(svg("", extra=fan.replace(' stroke-dasharray="9 9"', "")), "땅 밖으로")

    def test_nation_name_without_source(self) -> None:
        """자리를 풀지 않고 적은 고구려와 신라(126번)."""
        self.bad(svg('<text x="0" y="0">신라</text>'), "근거 표시가 없는 것")
        self.bad(svg('<g data-kind="city"><text x="0" y="0">신라</text></g>'), "도시 목록에 없는")
        self.bad(svg('<g data-kind="ui"><text x="0" y="0">신라</text></g>'), "지도 안쪽")

    def test_size_lost_to_sea(self) -> None:
        """450리를 놓았으나 바다에 빠져 397리만 칠해진 것(129번)."""
        self.bad(svg(GOOD.replace(rect(X, Y, 165, 330), rect(400, 0, 165, 330)).replace("solved:柳城", "measured:柳城;az=90;li=1300;km=0.355;say=東/千三百里")), "물에 빠졌다")
        self.bad(svg(GOOD.replace(rect(X, Y, 165, 330), rect(X, Y, 120, 330))), "동서 450리인데")

    def test_unsure_date_only_as_guess(self) -> None:
        self.bad(svg(GOOD.replace("글-6세기", "글-때모름"), "600,660"), "때가 분명하지 않아")

    def test_guess_must_be_pale_and_named(self) -> None:
        g = GOOD.replace(HELD, "").replace('"record"', '"guess"').replace("solved:柳城", "chosen:柳城;크기만 있어 여기에 놓음") + HELD
        self.bad(svg(g), "진하게")
        self.bad(svg(g.replace(".9", ".5")), "'추정'이라고")
        self.assertEqual(c.check(svg(g.replace(".9", ".5").replace(">땅<", ">땅(추정)<")), DATA), [])

    def test_place_must_sit_on_its_coordinates(self) -> None:
        p = '<g data-kind="place" data-src="글-6세기" data-loc="solved:柳城"><circle cx="{:.0f}" cy="{:.0f}" r="8"/></g>'
        self.assertEqual(c.check(svg(p.format(X, Y)), DATA), [])
        self.bad(svg(p.format(X + 60, Y)), "자리에 있지 않다")

    def test_measured_point_is_recomputed(self) -> None:
        q = c.project(*c.go(*DATA.solved["柳城"], 90, 480 * 0.355))
        p = '<g data-kind="place" data-src="글-6세기" data-loc="measured:柳城;az=90;li=480;km=0.355;say=東/四百八十里"><circle cx="{:.0f}" cy="{:.0f}" r="8"/></g>'
        self.assertEqual(c.check(svg(p.format(*q)), DATA), [])
        self.bad(svg(p.format(X, Y)), "자리에 있지 않다")

    def test_land_starts_from_held_places(self) -> None:
        """크기만 맞추어 고른 자리에 땅을 놓고 싸움은 표에만 적은 것(139번)."""
        self.bad(svg(GOOD.replace(HELD, "").replace('data-role="base" ', "")), "차지한 곳을 품지 않은")
        self.bad(svg(GOOD + HELD.replace('"held"', '"raid"')), "친 곳인")

    def test_raid_needs_land_beside_it(self) -> None:
        """친 곳만 점으로 찍고, 거기까지 어떻게 닿았는지 묻지 않은 것(142번)."""
        x, y = c.project(*DATA.solved["太原"])
        raid = f'<g data-kind="place" data-role="raid" data-src="글-6세기" data-loc="solved:太原"><circle cx="{x:.0f}" cy="{y:.0f}" r="8"/></g>'
        self.bad(svg(GOOD + raid), "건너뛰고 칠 수 없다")

    def test_size_is_the_ground_of_every_map(self) -> None:
        """크기를 바탕으로 깔지 않고 싸움만 놓은 것(143번)."""
        self.bad(svg(HELD), "바탕으로 깔지 않았다")
        self.bad(svg(GOOD.replace(HELD, HELD.replace("solved:柳城", "solved:太原").replace(f'cx="{X:.0f}" cy="{Y:.0f}"', 'cx="{:.0f}" cy="{:.0f}"'.format(*c.project(*DATA.solved["太原"]))))), "바탕의 땅에 들지 않는데")

    def test_ground_is_one_piece(self) -> None:
        two = rect(X, Y, 165, 330) + rect(X + 300, Y, 90, 90)
        self.bad(svg(GOOD.replace(rect(X, Y, 165, 330), two)), "여러 조각")

    def test_layers_do_not_cut_each_other(self) -> None:
        """짙기를 달리해 같은 땅을 겹쳐 칠한 것은 한 덩어리로 본다. 안쪽 겹이 바깥 겹에 구멍을 내지 않는다."""
        inner = f'<path d="{rect(X, Y, 100, 200)}" fill="var(--b)" opacity=".5" filter="url(#soft)"/><path d="{rect(X, Y, 40, 80)}" fill="var(--b)" opacity=".5" filter="url(#soft)"/>'
        self.assertEqual(c.check(svg(GOOD.replace("</g>", inner + "</g>", 1) if GOOD.count("<text") == 0 else GOOD.replace("<text", inner + "<text", 1)), DATA), [])

    def test_misfit_must_be_told(self) -> None:
        """안 맞는 곳을 땅에 덧붙이거나 구멍을 뚫지 않고, 설명에 적으면 통과한다."""
        x, y = c.project(*DATA.solved["北平"])
        far = f'<g data-kind="place" data-role="held" data-src="글-6세기" data-loc="solved:北平"><circle cx="{x:.0f}" cy="{y:.0f}" r="8"/><text x="{x:.0f}" y="{y:.0f}">북평</text></g>'
        self.bad(svg(GOOD + far), "적지 않았다")
        self.assertEqual(c.check(svg(GOOD + far + '<g data-kind="ui"><text x="0" y="560">안 맞은 것: 북평을 품음</text></g>'), DATA), [])

    def test_border_must_fade(self) -> None:
        """정확히 알 수 없는 경계를 딱 끊어 그린 것(152번)."""
        self.bad(svg(GOOD.replace(' filter="url(#soft)"', "")), "딱 끊어")

    def test_same_record_has_one_size(self) -> None:
        """조건에 맞추려고 1리를 바꾸어 바탕의 크기를 늘이고 줄인 것(154번)."""
        self.bad(svg(GOOD.replace('data-box="159.75,319.5"', 'data-box="193,387"')), "원문의 크기가 아니다")

    def test_direction_must_match_the_text(self) -> None:
        """서남쪽이라는 글을 동쪽에 찍은 것(127번)."""
        q = c.project(*c.go(*DATA.solved["柳城"], 180, 480 * 0.355))
        p = '<g data-kind="place" data-src="글-6세기" data-loc="measured:柳城;az=180;li=480;km=0.355;say={}"><circle cx="{:.0f}" cy="{:.0f}" r="8"/></g>'
        self.bad(svg(p.format("東/四百八十里", *q)), "쪽인데 방위")
        self.bad(svg(p.format("南/四百八十里", *q)), "단 원문에 없다")

    def test_distance_must_match_the_text(self) -> None:
        q = c.project(*c.go(*DATA.solved["柳城"], 90, 600 * 0.355))
        p = '<g data-kind="place" data-src="글-6세기" data-loc="measured:柳城;az=90;li=600;km=0.355;say=東/四百八十里"><circle cx="{:.0f}" cy="{:.0f}" r="8"/></g>'
        self.bad(svg(p.format(*q)), "더하면 480리")

    def test_point_on_water(self) -> None:
        q = c.project(*c.go(*DATA.solved["柳城"], 90, 1300 * 0.43))
        self.assertGreater(q[0], 415)
        p = '<g data-kind="place" data-src="글-6세기" data-loc="measured:柳城;az=90;li=1300;km=0.43;say=東/千三百里"><circle cx="{:.0f}" cy="{:.0f}" r="8"/></g>'
        self.bad(svg(p.format(*q)), "물 위에")

    def test_area_needs_a_size(self) -> None:
        self.bad(svg(GOOD.replace(' data-size="ew=450;ns=900;km=0.355,0.375"', "")), "넓이를 받치는")

    def test_chosen_needs_an_anchor(self) -> None:
        g = GOOD.replace('"record"', '"guess"').replace(".9", ".5").replace(">땅<", ">땅(추정)<")
        self.bad(svg(g.replace("solved:柳城", "chosen:한반도;통설을 따라 놓음")), "닻이나 까닭")
        self.bad(svg(g.replace("solved:柳城", "chosen:부여 정림사지;여기에 놓음")), "닻 부여 정림사지")

    def test_later_book_only_as_guess(self) -> None:
        self.bad(svg(GOOD.replace("글-6세기", "글-뒤의책")), "뒤의 책이거나")

    def test_overlap_is_shown_and_explained(self) -> None:
        """땅은 겹쳐도 된다(163, 165, 167번). 비치게 칠하고 언제, 왜 겹치는지 적지 않으면 떨어진다."""
        a = GOOD.replace('data-role="base"', 'data-role="base" data-nation="백제"').replace('data-role="held"', 'data-role="held" data-nation="백제"').replace('opacity=".9"', 'opacity=".5"')
        b = a.replace("백제", "신라")
        note = lambda t: f'<g data-kind="ui"><text x="0" y="-880">{t}</text></g>'
        self.assertEqual(c.check(svg(a), DATA), [])
        self.bad(svg(a + b), "땅이 겹치는데")
        self.bad(svg(a + b + note("겹친 곳: 백제와 신라, 다툰 땅일 수 있음")), "땅이 겹치는데")
        told = [x for x in c.check(svg(a + b + note("겹친 곳: 백제와 신라, 642년. 다툰 땅일 수 있음")), DATA) if "겹치" in x or "가려진다" in x]
        self.assertEqual(told, [])
        self.bad(svg((a + b).replace('opacity=".5"', 'opacity=".9"')), "가려진다")
        self.bad(svg(a + HELD), "어느 나라의 것인지")

    def test_land_leaving_the_map_is_still_measured(self) -> None:
        """"지도 밖으로 더 나감"이라고 적기만 하면 크기를 보지 않던 것을 막는다."""
        note = '<g data-kind="ui"><text x="0" y="-800">지도 밖으로 더 나감: 백제</text></g>'
        a = GOOD.replace('data-role="base"', 'data-role="base" data-nation="백제"').replace('data-role="held"', 'data-role="held" data-nation="백제"')
        self.bad(svg(a + note), "지도 끝에 닿지 않는다")
        self.bad(svg(a.replace(rect(X, Y, 165, 330), rect(X, Y, 1400, 330)) + note), "크게 그렸다")

    def test_square_li_read_as_area(self) -> None:
        """"사방 몇 리"를 넓이로 읽은 땅(209번). 넓이만 맞으면 통과시키지 않는다."""
        side = 355.0
        long = lambda w, h, dx=0: rect(X + dx, Y, w, h)
        note = lambda t: f'<g data-kind="ui"><text x="0" y="-880">{t}</text></g>'
        g = lambda d, more="", src="글-사방", size="ew=1000;ns=1000;km=0.355,0.355": (
            f'<g data-kind="guess" data-role="base" data-read="area" data-src="{src}" data-loc="solved:柳城" data-size="{size}">'
            f'<path data-core="1" d="{d}" fill="var(--b)" opacity=".5" filter="url(#soft)"/>{more}<text x="{X:.0f}" y="{Y:.0f}">땅(추정)</text></g>')
        told = note("넓이로 읽음: 동서 1.4배, 남북 0.7배")
        self.assertEqual(c.check(svg(g(long(side * 1.4, side / 1.4)) + told), DATA), [])
        self.bad(svg(g(long(side * 1.4, side * 1.0)) + told), "넓이가 원문")
        self.bad(svg(g(long(side * 1.4, side / 1.4))), "폭이 원문의 몇 배인지")
        self.bad(svg(g(long(side * 1.4, side / 1.4)) + note("넓이로 읽음: 동서 1.0배, 남북 0.7배")), "폭이 원문의 몇 배인지")
        two = rect(X, Y, 250, 250) + rect(X - 380, Y, 252, 252)
        self.bad(svg(g(two) + note("넓이로 읽음: 동서 1.8배, 남북 0.7배")), "한 덩어리가 아니다")
        self.bad(svg(g(long(side * 1.4, side / 1.4, -330)) + told), "잰 자리를 품지 않는다")
        self.bad(svg(g(long(side * 1.4, side / 1.4), src="글-6세기") + told), "사방 몇 리라는 글이 아니다")
        self.bad(svg(g(long(side * 1.4, side / 1.4), size="ew=1400;ns=714;km=0.355,0.355") + told), "사방 몇 리라는 글이 아니다")
        self.bad(svg(g(long(side * 1.4, side / 1.4)).replace(' data-core="1"', "") + told), "짙은 땅(data-core)")
        self.bad(svg(g(long(320 * 1.4, 320 / 1.4), size="ew=1000;ns=1000;km=0.32,0.32") + told), "1리가 0.355km가 아니다")
        # 해까지 넣어 센 넓이는 그렇게 적은 글이 있고, 지도에 적었을 때만 받는다
        sea = g(rect(300, Y, 500, 252)).replace("solved:柳城", "chosen:柳城;동쪽 해까지 걸쳐 놓음").replace('data-read="area"', 'data-read="area" data-sea="1"')
        self.bad(svg(sea + note("넓이로 읽음: 동서 1.4배, 남북 0.7배. 해까지 넣은 넓이")), "해까지 넣어 셀 글이 없다")
        DATA.passages["글-사방해"] = {**DATA.passages["글-사방"], "글": "各在山海間 地合方千里"}
        far = sea.replace("글-사방", "글-사방해").replace("chosen:柳城", "chosen:柳城")
        got = [z for z in c.check(svg(far + note("넓이로 읽음: 동서 1.4배, 남북 0.7배. 해까지 넣은 넓이")), DATA) if "넓이" in z and "물에" not in z and "뭍" not in z]
        self.assertEqual(got, [])
        self.bad(svg(far + note("넓이로 읽음: 동서 1.4배, 남북 0.7배")), "해까지 넣은 넓이라고 적지")
        # 크기를 빼거나, 테두리와 가지로 넓이만 맞추거나, 해로 채우는 길(감시가 찾은 것)
        self.bad(svg(g(long(900, 40)).replace(' data-size="ew=1000;ns=1000;km=0.355,0.355"', "") + told), "원문의 크기(data-size)가 없다")
        ring = rect(X, Y, 480, 480) + rect(X, Y, 326, 326)
        self.bad(svg(g(ring).replace('data-core="1"', 'data-core="1" fill-rule="evenodd"') + told), "안에 빈 곳이")
        cross = "M" + "L".join(f"{a:.0f},{b:.0f}" for a, b in ((X - 340, Y - 50), (X - 50, Y - 50), (X - 50, Y - 340), (X + 50, Y - 340), (X + 50, Y - 50), (X + 340, Y - 50), (X + 340, Y + 50), (X + 50, Y + 50), (X + 50, Y + 340), (X - 50, Y + 340), (X - 50, Y + 50), (X - 340, Y + 50))) + "Z"
        self.bad(svg(g(cross) + told), "가지를 뻗어")
        self.bad(svg(far + note("넓이로 읽음: 동서 1.4배, 남북 0.7배. 해까지 넣은 넓이이고 뭍은 99%")), "뭍의 비율을 적지 않았거나 다르다")
        wide = f'<path d="{rect(X - 60, Y, 800, 700)}" fill="var(--b)" opacity=".2" filter="url(#soft)"/>'
        self.bad(svg(g(long(side * 1.4, side / 1.4), wide) + told), "옅은 땅이 너무 넓다")

    def test_published_maps_pass(self) -> None:
        """쟁점 문서가 싣는 지도는 모두 본다. 표시가 없으면 떨어진다."""
        for p in c.embedded():
            if p.name not in c.UNMARKED:
                with self.subTest(p.name):
                    self.assertEqual(c.check(p.read_text(encoding="utf-8"), DATA), [])


if __name__ == "__main__":
    unittest.main()
