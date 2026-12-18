"""Unit tests for transcript_parser.py."""

import json
from pathlib import Path
import sys
import unittest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from transcript_parser import format_srt_time, parse_json3, render_markdown, render_srt


class TestTranscriptParser(unittest.TestCase):
    def test_parse_json3_dedup_and_clamp(self):
        sample = {
            "events": [
                {"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": "안녕하세요 "}, {"utf8": "고구려입니다."}]},
                {"tStartMs": 1500, "dDurationMs": 1000, "segs": [{"utf8": "안녕하세요 고구려입니다."}]},
                {"tStartMs": 3000, "dDurationMs": 500, "segs": [{"utf8": "\n"}]},
                {"tStartMs": 62000, "dDurationMs": 3000, "segs": [{"utf8": "백제와 신라 이야기"}]},
            ]
        }
        cues = parse_json3(json.dumps(sample, ensure_ascii=False))
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].text, "안녕하세요 고구려입니다.")
        self.assertEqual(cues[0].start_ms, 0)
        self.assertEqual(cues[0].end_ms, 2500)
        self.assertEqual(cues[1].text, "백제와 신라 이야기")
        self.assertEqual(cues[1].start_ms, 62000)

    def test_render_srt(self):
        sample = {
            "events": [
                {"tStartMs": 120, "dDurationMs": 1500, "segs": [{"utf8": "첫 번째 자막"}]},
                {"tStartMs": 2000, "dDurationMs": 1800, "segs": [{"utf8": "두 번째 자막"}]},
            ]
        }
        cues = parse_json3(json.dumps(sample, ensure_ascii=False))
        srt = render_srt(cues)
        self.assertIn("1\n00:00:00,120 --> 00:00:01,620\n첫 번째 자막", srt)
        self.assertIn("2\n00:00:02,000 --> 00:00:03,800\n두 번째 자막", srt)

    def test_render_markdown(self):
        sample = {
            "events": [
                {"tStartMs": 5000, "dDurationMs": 1500, "segs": [{"utf8": "고구려 요동 분석"}]},
                {"tStartMs": 65000, "dDurationMs": 1500, "segs": [{"utf8": "안시성 전투 위치"}]},
            ]
        }
        cues = parse_json3(json.dumps(sample, ensure_ascii=False))
        md = render_markdown(
            cues,
            {
                "title": "테스트 영상",
                "video_id": "abc123",
                "upload_date": "20261217",
                "duration": 125,
                "subtitle_source": "automatic",
                "subtitle_lang": "ko-orig",
                "classification_reason": "ancient_kw: 고구려",
            },
        )
        self.assertIn('title: "테스트 영상"', md)
        self.assertIn('upload_date: "2026-12-17"', md)
        self.assertIn("**[00:05]** 고구려 요동 분석", md)
        self.assertIn("**[01:05]** 안시성 전투 위치", md)

    def test_format_srt_time(self):
        self.assertEqual(format_srt_time(3661005), "01:01:01,005")


if __name__ == "__main__":
    unittest.main()
