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


CLAIMS = """---
title: "표본"
upload_date: "2024-01-14"
status: "부분 검증"
---

# 표본

## 검증 요약

주장 2개를 원문과 대조했다.

| 대조 결과 | 개수 | 해당 주장 |
|---|---|---|
| 원문과 일치 | 1 | 1 |
| 미확정 | 1 | 2 |

## 주장별 검증

### 1. 첫째 주장

- **대조 결과** : **원문과 일치** 원문에 있다.

### 2. 둘째 주장

- **대조 결과** : **미확정** 주장 1의 원문과 같다. 주장 9는 없다.

## 찾아본 범위

- 한국사데이터베이스
  - 『표본』 조목 1개
"""


class ClaimPageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.page, _ = render_page(CLAIMS, "fallback")

    def test_status_is_shown(self) -> None:
        self.assertIn('<span class="status partial">부분 검증</span>', self.page)

    def test_claim_headings_get_anchors(self) -> None:
        self.assertIn('<h3 id="claim-1">1. 첫째 주장</h3>', self.page)
        self.assertIn('<h3 id="claim-2">2. 둘째 주장</h3>', self.page)

    def test_cross_references_link_to_existing_claims_only(self) -> None:
        self.assertIn('<a href="#claim-1">주장 1</a>의 원문과 같다', self.page)
        self.assertIn("주장 9는 없다", self.page)
        self.assertIn("주장 2개를 원문과 대조했다", self.page)

    def test_summary_table_numbers_link_to_claims(self) -> None:
        self.assertIn('<td>1</td>\n<td><a href="#claim-1">1</a></td>', self.page)
        self.assertIn('<td><a href="#claim-2">2</a></td>', self.page)

    def test_topic_links_point_to_html(self) -> None:
        page, _ = render_page("# 표본\n\n[발해](../../topics/발해는_어디.md#가-1)와 [원문](https://example.org/a.md)", "표본")
        self.assertIn('href="../../topics/발해는_어디.html#가-1"', page)
        self.assertIn('href="https://example.org/a.md"', page)

    def test_two_space_sublist_is_nested(self) -> None:
        self.assertRegex(self.page, r"<li>한국사데이터베이스\s*<ul>\s*<li>『표본』 조목 1개</li>")

    def test_index_shows_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md_dir = Path(tmp) / "md"
            md_dir.mkdir()
            (md_dir / "20240114_표본_abc123.md").write_text(CLAIMS, encoding="utf-8")
            build(md_dir, Path(tmp) / "html")
            index = (Path(tmp) / "html" / "index.html").read_text(encoding="utf-8")
            self.assertIn('<span class="status partial">부분 검증</span>', index)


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
