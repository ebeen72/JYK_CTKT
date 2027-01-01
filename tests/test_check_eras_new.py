"""땅 덩이의 자료에 거는 규칙. 작은 자료로만 본다. 바탕은 통과하고, 하나씩 바꾸면 그 까닭으로 떨어진다."""
from pathlib import Path
import copy
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_eras as c

PASSAGES = {
    "고1": {"해": [[25, 220]], "글": "高句驪 在遼東之東千里 南與朝鮮 濊貊 北與夫餘接 地方二千里"},
    "한1": {"해": [[25, 220]], "글": "馬韓在西 其北與樂浪 地合方四千餘里"},
    "지안": {"해": [[242, 245]], "글": "毌丘儉"},
    "옮김": {"해": [[502, 521]], "글": "遷居南韓地"},
    "공주": {"해": [[525, 525]], "글": "寧東大將軍百濟斯麻王"},
    "크6": {"해": [[557, 581]], "글": "東西四百五十里 南北九百餘里"},
    "망함": {"해": [[660, 660]], "글": "平百濟"},
    "경주": {"해": [[661, 661]], "글": "太宗武烈大王之碑"},
}
CONDITIONS = [
    {"이름": "요동의 동쪽 천 리", "나라": "고구려", "해": [25, 220], "원문": "고1"},
    {"이름": "낙랑의 남쪽", "나라": "삼한", "해": [25, 220], "원문": "한1"},
    {"이름": "지안의 관구검 글", "나라": "고구려", "해": [242, 245], "원문": "지안"},
    {"이름": "남한의 땅으로 옮겨 삶", "나라": "백제", "해": [502, 521], "원문": "옮김"},
    {"이름": "공주의 지석", "나라": "백제", "해": [525, 525], "원문": "공주"},
    {"이름": "경주의 비", "나라": "신라", "해": [661, 661], "원문": "경주"},
]
ERAS = {
    "1리_km": 0.355,
    "때": {
        "49년": {"이름": "49년", "해": [25, 49], "1리_km": 0.32, "나라": {"고구려": {"크기": [2000, 2000], "크기_원문": "고1"}, "삼한": {"크기": [4000, 4000], "크기_원문": "한1"}}, "크기_없음": ["백제"],
                "사방": [{"갑": "고구려", "쪽": "북", "을": "부여", "원문": "고1"}]},
        "3세기": {"이름": "3세기", "해": [201, 265], "나라": {"고구려": {"크기": [2000, 2000], "크기_원문": "고1"}}, "크기_없음": ["백제"]},
        "6세기": {"이름": "502~556년", "해": [502, 556], "나라": {"백제": {"크기": [450, 900], "크기_원문": "크6", "빌린_크기": "6세기 후반의 크기"}}, "크기_없음": ["고구려", "신라"]},
        "660년": {"이름": "600~660년", "해": [600, 660], "나라": {}, "크기_없음": ["고구려", "백제", "신라"]},
        "통일": {"이름": "통일한 뒤", "해": [675, 841], "나라": {}, "크기_없음": ["신라"]},
    },
    "땅": [
        {"나라": "고구려", "이름": "요동의 동쪽", "얻음": {"해": [25, 220], "원문": "고1"}, "잃음": {"해": 660, "원문": "망함"}, "조건": ["요동의 동쪽 천 리"], "때": ["49년", "3세기", "6세기", "660년"], "짙음": ["49년", "3세기"]},
        {"나라": "고구려", "이름": "지안", "얻음": {"해": [242, 245], "원문": "지안"}, "잃음": {"해": [660, 660], "원문": "망함"}, "조건": ["지안의 관구검 글"], "때": ["3세기", "6세기", "660년"], "짙음": ["3세기"]},
        {"나라": "삼한", "이름": "마한과 진한", "얻음": {"해": [25, 220], "원문": "한1"}, "잃음": None, "조건": ["낙랑의 남쪽"], "때": ["49년", "3세기", "6세기", "660년", "통일"], "짙음": ["49년"]},
        {"나라": "백제", "이름": "공주 언저리", "얻음": {"해": [502, 521], "원문": "옮김"}, "잃음": {"해": [660, 660], "원문": "망함"}, "조건": ["남한의 땅으로 옮겨 삶", "공주의 지석"], "때": ["6세기", "660년"], "짙음": ["6세기"]},
        {"나라": "신라", "이름": "경주 언저리", "얻음": {"해": [661, 661], "원문": "경주"}, "잃음": None, "조건": ["경주의 비"], "때": ["통일"], "짙음": []},
    ],
    "자리를_모름": {"49년": ["백제"], "3세기": ["백제"], "6세기": ["신라"], "660년": ["신라"]},
    "시험": {"6세기의 백제": {"때": "6세기", "조건": ["남한의 땅으로 옮겨 삶", "공주의 지석"],
                         "자리": {"공주": {"남한의 땅으로 옮겨 삶": True, "공주의 지석": True}, "유성": {"남한의 땅으로 옮겨 삶": False, "공주의 지석": False}}}},
    "갈래": {},
}
GOGURYEO, JIAN, SAMHAN, BAEKJE, SILLA = range(5)


