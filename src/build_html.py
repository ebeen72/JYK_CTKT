"""검증 결과 Markdown(verified/md)을 읽기용 HTML(verified/html)로 변환한다.

Markdown이 원본이다. HTML은 이 스크립트로만 만들고 직접 고치지 않는다.

    python src/build_html.py
    python src/build_html.py --md-dir <폴더> --html-dir <폴더>
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import sys

import markdown

ROOT_DIR = Path(__file__).resolve().parent.parent
VERIFIED_MD_DIR = ROOT_DIR / "verified" / "md"
VERIFIED_HTML_DIR = ROOT_DIR / "verified" / "html"
TOPICS_DIR = VERIFIED_MD_DIR.parent.parent / "topics"

# 대조 결과 여섯 가지(AGENTS.md 8절)와 표시용 클래스
RESULT_LABELS = {
    "원문과 일치": "match",
    "일부 일치": "partial",
    "원문과 다름": "differ",
    "확인되지 않음": "notfound",
    "미확정": "open",
    "확인 불가": "unavailable",
}

CSS = """
:root { --fg:#1f2328; --muted:#59636e; --bg:#ffffff; --panel:#f6f8fa; --line:#d1d9e0; --link:#0969da; }
@media (prefers-color-scheme: dark) {
  :root { --fg:#e6edf3; --muted:#9198a1; --bg:#0d1117; --panel:#161b22; --line:#30363d; --link:#4493f8; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
  font-family:"Pretendard","Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",sans-serif;
  font-size:17px; line-height:1.75; }
main { max-width:860px; margin:0 auto; padding:32px 20px 80px; }
h1 { font-size:1.6em; line-height:1.35; margin:0 0 12px; }
h2 { font-size:1.3em; margin:48px 0 12px; padding-bottom:6px; border-bottom:1px solid var(--line); }
h3 { font-size:1.1em; margin:36px 0 8px; }
a { color:var(--link); overflow-wrap:anywhere; }
.meta { color:var(--muted); font-size:0.9em; margin:0 0 24px; padding:0; list-style:none; }
.meta li { display:inline-block; margin-right:16px; }
blockquote { margin:12px 0; padding:10px 16px; background:var(--panel); border-left:4px solid var(--line);
  font-family:"Noto Serif CJK KR","Noto Serif KR","Batang","Source Han Serif K",serif; font-size:1.08em; }
blockquote p { margin:0; }
blockquote p + p { margin-top:10px; padding-top:10px; border-top:1px dashed var(--line); }
table { border-collapse:collapse; width:100%; margin:16px 0; font-size:0.94em; }
th, td { border:1px solid var(--line); padding:6px 10px; text-align:left; vertical-align:top; }
th { background:var(--panel); }
code { background:var(--panel); padding:1px 5px; border-radius:4px; font-size:0.92em; }
.result { display:inline-block; padding:1px 9px; border-radius:11px; border:1px solid var(--line);
  background:var(--panel); font-weight:600; font-size:0.92em; white-space:nowrap; }
.result.match { border-color:#1a7f37; }
.result.partial { border-color:#9a6700; }
.result.differ { border-color:#cf222e; }
.result.notfound, .result.open, .result.unavailable { border-color:var(--muted); }
.status { display:inline-block; padding:0 8px; border-radius:4px; border:1px solid var(--line); background:var(--panel);
  color:var(--fg); font-size:0.88em; font-weight:600; white-space:nowrap; }
.status.partial { border-color:#9a6700; }
.status.done { border-color:#1a7f37; }
h3:target { background:var(--panel); outline:2px solid var(--line); outline-offset:4px; }
nav.top { font-size:0.9em; margin-bottom:20px; }
ul.index { padding-left:20px; }
ul.index li { margin:6px 0; }
ul.index .date { color:var(--muted); font-size:0.9em; margin-right:8px; }
"""

PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """맨 앞의 `---` 머리말을 떼어 (항목, 본문)으로 돌려준다."""
    text = text.replace("\r\n", "\n").lstrip("\ufeff")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end].split("\n"):
        key, sep, value = line.partition(":")
        if not sep or not key.strip():
            continue
        value = value.strip()
        if value.startswith('"') and value.endswith('"') and len(value) >= 2:
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                value = value[1:-1]
        meta[key.strip()] = str(value)
    return meta, text[end + 5:]


def mark_results(body_html: str) -> str:
    """굵게 쓴 대조 결과 표기(`**원문과 다름**`)에 표시용 클래스를 붙인다."""

    def repl(match: re.Match[str]) -> str:
        label = match.group(1)
        return f'<strong class="result {RESULT_LABELS[label]}">{label}</strong>'

    pattern = "|".join(re.escape(label) for label in RESULT_LABELS)
    return re.sub(rf"<strong>({pattern})</strong>", repl, body_html)


def normalize_list_indent(body_md: str) -> str:
    """하위 목록을 두 칸으로 들여 쓴 문서는 네 칸으로 바꾼다(변환기는 네 칸이어야 하위 목록으로 본다)."""
    item = re.compile(r"^( +)(?=(?:[-*+]|\d+\.) )", re.MULTILINE)
    indents = [len(match.group(1)) for match in item.finditer(body_md)]
    if not indents or min(indents) != 2:
        return body_md
    return item.sub(lambda match: match.group(1) * 2, body_md)


def link_claims(body_html: str) -> str:
    """주장 제목에 `claim-번호` 앵커를 달고, 요약 표의 번호와 본문의 "주장 N"을 그 앵커로 잇는다."""
    numbers: set[str] = set()

    def heading(match: re.Match[str]) -> str:
        numbers.add(match.group(1))
        return f'<h3 id="claim-{match.group(1)}">{match.group(1)}. '

    body_html = re.sub(r"<h3>(\d+)\. ", heading, body_html)
    if not numbers:
        return body_html

    def link(number: str) -> str:
        return f'<a href="#claim-{number}">{number}</a>' if number in numbers else number

    # 본문의 "주장 12" (태그 안과 "주장 35개" 같은 개수 표현은 건드리지 않는다)
    body_html = re.sub(
        r"주장 (\d+)(?!\d|개|가지)(?![^<]*>)",
        lambda m: f'<a href="#claim-{m.group(1)}">주장 {m.group(1)}</a>' if m.group(1) in numbers else m.group(0),
        body_html,
    )
    # 검증 요약 표: 대조 결과 | 개수 | 해당 주장 번호들
    labels = "|".join(re.escape(label) for label in RESULT_LABELS)
    return re.sub(
        rf"(<td>(?:{labels})</td>\s*<td>\d+</td>\s*<td>)([\d, ]+)(</td>)",
        lambda m: m.group(1) + re.sub(r"\d+", lambda n: link(n.group(0)), m.group(2)) + m.group(3),
        body_html,
    )


def status_badge(meta: dict[str, str]) -> str:
    """머리말의 status(검증 완료/부분 검증)를 화면 표시용으로 만든다. 없으면 빈 문자열."""
    status = meta.get("status", "").strip()
    if not status:
        return ""
    kind = "partial" if "부분" in status else "done" if "완료" in status else "other"
    return f'<span class="status {kind}">{html.escape(status)}</span>'


def render_page(md_text: str, fallback_title: str) -> tuple[str, dict[str, str]]:
    meta, body_md = split_frontmatter(md_text)
    body_md = normalize_list_indent(body_md)
    body = markdown.markdown(body_md, extensions=["tables", "sane_lists"], output_format="html")
    body = mark_results(body)
    body = link_claims(body)
    # 쟁점 문서(topics)로 가는 링크는 Markdown이 아니라 만들어 둔 HTML로 잇는다.
    body = re.sub(r'<a href="(\.\./\.\./topics/[^"#]+)\.md((?:#[^"]*)?)"', r'<a href="\1.html\2" target="_blank" rel="noopener"', body)
    # 원문 링크는 새 탭에서 열리게 한다.
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)

    title = meta.get("title") or fallback_title
    items = []
    if status_badge(meta):
        items.append(status_badge(meta))
    if meta.get("upload_date"):
        items.append(f"영상 게시일 {html.escape(meta['upload_date'])}")
    if meta.get("verified_date"):
        items.append(f"검증일 {html.escape(meta['verified_date'])}")
    if meta.get("url"):
        url = html.escape(meta["url"], quote=True)
        items.append(f'<a href="{url}" target="_blank" rel="noopener">영상 보기</a>')
    meta_html = "<ul class=\"meta\">" + "".join(f"<li>{item}</li>" for item in items) + "</ul>" if items else ""
    nav = '<nav class="top"><a href="index.html">← 목록</a></nav>'
    if not re.search(r"<h1[ >]", body):
        body = f"<h1>{html.escape(title)}</h1>\n" + body
    body = re.sub(r"(</h1>)", r"\1\n" + meta_html.replace("\\", "\\\\"), body, count=1)
    page = PAGE.format(title=html.escape(title), css=CSS, body=nav + "\n" + body)
    return page, meta


def render_index(entries: list[tuple[str, dict[str, str]]], topics: list[tuple[str, str]] = ()) -> str:
    rows = []
    for filename, meta in sorted(entries, key=lambda e: (e[1].get("upload_date", ""), e[0])):
        title = html.escape(meta.get("title") or Path(filename).stem)
        date = html.escape(meta.get("upload_date", ""))
        href = html.escape(filename, quote=True)
        badge = status_badge(meta)
        rows.append(f'<li><span class="date">{date}</span><a href="{href}">{title}</a>{" " + badge if badge else ""}</li>')
    body = "<h1>검증 결과 목록</h1>\n" + topic_links(list(topics))
    body += "<h2>영상별 검증 결과</h2>\n<p>영상 게시일 순이다. 모두 " + str(len(rows)) + "편.</p>\n"
    body += '<ul class="index">\n' + "\n".join(rows) + "\n</ul>"
    return PAGE.format(title="검증 결과 목록", css=CSS, body=body)


def build_topics(topics_dir: Path) -> list[tuple[str, str]]:
    """쟁점 문서(topics/*.md)를 같은 폴더의 HTML로 만들고 (파일 이름, 제목)을 돌려준다."""
    made = []
    for md_path in sorted(topics_dir.glob("*.md")):
        page, meta = render_page(md_path.read_text(encoding="utf-8"), md_path.stem)
        page = page.replace('<nav class="top"><a href="index.html">← 목록</a></nav>',
                            '<nav class="top"><a href="../verified/html/index.html">← 목록</a></nav>')
        page = re.sub(r'(href="[^":/#]+)\.md((?:#[^"]*)?)"', r'\1.html\2"', page)
        page = page.replace("<img ", '<img style="max-width:100%;height:auto;border-radius:8px" ')
        md_path.with_suffix(".html").write_text(page, encoding="utf-8", newline="\n")
        made.append((md_path.with_suffix(".html").name, meta.get("title") or md_path.stem))
    return made


def topic_links(topics: list[tuple[str, str]]) -> str:
    if not topics:
        return ""
    first = "통설을_원문에_대어_보면.html"
    rows = "\n".join(f'<li><a href="../../topics/{html.escape(n, quote=True)}">{html.escape(t)}</a></li>'
                     for n, t in sorted(topics, key=lambda x: (x[0] != first, x[0])))
    return ('<h2>쟁점 문서</h2>\n<p>여러 영상에 걸친 쟁점을 원문으로 견준 문서다. 처음 읽는다면 맨 위의 것부터 본다.</p>\n'
            f'<ul class="index">\n{rows}\n</ul>\n')


def build(md_dir: Path, html_dir: Path, topics: list[tuple[str, str]] = ()) -> list[Path]:
    html_dir.mkdir(parents=True, exist_ok=True)
    entries: list[tuple[str, dict[str, str]]] = []
    written: list[Path] = []
    sources = sorted(md_dir.glob("*.md"))
    for md_path in sources:
        page, meta = render_page(md_path.read_text(encoding="utf-8"), md_path.stem)
        out_path = html_dir / (md_path.stem + ".html")
        out_path.write_text(page, encoding="utf-8", newline="\n")
        entries.append((out_path.name, meta))
        written.append(out_path)
    # Markdown이 없어진 HTML은 지운다(목록 페이지 제외).
    keep = {path.name for path in written} | {"index.html"}
    for stale in html_dir.glob("*.html"):
        if stale.name not in keep:
            stale.unlink()
    index_path = html_dir / "index.html"
    index_path.write_text(render_index(entries, topics), encoding="utf-8", newline="\n")
    written.append(index_path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="검증 결과 Markdown을 HTML로 변환한다.")
    parser.add_argument("--md-dir", type=Path, default=VERIFIED_MD_DIR)
    parser.add_argument("--html-dir", type=Path, default=VERIFIED_HTML_DIR)
    args = parser.parse_args(argv)
    if not args.md_dir.is_dir():
        print(f"Markdown 폴더가 없습니다: {args.md_dir}", file=sys.stderr)
        return 1
    topics = build_topics(TOPICS_DIR) if args.md_dir == VERIFIED_MD_DIR and TOPICS_DIR.is_dir() else []
    written = build(args.md_dir, args.html_dir, topics)
    if topics:
        print(f"쟁점 문서 HTML {len(topics)}편을 만들었습니다: {TOPICS_DIR}")
    print(f"HTML {len(written) - 1}편과 목록 페이지를 만들었습니다: {args.html_dir}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
