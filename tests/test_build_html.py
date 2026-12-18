from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from build_html import build, render_page, split_frontmatter  # noqa: E402

SAMPLE = """---
title: "표본 영상 \\"제목\\""
video_id: "abc123"
url: "https://www.youtube.com/watch?v=abc123"
upload_date: "2024-01-14"
verified_date: "2026-12-18"
---

# 표본 영상 "제목"

## 주장별 검증

### 1. 표본 주장

- **영상의 주장** : 표본 주장이다. [01:22]
- **원문** :

> 原文標本

- **출처** : 『표본(標本)』 권1 [원문](https://db.history.go.kr/ancient/level.do?levelId=x_001)
- **대조 결과** : **원문과 다름** 원문에는 다른 내용이 적혀 있다.

| 사료 | 링크 |
|---|---|
| 『표본』 권1 | [원문](https://db.history.go.kr/ancient/level.do?levelId=x_001) |
"""


class SplitFrontmatterTests(unittest.TestCase):
    def test_reads_quoted_values(self) -> None:
        meta, body = split_frontmatter(SAMPLE)
        self.assertEqual(meta["title"], '표본 영상 "제목"')
        self.assertEqual(meta["upload_date"], "2024-01-14")
        self.assertTrue(body.lstrip().startswith("# 표본 영상"))

    def test_without_frontmatter(self) -> None:
        meta, body = split_frontmatter("# 제목\n본문")
        self.assertEqual(meta, {})
        self.assertEqual(body, "# 제목\n본문")

    def test_crlf_input(self) -> None:
        meta, _ = split_frontmatter(SAMPLE.replace("\n", "\r\n"))
        self.assertEqual(meta["video_id"], "abc123")


class RenderPageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.page, self.meta = render_page(SAMPLE, "fallback")

    def test_keeps_source_text_and_links(self) -> None:
        self.assertIn("原文標本", self.page)
        self.assertIn("<blockquote>", self.page)
        self.assertIn('href="https://db.history.go.kr/ancient/level.do?levelId=x_001" target="_blank"', self.page)
        self.assertIn("<table>", self.page)

    def test_marks_result_label(self) -> None:
        self.assertIn('<strong class="result differ">원문과 다름</strong>', self.page)

    def test_title_is_escaped_once(self) -> None:
        self.assertIn("<title>표본 영상 &quot;제목&quot;</title>", self.page)
        self.assertEqual(self.page.count("<h1"), 1)

    def test_meta_line(self) -> None:
        self.assertIn("검증일 2026-12-18", self.page)
        self.assertIn("영상 보기", self.page)


class BuildTests(unittest.TestCase):
    def test_writes_pages_and_index_and_removes_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md_dir = Path(tmp) / "md"
            html_dir = Path(tmp) / "html"
            md_dir.mkdir()
            html_dir.mkdir()
            (md_dir / "20240114_표본_abc123.md").write_text(SAMPLE, encoding="utf-8")
            (html_dir / "지워질_파일.html").write_text("old", encoding="utf-8")

            written = build(md_dir, html_dir)

            names = sorted(path.name for path in html_dir.glob("*.html"))
            self.assertEqual(names, ["20240114_표본_abc123.html", "index.html"])
            self.assertEqual(len(written), 2)
            index = (html_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="20240114_표본_abc123.html"', index)
            self.assertIn("모두 1편", index)


if __name__ == "__main__":
    unittest.main()
