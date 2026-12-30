"""완성된 검증 문서(verified/md)를 점검 세션에 맡기기 전에 기계적으로 검사한다.

    python src/verify_doc.py <영상 ID> [<영상 ID> ...]
    python src/verify_doc.py --all --summary

파일을 고치지 않고 인터넷에 접속하지 않는다. 오류가 하나라도 있으면 종료 코드 1로 끝난다.

- 오류 : 완료 조건(WORKFLOW.md 3절)을 채우지 못한 것이 분명하다. 고쳐야 한다.
- 주의 : 스크립트로는 확정할 수 없다. 직접 확인한다.

인용한 원문이 주장이 말하는 내용을 다루는지, 해석과 판정이 맞는지는 검사하지 못한다.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import html
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ("원문과 일치", "일부 일치", "원문과 다름", "확인되지 않음", "미확정", "확인 불가")
NEEDS_QUOTE = {"원문과 일치", "일부 일치", "원문과 다름", "미확정"}
EXCEPTION = "현대의 주장이어서 역사서 원전이 아닌 공공기관 자료로 확인함"
WIKI = re.compile(r"(^|\.)(namu\.wiki|wikipedia\.org|wikisource\.org|wikimedia\.org)$")
FIELD = re.compile(r"^- \*\*(.+?)\*\* :[ \t]*(.*?)(?=^- \*\*|\Z)", re.S | re.M)
FILLER = re.compile(r"(?<=\s)(?:어|아|음)[,.]?(?=\s)")
LINK = re.compile(r"\]\(<?(https?://[^\s)>]+)")
TIME = re.compile(r"\[((?:\d+:)?\d{1,2}:\d{2})\]")
POPUP = re.compile(r'<span class="fc1 popup-type1".*?</div></div></span>', re.S)
# 작은 글자는 주석일 때도 있고 본문일 때도 있다(신라촌락문서의 "以奴一" 등).
SMALL = re.compile(r'<span style="color: #dd9a4c;"><small>.*?</small></span>', re.S)


# 글자꼴만 다른 한자(앞 글자를 뒤 글자로 맞춘다). 뜻이 갈리는 쌍(淥/綠 등)은 넣지 않는다.
VARIANTS = str.maketrans(dict(
    "為爲 青靑 眾衆 鎮鎭 尚尙 併倂 偽僞 教敎 顏顔 廼迺 衞衛 吞呑 真眞 即卽 强強 晚晩 术朮 并幷 絕絶 慎愼 "
    "湼涅 况況 髙高 說説 內内 録錄 戶戸 巻卷 奪𡙸 鄉鄕 清淸".split()))


def compact(text: str) -> str:
    """띄어쓰기와 문장부호를 뺀 글자만 남긴다."""
    return re.sub(r"[\W_]", "", text)


def han(text: str) -> str:
    return re.sub(r"[^\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]", "", text)


def pieces(quote: str) -> list[str]:
    """줄임표로 끊은 인용을 조각으로 나눈다."""
    return [p for p in re.split(r"…+|\.{3,}|⋯+", quote) if p.strip()]


def page_id(url: str) -> str:
    m = re.search(r"(?:levelId=|dataId=|/id/)([A-Za-z0-9_]+)", url)
    return m.group(1) if m else ""


@lru_cache(maxsize=None)
def cached_page(root: Path, pid: str) -> str | None:
    """받아 둔 원문 페이지의 한자.

    페이지 전체, 팝업 주석을 뺀 본문, 작은 글자까지 뺀 본문을 "|"로 이어 돌려준다.
    인용은 이 가운데 하나에 그대로 있으면 된다.
    """
    path = root / "local_sources" / "web_pages" / f"{pid}.html"
    if not pid or not path.exists():
        return None
    raw = path.read_text(encoding="utf-8", errors="replace")
    body = POPUP.sub("", raw)
    plain = [han(html.unescape(re.sub(r"<[^>]+>", "", t))) for t in (raw, body, SMALL.sub("", body))]
    return "|".join(plain).replace("校勘註", "")


def claims(doc: str) -> list[tuple[int, str, str]]:
    m = re.search(r"^## 주장별 검증\s*$(.*?)(?=^## |\Z)", doc, re.S | re.M)
    body = m.group(1) if m else ""
    return [(int(a), b.strip(), c) for a, b, c in
            re.findall(r"^### (\d+)\. (.*?)$(.*?)(?=^### |\Z)", body, re.S | re.M)]


def check_items(text: str) -> list[list[str]]:
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in text.splitlines() if re.match(r"\|\s*V\d+\s*\|", line)]
    return [r for r in rows if len(r) >= 6]


def check_claim(root: Path, body: str, transcript: str, times: set[str]):
    """주장 하나를 검사해 (오류, 주의, 대조 결과)를 돌려준다."""
    errors: list[str] = []
    notes: list[str] = []
    fields = {k: v.strip() for k, v in FIELD.findall(body)}
    exception = "예외" in fields

    for link in re.findall(r"\]\((https?://[^)\n]*[ (가-힣][^)\n]*)", body):
        if re.search(r"\s|저장본", link):
            errors.append(f"주소 안에 다른 말이 있다 '{link[:50]}'")
    said = fields.get("영상의 주장", "")
    if not said:
        errors.append("'영상의 주장' 칸이 없다")
    stamps = TIME.findall(said)
    if said and not stamps:
        errors.append("시점이 없다")
    for stamp in stamps:
        if times and stamp not in times:
            errors.append(f"자막에 없는 시점 [{stamp}]")
    for quote in re.findall(r'"([^"]+)"', said):
        # 인용 안의 괄호는 자막의 말을 바로잡아 적은 것이므로 빼고 견준다: 사만(삼한)
        # 말을 고르는 소리(어, 아, 음)를 옮기지 않은 것은 다른 말로 보지 않는다
        if transcript and any(compact(FILLER.sub(" ", f" {p} ")) not in transcript
                              for p in pieces(re.sub(r"\([^)]*\)", "", quote))):
            notes.append(f"자막과 다른 인용 \"{quote[:30]}\"")

    m = re.match(r"\*\*(.+?)\*\*\s*(.*)", fields.get("대조 결과", ""), re.S)
    result = m.group(1).strip() if m else ""
    if result not in RESULTS:
        errors.append(f"대조 결과가 여섯 가지가 아니다: {result or '없음'}")
    elif not m.group(2).strip():
        errors.append("대조 결과의 설명이 없다")

    quotes = [q.strip() for q in re.findall(r"^> ?(.*)$", fields.get("원문", ""), re.M) if q.strip()]
    source = fields.get("출처", "")
    links = LINK.findall(source)
    if result in NEEDS_QUOTE:
        if not quotes:
            errors.append("원문 인용이 없다")
        if not fields.get("해석") and not exception:
            errors.append("해석이 없다")
        if not links:
            errors.append("출처에 원문 링크가 없다")
    elif result and not source and not links:
        notes.append("출처 칸이 비어 있다")
    if exception and EXCEPTION not in fields["예외"]:
        errors.append("예외 표시 문장이 AGENTS.md 8절과 다르다")

    for link in dict.fromkeys(links):
        url = urlparse(link)
        if WIKI.search(url.netloc.lower()):
            errors.append(f"위키류 링크 {url.netloc}")
        elif not url.query and (url.path in ("", "/") or url.path.endswith("/hanji.htm")):
            notes.append(f"링크가 DB 첫 화면이다 {url.netloc}")

    pages = [cached_page(root, page_id(link)) for link in links]
    have = [p for p in pages if p]
    for quote in quotes:
        parts = [han(p) for p in pieces(quote) if han(p)]
        # 원문 쪽에 그림으로 든 글자는 [離]처럼 채워 적으므로, 그대로 맞지 않으면 빼고 맞춘다
        plain = [han(p) for p in pieces(re.sub(r"\[[\u3400-\u9fff]\]", "", quote)) if han(p)]
        if plain != parts and any(all(p in page for p in plain) for page in have):
            continue
        if not parts or any(all(p in page for p in parts) for page in have):
            continue
        folded = [p.translate(VARIANTS) for p in parts]
        if any(all(p in page.translate(VARIANTS) for p in folded) for page in have):
            notes.append(f"글자꼴이 원문과 다른 인용 '{quote[:24]}'")
            continue
        if have and len(have) == len(pages):
            errors.append(f"링크한 원문에 없는 인용 '{quote[:24]}'")
        elif links:
            notes.append(f"받아 둔 페이지가 없어 대조하지 못한 인용 '{quote[:24]}'")
    return errors, notes, result


def check_summary(doc: str, results: dict[int, str]) -> list[str]:
    """검증 요약 표의 개수와 번호를 실제 판정과 대조한다."""
    m = re.search(r"^## 검증 요약\s*$(.*?)(?=^## )", doc, re.S | re.M)
    if not m:
        return ["'검증 요약' 절이 없다"]
    errors = []
    actual = Counter(results.values())
    for name in RESULTS:
        row = re.search(rf"^\|\s*{name}\s*\|\s*(\d+)\s*\|([^|\n]*)", m.group(1), re.M)
        if not row:
            if actual[name]:
                errors.append(f"요약 표에 '{name}' 줄이 없다(실제 {actual[name]}개)")
            continue
        if int(row.group(1)) != actual[name]:
            errors.append(f"요약 표의 '{name}' {row.group(1)}개, 실제 {actual[name]}개")
        listed = {int(n) for n in re.findall(r"\d+", row.group(2))}
        if listed and "~" not in row.group(2):
            wrong = listed ^ {n for n, r in results.items() if r == name}
            if wrong:
                errors.append(f"요약 표의 '{name}' 번호가 실제와 다르다: {sorted(wrong)[:10]}")
    return errors


NEEDS_FOR_DONE = ("원문 인용이 없다", "해석이 없다", "출처에 원문 링크가 없다")


def verify(path: Path, root: Path = ROOT):
    """문서 하나를 검사해 (주장 수, 오류 목록, 주의 목록)을 돌려준다. 목록의 원소는 (위치, 내용)이다."""
    doc = path.read_text(encoding="utf-8")
    errors: list[tuple[str, str]] = []
    notes: list[tuple[str, str]] = []
    sub = root / "subtitles" / "md" / path.name
    raw = sub.read_text(encoding="utf-8") if sub.exists() else ""
    if not raw:
        errors.append(("문서", "같은 이름의 자막 파일이 없다"))
    times = set(re.findall(r"^\*\*\[([\d:]+)\]\*\*", raw, re.M))
    transcript = compact(FILLER.sub(" ", re.sub(r"^\*\*\[[\d:]+\]\*\*", " ", raw, flags=re.M)))

    vid = path.stem[-11:]
    check = root / "checks" / f"{path.name[:8]}_{vid}.md"
    items = check_items(check.read_text(encoding="utf-8")) if check.exists() else []
    if not check.exists():
        errors.append(("점검 파일", f"{check.name}이 없다"))
    active = {int(n) for r in items if r[5] != "제외" for n in re.findall(r"\d+", r[4])}
    excluded = {int(n) for r in items if r[5] == "제외" for n in re.findall(r"\d+", r[4])} - active
    judged = {int(n) for r in items if r[5] not in ("제외", "의견") for n in re.findall(r"\d+", r[4])}
    opinion = {int(n) for r in items if r[5] == "의견" for n in re.findall(r"\d+", r[4])} - judged

    results: dict[int, str] = {}
    texts: list[tuple[int, str, str]] = []
    found = claims(doc)
    if not found:
        errors.append(("문서", "'주장별 검증'에 주장이 없다"))
    for number, _, body in found:
        if number in results:
            errors.append((f"주장 {number}", "번호가 겹친다"))
        errs, warns, results[number] = check_claim(root, body, transcript, times)
        if number in excluded:  # 사용자가 범위에서 뺀 주장은 완료 조건을 따지지 않는다
            continue
        if number in opinion:  # 의견은 문서에 남기되 완료 조건(원문 인용, 링크)을 따지지 않는다(WORKFLOW.md 3절)
            errs = [e for e in errs if e not in NEEDS_FOR_DONE]
        errors += [(f"주장 {number}", e) for e in errs]
        notes += [(f"주장 {number}", w) for w in warns]
        fields = {k: v.strip() for k, v in FIELD.findall(body)}
        verdict = re.sub(r"^\*\*[^*]+\*\*\s*", "", fields.get("대조 결과", ""))
        notes += [(f"주장 {number}", w) for w in repeated_mistakes(verdict, fields.get("출처", ""))]
        texts.append((number, verdict, "\n".join(re.findall(r"^> (.+)$", body, re.M))))
    errors += [("검증 요약", e) for e in check_summary(doc, results)]
    notes += pasted(texts)

    for row in items:
        if row[5] == "제외":
            continue
        linked = [int(n) for n in re.findall(r"\d+", row[4])]
        if not linked:
            errors.append((f"항목 {row[0]}", "검증 문서에 판정이 없다"))
        elif missing := [n for n in linked if n not in results]:
            errors.append((f"항목 {row[0]}", f"검증 문서에 없는 주장 번호 {missing}"))
    return len(found), errors, notes


SIZE = re.compile(r"(?:동서|남북|사방|가로|세로)[^.]{0,14}\d[\d,]*여? ?리")
WHEN = re.compile(r"\d{2,4}년|세기|때|무렵|이전|당시|『")


def repeated_mistakes(verdict: str, source: str) -> list[str]:
    """되풀이된 잘못의 꼴. 확정할 수 없으므로 주의로만 알린다."""
    found = []
    for line in re.split(r"(?<=다)\. ", verdict):
        if SIZE.search(line) and not WHEN.search(line):
            found.append(f"크기를 말하면서 때나 책이 없다 '{SIZE.search(line)[0]}'")
    named = {re.sub(r"\(.*", "", b) for b in re.findall(r"『([^』]+)』", source)}
    for line in re.split(r"(?<=다)\. ", verdict):
        if re.search(r"찾지 못|찾아본|찾아보았|없다|topics/", line):  # 없다는 말과 쟁점 문서를 가리키는 말은 뺀다
            continue
        for book in dict.fromkeys(re.sub(r"\(.*", "", b) for b in re.findall(r"『([^』]+)』", line)):
            if named and book not in named:
                found.append(f"판정 글의 『{book}』이 출처 칸에 없다")
    return list(dict.fromkeys(found))


def pasted(rows: list[tuple[int, str, str]]) -> list[tuple[str, str]]:
    """원문이 서로 다른데 판정 글이 똑같은 주장. rows는 (번호, 판정 글, 원문)."""
    groups: dict[str, list[tuple[int, str]]] = {}
    for number, verdict, quote in rows:
        if len(verdict) > 60:
            groups.setdefault(verdict, []).append((number, quote))
    return [("문서", f"원문이 다른데 판정 글이 같다: 주장 {', '.join(str(n) for n, _ in g)}")
            for g in groups.values() if len({q for _, q in g}) > 1]


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    options = {a for a in argv if a in ("--all", "--summary")}
    ids = [a for a in argv if a not in options]  # 영상 ID는 '-'로 시작할 수 있다
    files = sorted((ROOT / "verified" / "md").glob("*.md"))
    if "--all" not in options:
        if not ids:
            print(__doc__)
            return 2
        chosen = []
        for vid in ids:
            hit = [f for f in files if f.stem.endswith("_" + vid)]
            if len(hit) != 1:
                print(f"{vid}: 검증 문서가 {len(hit)}개다")
                return 2
            chosen += hit
        files = chosen
    total_errors = total_notes = passed = 0
    if len(files) > 1:
        with ProcessPoolExecutor(max_workers=min(4, len(files))) as pool:
            reports = list(pool.map(verify, files))
    else:
        reports = [verify(path) for path in files]
    for path, (count, errors, notes) in zip(files, reports):
        total_errors += len(errors)
        total_notes += len(notes)
        passed += not errors
        if "--summary" not in options:
            for label, rows in (("오류", errors), ("주의", notes)):
                for where, what in rows:
                    print(f"{label} | {where} | {what}")
        print(f"{'통과' if not errors else '미통과'} {path.name[:8]}_{path.stem[-11:]} : "
              f"주장 {count}, 오류 {len(errors)}, 주의 {len(notes)}")
    print(f"합계 : 문서 {len(files)}, 통과 {passed}, 오류 {total_errors}, 주의 {total_notes}")
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
