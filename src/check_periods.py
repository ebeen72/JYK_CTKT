"""판정의 때와, 그 판정을 받치는 원문의 때가 겹치는지 본다.

고대 나라의 영역은 자주 바뀌었다. 다른 때의 기록으로 어떤 때의 영역을 맞다거나 맞지 않다고 하면 안 된다.
쟁점 문서(topics/*.md)에서 "때" 칸이 있는 표의 줄과 "**5세기**"처럼 때를 적은 묶음의 줄을 읽고,
그 줄이 단 원문(#w5-3 등)의 "- **때** :" 와 겹치지 않으면 알린다.

사용: python src/check_periods.py [파일 ...]
일부러 다른 때의 기록을 댄 줄에는 "뒤의 책", "앞선 때", "다른 때", "때가 다르다" 가운데 하나를 적는다. 그런 줄은 견주지 않는다.
원문 번호(#w)를 달지 않은 줄은 볼 수 없으므로, 통과했다고 해서 문서 전체가 맞다는 뜻은 아니다.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

TOPICS = Path(__file__).resolve().parent.parent / "topics"
MARK = re.compile(r"뒤의 책|돌아본|앞선 때|다른 때|때가 다르|때가 다른")


def years(text: str) -> tuple[int, int] | None:
    """글에 적힌 해와 세기를 (처음, 끝)으로. 기원전은 음수. 없으면 None."""
    text = re.sub(r"\([^)]*(?:책|펴낸|엮은)[^)]*\)|\d+세기의 책|책은 [^.,)]*", " ", text)
    found: list[int] = []
    for bc, a, b in re.findall(r"(기원전 )?(\d{1,4})(?:년)?\s*~\s*(\d{1,4})년", text):
        s = -1 if bc else 1
        found += [s * int(a), s * int(b)]
    for bc, a in re.findall(r"(기원전 )?(\d{1,4})년(?!째| 동안| 넘| 뒤| 앞|대)", text):
        found.append((-1 if bc else 1) * int(a))
    for bc, a, b in re.findall(r"(기원전 )?(\d{1,2})(?:\s*~\s*(\d{1,2}))?세기", text):
        for c in (int(a), int(b or a)):
            found += [-(c * 100), -((c - 1) * 100 + 1)] if bc else [(c - 1) * 100 + 1, c * 100]
    return (min(found), max(found)) if found else None


def sources(text: str) -> dict[str, str]:
    """원문 번호 → "때" 줄의 글."""
    out = {}
    for m in re.finditer(r'<a id="(w[\w-]+)"></a>(.*?)(?=<a id="w|\Z)', text, re.S):
        t = re.search(r"^- \*\*때\*\* ?: ?(.+)$", m[2], re.M)
        if t:
            out[m[1]] = t[1]
    return out


def judged_lines(text: str):
    """(줄 번호, 때의 글, 줄 전체)를 낸다. 원문 부분은 보지 않는다."""
    head, group, column = None, None, None
    for no, line in enumerate(text.splitlines(), 1):
        if re.match(r"## .*원문", line) and "맞는" not in line and "기록" not in line:
            return
        if line.startswith("#"):
            group = None
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if head is None:
                head = cells
                column = next((i for i, c in enumerate(cells) if c in ("때", "언제")), None)
            elif column is not None and column < len(cells) and not set(line) <= set("|-: "):
                yield no, cells[column], line
            continue
        head = None
        m = re.match(r"(?:### |\*\*)([^*\n]+?)(?:\*\*)?(?: *\([^)]*\))?$", line.strip())
        if m and not line.startswith("- "):
            group = m[1] if years(m[1]) else None      # 때가 없는 소제목이 나오면 앞의 때를 잇지 않는다
        elif line.startswith("- ") and group:
            yield no, group, line


def check(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    when, found = sources(text), []
    for no, period, line in judged_lines(text):
        want = years(period)
        if not want or MARK.search(line):
            continue
        for ref in dict.fromkeys(re.findall(r"\(#(w[\w-]+)\)", line)):
            got = years(when.get(ref, ""))
            if got and (got[1] < want[0] - 5 or got[0] > want[1] + 5):   # 몇 해 차이는 같은 때로 본다
                found.append(f"{path.name}:{no} 판정의 때 '{period}' ↔ {ref}의 때 '{when[ref][:50]}'")
    return found


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or sorted(TOPICS.glob("*.md"))
    found = [x for p in paths for x in check(p)]
    seen = skipped = unread = 0
    for path in paths:
        for _, period, line in judged_lines(path.read_text(encoding="utf-8")):
            if "(#w" not in line:
                continue
            if not years(period):
                unread += 1
            elif MARK.search(line):
                skipped += 1
            else:
                seen += 1
    print("\n".join(found) if found else "견준 줄에서는 다른 때의 기록을 댄 판정이 없습니다.")
    print(f"견준 줄 {seen}, 다른 때라고 밝혀 견주지 않은 줄 {skipped}, 때를 읽지 못한 줄 {unread}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