class Eras(unittest.TestCase):
    def found(self, change) -> list[str]:
        e, k = copy.deepcopy(ERAS), copy.deepcopy(CONDITIONS)
        change(e, k)
        return c.check(e, k, PASSAGES)

    def bad(self, change, *words: str) -> None:
        """바꾼 것 하나가 그 까닭 하나로만 떨어진다."""
        got = self.found(change)
        self.assertEqual(len(got), 1, got)
        for w in words:
            self.assertIn(w, got[0])

    def good(self, change) -> None:
        self.assertEqual(self.found(change), [])

    def test_good_data_passes(self) -> None:
        self.good(lambda e, k: None)

    # 고치기 전의 자료에 있던 세 잘못(212번)
    def test_old_mistake_jian_text_of_245_on_the_first_century(self) -> None:
        """25~265년을 한 때로 묶고 245년에 새긴 지안의 글을 걸었다."""
        def change(e, k):
            e["때"]["49년"]["해"] = [25, 265]
            e["땅"][GOGURYEO]["조건"].append("지안의 관구검 글")
        self.bad(change, "242년의 조건 '지안의 관구검 글'", "앞의 때 49년(25~265년)")

    def test_old_mistake_gyeongju_stone_after_661_on_600_660(self) -> None:
        """600~660년에 661년 뒤에 세운 경주의 비를 걸었다."""
        def change(e, k):
            e["땅"].append({**copy.deepcopy(e["땅"][SILLA]), "이름": "660년 앞의 경주", "얻음": {"해": [502, 521], "원문": "옮김"}, "때": ["660년", "통일"]})
        self.bad(change, "661년의 조건 '경주의 비'", "앞의 때 660년(600~660년)")

    def test_old_mistake_samhan_must_hold_later_nations(self) -> None:
        """1~3세기의 삼한에 "뒤의 백제와 신라를 품음"을 걸었다. 기록이 아니어서 목록에 없다."""
        self.bad(lambda e, k: e["땅"][SAMHAN]["조건"].append("뒤의 백제와 신라를 품음"), "마한과 진한", "'뒤의 백제와 신라를 품음'이(가) data/conditions.json에 없다")

    def test_sixty_years_is_the_limit(self) -> None:
        def start(y):
            def change(e, k):
                e["때"]["3세기"]["해"] = [y, 265]
            return change
        self.good(start(182))
        self.bad(start(181), "242년의 조건", "3세기(181~265년)")

    def test_condition_list_is_checked(self) -> None:
        self.bad(lambda e, k: k[4].update(원문="없는 글"), "조건 '공주의 지석': 원문 없는 글")
        self.bad(lambda e, k: k.append(dict(k[4])), "같은 이름이 둘이다")
        # 조건의 해만 앞뒤로 늘려 적으면 다른 때에 걸 수 있게 되므로 막는다
        self.bad(lambda e, k: k[2].update(해=[25, 245]), "조건 '지안의 관구검 글'", "25~245년이 원문 지안의 해 242~245년을 벗어난다")
        self.bad(lambda e, k: k[1].update(해=[25, 300]), "조건 '낙랑의 남쪽'", "벗어난다")

    def test_side_told_by_a_condition_is_in_its_text(self) -> None:
        self.good(lambda e, k: k[1].update(말="마한의 북쪽은 낙랑"))
        self.bad(lambda e, k: k[1].update(말="마한의 동쪽은 낙랑"), '"동쪽은 낙랑"의 방향이나 이름이 한1에 없다')
        self.bad(lambda e, k: k[1].update(말="마한의 북쪽은 대방"), '"북쪽은 대방"의 방향이나 이름이 한1에 없다')

    def test_land_without_conditions_is_not_failed_here(self) -> None:
        self.good(lambda e, k: e["땅"][SAMHAN].update(조건=[], 짙음=[]))

    def test_gain_needs_a_text(self) -> None:
        self.bad(lambda e, k: e["땅"][BAEKJE]["얻음"].pop("원문"), "얻음의 해나 원문이 없다")
        self.bad(lambda e, k: e["땅"][BAEKJE]["얻음"].update(원문="없는 글"), "얻음의 원문 없는 글이(가) 목록에 없다")
        self.bad(lambda e, k: e["땅"][BAEKJE].update(얻음=None), "얻음의 해나 원문이 없다")

    def test_land_does_not_come_before_its_gain(self) -> None:
        self.bad(lambda e, k: e["땅"][SAMHAN]["얻음"].update(해=[201, 220]), "얻은 해(201년)보다 앞의 때 49년에 나온다")

    def test_land_does_not_vanish_without_a_text(self) -> None:
        self.bad(lambda e, k: e["땅"][BAEKJE].update(잃음=None), "통일부터 사라졌는데 잃음의 해나 원문이 없다")
        self.bad(lambda e, k: e["땅"][BAEKJE]["잃음"].pop("원문"), "통일부터 사라졌는데 잃음의 해나 원문이 없다")
        self.bad(lambda e, k: e["땅"][BAEKJE]["잃음"].update(원문="없는 글"), "잃음의 원문 없는 글이(가) 목록에 없다")
        self.bad(lambda e, k: e["땅"][BAEKJE]["잃음"].update(해=[900, 900]), "잃은 해(900년)가 그 뒤다")
        self.good(lambda e, k: e["땅"][BAEKJE]["잃음"].update(해=[841, 850]))

    def test_order_is_by_year_not_by_writing(self) -> None:
        self.good(lambda e, k: e.update(때=dict(reversed(e["때"].items()))))

    def test_land_that_comes_back_is_another_piece(self) -> None:
        def change(e, k):
            e["땅"][SAMHAN].update(때=["49년", "6세기", "660년", "통일"], 잃음={"해": 220, "원문": "한1"})
        self.bad(change, "사라졌다가 6세기에 다시 나온다")

    def test_dark_needs_a_text_of_that_time(self) -> None:
        self.bad(lambda e, k: e["땅"][BAEKJE]["짙음"].append("660년"), "660년의 글이 하나도 없는데 짙음에 들었다")
        self.bad(lambda e, k: e["땅"][BAEKJE]["짙음"].append("3세기"), "짙음의 3세기이(가) 땅의 때에 없다")

    def test_every_nation_is_placed_or_unknown(self) -> None:
        self.bad(lambda e, k: e["자리를_모름"].pop("49년"), "49년 백제: 땅에도 '자리를_모름'에도 없다")
        self.bad(lambda e, k: (e["때"]["통일"]["나라"].update(발해={"크기": [2000, 2000], "크기_원문": "고1", "빌린_크기": "앞의 크기"})), "통일 발해: 땅에도")

    def test_every_place_gets_the_same_conditions(self) -> None:
        seat = lambda e: e["시험"]["6세기의 백제"]["자리"]
        self.bad(lambda e, k: seat(e)["유성"].pop("공주의 지석"), "유성에 댄 조건이 묶음의 조건과 다르다(공주의 지석)")
        self.bad(lambda e, k: seat(e)["공주"].update({"낙랑의 남쪽": True}), "공주에 댄 조건이 묶음의 조건과 다르다(낙랑의 남쪽)")
        self.bad(lambda e, k: seat(e)["유성"].update({"공주의 지석": None}), "유성에 대지 않고 비워 둔 조건")
        self.assertEqual(len(self.found(lambda e, k: e["시험"]["6세기의 백제"]["조건"].remove("공주의 지석"))), 2)  # 모두 똑같아도 묶음과 다르면 떨어진다

    def test_tests_use_listed_conditions_of_their_time(self) -> None:
        def add(name):
            def change(e, k):
                t = e["시험"]["6세기의 백제"]
                t["조건"].append(name)
                for s in t["자리"].values():
                    s[name] = True
            return change
        self.bad(add("경주의 비"), "시험 '6세기의 백제': 661년의 조건 '경주의 비'")
        self.bad(add("통설의 자리"), "'통설의 자리'이(가) data/conditions.json에 없다")

    def test_size_of_another_time_must_be_told(self) -> None:
        """117번, 163번. 다른 때의 크기를 말없이 쓰지 않는다."""
        self.bad(lambda e, k: e["때"]["6세기"]["나라"]["백제"].pop("빌린_크기"), "6세기 백제: 다른 때의 크기")
        self.bad(lambda e, k: e["때"]["6세기"]["나라"]["백제"].update(크기_원문="없는 글"), "크기의 원문 없는 글이(가) 목록에 없다")
        self.bad(lambda e, k: e["때"]["6세기"]["나라"]["백제"].pop("크기"), "크기도 없고 '크기_없음'에도 없다")

    def test_li_is_a_number(self) -> None:
        for v in (0, "0.32", True):
            self.bad(lambda e, k: e["때"]["49년"].update({"1리_km": v}), "1리_km가 0보다 큰 수가 아니다")

    def test_side_must_be_in_the_text(self) -> None:
        self.bad(lambda e, k: e["때"]["49년"]["사방"][0].update(쪽="서"), "고구려의 서쪽이 부여라는 말이 고1에 없다")
        self.bad(lambda e, k: e["때"]["49년"]["사방"][0].update(을="신라"), "라는 말이 고1에 없다")
        self.bad(lambda e, k: e["때"]["49년"]["사방"][0].update(쪽="위"), "글을 볼 수 없다")

    def test_dropped_lanes_do_not_come_back(self) -> None:
        self.bad(lambda e, k: e.update(갈래={"가": {"보기": {}}}), "묶은 갈래가 남아 있다(가)")
        self.assertIn("땅 덩이의 꼴이 아니다", c.check({"때": {}, "갈래": {"가": {}}}, [], {})[0])

    def test_unknown_time_is_told(self) -> None:
        self.assertIn("때 7세기이(가) 때의 목록에 없다", " ".join(self.found(lambda e, k: e["땅"][SAMHAN]["때"].append("7세기"))))


if __name__ == "__main__":
    unittest.main()
