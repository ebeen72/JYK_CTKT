"""Unit tests for classifier.py."""

import sys
from pathlib import Path
import unittest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from classifier import classify_video


class TestClassifier(unittest.TestCase):
    def test_pure_ancient_korea_included(self):
        cases = [
            ("_VV0Ba9gwGQ", "중국의 가짜 삼국지 영토, 연개소문이 피터지게 싸운 진짜 요동 -역사프로파일링-"),
            ("SYqCX2nfreY", "신라는 두 개였고 삼국통일은 없었다! 최치원이 비석에 몰래 남긴 4글자"),
            ("duaKWV3F0vI", "대륙 천하를 지배했던 진짜 동이족, 공자가 고조선으로 망명하려 했던 진짜 이유"),
            ("j3a7Lo8M15Y", '"고구려의 전쟁영웅" 바다의 이순신? 평양위치 논쟁 종결!'),
            ("CVDZ53fCatg", "후백제 견훤과 아자개의 정체는 무엇인가"),
            ("oEjVQbNasMo", "미스테리 한국역사! 신라 이사부 장군의 우산국 정벌 이야기"),
        ]
        for vid, title in cases:
            res = classify_video(vid, title)
            self.assertTrue(res.include, f"Expected include for {vid}: {title}")
            self.assertEqual(res.category, "ancient_korea")

    def test_mixed_ancient_and_goryeo_included(self):
        cases = [
            ("-H9TYz-7cMU", "고구려,발해의 요동과 고려 요동! 평양 위치 분석 1시간 몰아보기"),
            ("fGOGCVm0fSM", "조선 = 고려 = 고구려 역추적 영토 변천사, 한방 정리!"),
            ("KE3YqNbjD1w", "황제국 고려의 진짜 영토와 대륙 삼국 역사의 충격 비밀 최초공개!"),
            ("MCi9NlZowTQ", "대륙 고구려, 백제, 신라와 대륙고려 총 정리!!"),
        ]
        for vid, title in cases:
            res = classify_video(vid, title)
            self.assertTrue(res.include, f"Expected include for mixed {vid}")
            self.assertEqual(res.category, "ancient_korea")

    def test_explicit_overrides(self):
        res_inc = classify_video("wFlwP01bTkM", "풀리지 않는 1300년 한국사의 비밀!! 현직 프로파일러가 풀어낸다.")
        self.assertTrue(res_inc.include)
        self.assertEqual(res_inc.category, "ancient_korea")

        # 금나라 2부: 1부(2차 남북국시대)와 한 쌍이라 예외 포함
        res_jin = classify_video("Iw759cmiinM", "대륙의 패권자 금나라!! 한국의 역사인가, 중국의 역사인가 그 정답은?")
        self.assertTrue(res_jin.include)
        self.assertEqual(res_jin.category, "ancient_korea")

        res_method = classify_video("hKm5E36dpAs", '프로파일러의 "역사프로파일링" 식민강단사학자 참교육 영상')
        self.assertTrue(res_method.include)

        res_again = classify_video("FTM9amAuAFQ", 'Again 역사프로파일링! "고구려,백제,신라", "발해, 고려" 대륙삼국사')
        self.assertFalse(res_again.include)

        res_exc = classify_video("vzk2e2wrueQ", '삼국사기에 기록된 "왕건 고려"의 진짜 영토는? -역사 프로파일링-')
        self.assertFalse(res_exc.include)
        self.assertEqual(res_exc.category, "other_history")

    def test_other_history_excluded(self):
        cases = [
            ("5eERhOXQBLc", "고려사, 대륙 고려영토와 한반도 고려영토 프로파일링!! 한시간 몰아보기"),
            ("kVkKNu7YMWo", "무신 최영 장군이 대륙을 정벌한 까닭은?"),
            ("OeXqrT7jVCQ", "빼앗긴 대마도와 독도에 대한 영토분쟁 진실공방!!"),
        ]
        for vid, title in cases:
            res = classify_video(vid, title)
            self.assertFalse(res.include, f"Expected exclude for {vid}: {title}")
            self.assertEqual(res.category, "other_history")

    def test_non_history_excluded(self):
        cases = [
            ("z87hK9Qiknc", "성범죄자 VS 꽃뱀 사기 무고죄 그 결말은?"),
            ("H0sLhnRP9lU", "사이코패스 정유정 토막살인사건! 프로파일러의 사건분석"),
            ("OplFiHXFMzw", "탐정직업 잘못된 상식 완결편."),
            ("YNUwkonIisw", "살인사건과 살인미수~ 사건분석! 프로파일러의 일상 브이로그~! 역사 프로파일링은 언제?"),
        ]
        for vid, title in cases:
            res = classify_video(vid, title)
            self.assertFalse(res.include, f"Expected exclude for {vid}: {title}")
            self.assertEqual(res.category, "non_history")


if __name__ == "__main__":
    unittest.main()
