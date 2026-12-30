from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import verify_doc  # noqa: E402
from verify_doc import verify  # noqa: E402

NAME = "20240114_표본_abcdefghijk.md"
LINK = "https://db.history.go.kr/ancient/level.do?levelId=sg_001"
CLAIM = f"""### 1. 왕이 나라를 세웠다

- **영상의 주장** : "왕이 나라를 세웠다" [00:00]
- **원문** :

> 王爲始祖…國號高句麗

- **해석** : 왕이 시조가 되었다.
- **출처** : 『삼국사기(三國史記)』 권13 [원문]({LINK})
- **대조 결과** : **원문과 일치** 원문에 같은 내용이 있다.
"""


class VerifyDocTests(unittest.TestCase):
    def run_verify(self, claim=CLAIM, count="1 | 1", status="완료", page="王爲始祖 在位 國號高句麗"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("verified/md", "subtitles/md", "checks", "local_sources/web_pages"):
                (root / folder).mkdir(parents=True)
            doc = root / "verified" / "md" / NAME
            doc.write_text(f"## 검증 요약\n\n| 대조 결과 | 개수 | 해당 주장 |\n|---|---|---|\n"
                           f"| 원문과 일치 | {count} |\n\n## 주장별 검증\n\n{claim}\n## 찾아본 범위\n", encoding="utf-8")
            (root / "subtitles" / "md" / NAME).write_text("**[00:00]** 왕이 나라를 세웠다 하고\n", encoding="utf-8")
            (root / "checks" / "20240114_abcdefghijk.md").write_text(
                f"| V01 | [00:00] | 요지 | 사료 | 주장 1 | {status} | |\n", encoding="utf-8")
            if page is not None:
                (root / "local_sources" / "web_pages" / "sg_001.html").write_text(f"<p>{page}</p>", encoding="utf-8")
            verify_doc.cached_page.cache_clear()
            _, errors, notes = verify(doc, root)
            return " / ".join(w for _, w in errors), " / ".join(w for _, w in notes)

    def test_complete_claim_passes(self):
        self.assertEqual(self.run_verify(), ("", ""))

    def test_missing_quote_translation_and_link(self):
        claim = CLAIM.replace("> 王爲始祖…國號高句麗\n", "").replace(" 왕이 시조가 되었다.", "").replace(f"({LINK})", "")
        errors, _ = self.run_verify(claim)
        for text in ("원문 인용이 없다", "해석이 없다", "원문 링크가 없다"):
            self.assertIn(text, errors)

    def test_character_filled_in_brackets(self):
        # 원문 쪽에 그림으로 든 글자를 대괄호로 채워 적은 인용
        claim = CLAIM.replace("王爲始祖…國號高句麗", "王爲[其]始祖…國號高句麗")
        self.assertEqual(self.run_verify(claim)[0], "")
        # 채운 글자를 빼도 맞지 않으면 그대로 오류다
        self.assertIn("링크한 원문에 없는 인용", self.run_verify(claim, page="다른 글 王在位")[0])

    def test_quote_absent_from_linked_page(self):
        self.assertIn("링크한 원문에 없는 인용", self.run_verify(page="다른 글 王在位")[0])

    def test_small_text_and_popup_notes(self):
        small = '<span style="color: #dd9a4c;"><small>{}</small></span>'
        popup = ('<span class="fc1 popup-type1"><span><sup>註 001</sup></span><div><div>註 001) 王爲</div>'
                 '<div>敎勘</div></div></span>')
        # 작은 글자가 본문이어서 인용에 들어 있는 경우 (신라촌락문서)
        self.assertEqual(self.run_verify(page=f"王爲{popup}{small.format('始祖')} 國號高句麗"), ("", ""))
        # 작은 글자가 주석이어서 인용에서 뺀 경우
        self.assertEqual(self.run_verify(page=f"王爲{popup}{small.format('一作')}始祖 國號高句麗"), ("", ""))
        # 작은 글자를 넣어 읽어도 빼고 읽어도 맞지 않는 인용은 그대로 오류다
        self.assertIn("링크한 원문에 없는 인용",
                      self.run_verify(page=f"王爲{popup}{small.format('始')}國號高句麗")[0])

    def test_variant_glyph_is_a_note(self):
        errors, notes = self.run_verify(CLAIM.replace("王爲", "王為"))
        self.assertEqual(errors, "")
        self.assertIn("글자꼴", notes)

    def test_uncached_page_is_a_note(self):
        errors, notes = self.run_verify(page=None)
        self.assertEqual(errors, "")
        self.assertIn("대조하지 못한 인용", notes)

    def test_timestamp_result_and_summary(self):
        self.assertIn("자막에 없는 시점", self.run_verify(CLAIM.replace("[00:00]", "[09:00]"))[0])
        self.assertIn("여섯 가지가 아니다", self.run_verify(CLAIM.replace("**원문과 일치**", "**맞음**"))[0])
        self.assertIn("요약 표", self.run_verify(count="2 | 1, 2")[0])

    def test_excluded_claim_is_skipped(self):
        claim = CLAIM.replace(f"({LINK})", "")
        self.assertIn("원문 링크가 없다", self.run_verify(claim)[0])
        self.assertEqual(self.run_verify(claim, status="제외")[0], "")

    def test_opinion_claim_needs_no_quote_but_other_checks_stay(self):
        claim = CLAIM.replace(f"({LINK})", "")
        self.assertEqual(self.run_verify(claim, status="의견")[0], "")
        self.assertIn("자막에 없는 시점", self.run_verify(claim.replace("[00:00]", "[09:00]"), status="의견")[0])

    def test_exception_needs_no_translation(self):
        claim = CLAIM.replace("- **해석** : 왕이 시조가 되었다.\n", "").replace(
            "- **대조 결과**", f"- **예외** : {verify_doc.EXCEPTION}\n- **대조 결과**")
        self.assertEqual(self.run_verify(claim)[0], "")



class RepeatedMistakesTest(unittest.TestCase):
    def test_size_needs_time_or_book(self):
        self.assertTrue(verify_doc.repeated_mistakes("신라는 동서 1,000리다. 넓다.", ""))
        self.assertFalse(verify_doc.repeated_mistakes("7세기의 신라는 동서 1,000리다.", ""))

    def test_book_must_be_in_sources(self):
        src = "『구당서(舊唐書)』 권199상"
        self.assertEqual(1, len(verify_doc.repeated_mistakes("『수서』는 다르게 적었다.", src)))
        self.assertFalse(verify_doc.repeated_mistakes("『구당서』는 이렇게 적었다. 『수서』에서는 찾지 못했다.", src))

    def test_pasted_verdict(self):
        long = "같은 글" * 30
        self.assertTrue(verify_doc.pasted([(1, long, "가"), (2, long, "나")]))
        self.assertFalse(verify_doc.pasted([(1, long, "가"), (2, long, "가")]))


if __name__ == "__main__":
    unittest.main()
