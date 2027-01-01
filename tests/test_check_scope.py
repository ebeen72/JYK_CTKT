"""한 시기의 기록으로 다른 때나 나라 전체를 판정한 문장을 찾는 검사(src/check_scope.py)의 시험."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_scope as c

# 고치기 전에 문서에 있던 다섯 문장(210, 211번)
OLD = {
    "나": "- 이 저장소에 모은 5세기와 6세기의 새긴 글은 모두 한반도와 그 북쪽에서 나왔다. 고구려, 백제, 신라의 것이 그렇다. 6세기의 세 나라를 대륙의 하북이나 산동에 놓는 데에는 맞지 않는 기록이다.",
    "가": "- **435년의 도읍은 읽는 방법에 따라 지금의 평양 언저리에 닿는다.** 요동성(추정)에서 동남쪽 천 리로 읽으면 새긴 글이 나온 평양에서 22km다. 대륙에 도읍이 있었다는 견해에 불리하다.",
    "가 ": "- **대륙에 도읍이 있었다는 견해에 불리하다.** 요동성(추정)에서 『위서』가 적은 \"遼東南一千餘里\"(435년. [원문](#w-고구려4-5세기-고4-1))를 동남쪽 천 리로 읽으면 평양에서 22km 되는 곳에 닿는다.",
    "다": "- **통설의 자리에는 49년의 글이 맞지 않는 기록으로 남는다.** 1~3세기 고구려를 압록강 가운데쯤의 나라로만 두면, 사방 2,000리를 다 주어도 네 군의 옆에 닿지 않는다.",
    "라": "- **하북에 요동이나 도읍이 있었다는 자리는 낙양에서의 거리(후한)와 장안에서의 거리(7세기)에 맞지 않는다.** 640년의 네 거리만으로는 가리지 못한다.",
}
# 지금 문서에 있는, 때를 밝혀 적은 문장
GOOD = [
    "- **435년의 도읍이 하북에 있었다는 견해에는 불리하다.** 다른 때의 도읍까지 말해 주지는 않는다. 6세기의 새긴 글이 나온 평양에서 22km 되는 곳에 닿는다.",
    "**대륙에만 있었다는 견해**는 525년에 맞지 않는 기록이 있다. 무령왕릉 지석이 공주의 무덤에서 나왔다. 이 기록으로 다른 때를 부정하지 않는다.",
    "- **진나라 때(265~420년) 내내 백제의 땅이 한반도 안에만 있었다는 견해는 원문대로라면 성립할 수 없다.** 『양서』가 그 사이에 백제가 차지했다고 적은 요서군이 대륙에 있기 때문이다.",
    "- **이 저장소에 모은 5세기와 6세기의 새긴 글은 모두 한반도와 그 북쪽에서 나왔다.** 고구려, 백제, 신라의 것이 그렇다. 새긴 해에 그곳이 그 나라와 관련이 있었다는 기록이다. 그 앞 시기의 자리나, 같은 해에 다른 곳에도 땅이 있었는지는 이 글들로 정할 수 없다.",
    "- **통설의 자리에는 49년의 글이 맞지 않는 기록으로 남는다.** 49년의 고구려를 압록강 가운데쯤의 나라로만 두면, 사방 2,000리를 다 주어도 네 군의 옆에 닿지 않는다.",
    "- **후한 때의 요동을 하북에 놓으면 낙양에서의 거리에 맞지 않고, 7세기의 도읍을 하북에 놓으면 장안에서의 거리에 맞지 않는다.** 두 거리는 저마다 그때에만 쓴다.",
    "- **525년에는 백제 왕의 무덤이 한반도의 공주에 있었다.** 그해에도 백제가 대륙에만 있었다는 견해와는 맞지 않는 기록이다.",
    "- **한반도에만 있었다는 견해는 490년에 맞지 않는 기록이 있다.** 성립할 수 없다고는 적지 않는다.",
    "- **대륙에만 있었다는 견해는 472~475년과 660년에 맞지 않는 기록이 있다.**",
    "- **7세기의 3,100리는 요수의 동쪽에만 두는 견해와 맞지 않는 기록이다.** 해가 적혀 있지 않고 같은 때의 1,300리와 달라, 성립할 수 없다고는 적지 않는다.",
    "- 660년의 백제 도읍이 산동이나 하북이었다는 주장과는 맞지 않는다.",
    "- 502~521년을 다룬 기사에 나온다. 525년에는 공주에 왕의 지석이 묻혔다. 백제가 처음부터 한곳에만 있었다는 말과는 맞지 않는다.",
    "- 다만 부여의 자리가 적혀 있지 않아, 한강 언저리에만 있었다는 견해를 이 기록만으로 가르지는 못한다.",
    "| 진나라 때(265~420년). 언제까지인지는 없음 | **하나로 정해진 통설이 없음.** 요서를 인정하지 않는 견해는 원문대로라면 **성립할 수 없음** | 요서를 차지함 |",
    "- 앞서 이 표는 두 자리를 안 맞음이라고 적었다가 같은 방향의 규칙으로 고쳤다.",
    "> 대륙에 도읍이 있었다는 견해에 불리하다.",
]


class Scope(unittest.TestCase):
    def found(self, text: str) -> list[str]:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.md"
            p.write_text(text + "\n", encoding="utf-8")
            return c.check(p)

    def bad(self, kind: str, text: str) -> None:
        got = self.found(text)
        self.assertTrue(any(f" {kind}. " in g for g in got), f"{kind}로 잡지 못함: {text} {got}")

    def test_five_old_sentences_are_caught(self) -> None:
        for kind, text in OLD.items():
            with self.subTest(text[:40]):
                self.bad(kind.strip(), text)
                self.assertEqual(len(self.found(text)), 1)

    def test_dated_sentences_pass(self) -> None:
        for text in GOOD:
            with self.subTest(text[:40]):
                self.assertEqual(self.found(text), [])

    def test_same_mistake_in_other_words(self) -> None:
        """옛 문장의 글자만 외운 검사가 아닌지 본다."""
        self.bad("가", "- 백제가 산동에 있었다는 주장은 성립할 수 없다.")
        self.bad("가", "- 신라를 한반도에만 두는 설명과는 맞지 않는다.")
        self.bad("가", "- 백제가 한반도에만 있었다는 견해는 북위의 기병이 들어갔다는 글과 맞지 않는다.")
        self.bad("나", "- 무령왕의 지석이 공주에서 나왔다. 백제를 대륙에 놓는 데에는 맞지 않는 기록이다.")
        self.bad("나", "- 525년의 지석은 대륙에 백제가 있었다고 보기에 불리하다.")
        self.bad("다", "- 통설에는 245년의 비와 맞지 않는 기록이 있다. 3세기의 고구려를 하북에 놓으면 닿지 않는다.")
        self.bad("라", "- 백제가 그때 산동에 있었다는 자리는 660년의 기록과 5세기의 크기에 맞지 않는다.")

    def test_inscriptions_of_different_times_are_not_tied_to_one_place(self) -> None:
        self.bad("마", "- 새긴 글 다섯 곳(지안, 덕흥리, 공주, 부여, 경주)을 모두 지키는 자리는 한반도뿐이다.")
        self.assertEqual(self.found("- 새긴 글 다섯 곳은 새긴 해가 저마다 달라, 그해의 지도에만 썼다."), [])

    def test_table_cell_takes_the_time_of_its_row_only(self) -> None:
        self.bad("가", "| 백제 | 대륙에만 있었다는 견해는 맞지 않는다 |")
        self.assertEqual(self.found("| 525년 | 대륙에만 있었다는 견해는 맞지 않는다 |"), [])
        self.assertEqual(len(self.found("| 525년 | 대륙 |\n| 백제 | 대륙에만 있었다는 견해는 맞지 않는다 |")), 1)

    def test_time_in_a_link_address_is_not_a_time(self) -> None:
        self.bad("가", "- 대륙에만 있었다는 견해는 [이 글](#w-백제6세기-육24)과 맞지 않는다.")

    def test_topics_have_no_such_sentence(self) -> None:
        self.assertEqual([z for p in sorted(c.TOPICS.glob("*.md")) for z in c.check(p)], [])


if __name__ == "__main__":
    unittest.main()
