"""땅을 다루는 쟁점 문서에 때마다의 지도가 있는지 본다.

제목에 땅, 영역, 경계, 자리, 어디, 도읍, 크기 같은 말이 있으면 땅을 다루는 문서다. 다음을 떨어뜨린다.
  - "한눈에 보기"에 지도가 없는 것. "한눈에 보기"가 없는 문서는 지도가 하나도 없는 것
  - 때로 시작하는 제목(예: "### 49년: …", "## 385~435년: …", "### 2세기: …") 아래에 지도가 없는 것
    그릴 수 없으면 그 자리에 "지도 없음: 까닭"을 적는다. 까닭은 열 글자가 넘어야 한다
  - 그 지도의 때(SVG의 data-years)가 제목의 때와 하나도 겹치지 않는 것
  - 그림 파일이 없는 것
땅을 다루지 않는 문서는 EXEMPT에 까닭과 함께 적는다. 이 검사를 만들기 전부터 지도가 없던 문서는 BACKLOG에 적는다.
BACKLOG의 문서는 떨어뜨리지 않고 따로 센다. 지도를 갖추면 목록에서 빼라고 알린다. 새 문서를 여기에 더하지 않는다.
지도가 맞게 그려졌는지는 보지 않는다. 그것은 src/check_maps.py가 본다.

사용: python src/check_doc_maps.py [문서 ...]   파일을 주지 않으면 쟁점 문서를 모두 본다.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
LAND = re.compile(r"땅|영역|경계|자리|어디|도읍|크기|맞닿|북쪽 끝|평양|패수|함께 놓으면|동쪽인가|비교표")
EXEMPT = {
    "나라와_때로_찾는_원문": "원문 목록이다",
    "삼국의_일식은_어디에서_보았나": "일식을 본 자리를 다루고 나라의 땅을 다루지 않는다",
    "통설을_원문에_대어_보면": "통설 문서들의 차례다",
}
BACKLOG: frozenset[str] = frozenset({
    "660년의_백제와_신라_비교표",
    "고구려_평양은_어디에_있었나",
    "고려의_경계는_어디였나",
    "낙랑과_고조선은_어디에_있었나",
    "발해는_어디에_있었나",
    "백제까지_6200리는_어디인가",
    "백제는_어디에_있었나",
    "산동_하북_양자강은_언제부터_당나라_땅이었나",
    "신라는_어디에_있었나",
    "요동은_어디에_있었나",
    "조선의_경계는_어디였나",
    "통설_03_백제의_마지막_도읍",
    "통설_04_세_나라는_땅으로_이어졌나",
    "통설_05_백제의_땅",
    "통설_06_삼한의_자리",
    "통설_07_신라는_백제의_동쪽인가",
    "통설_08_고조선의_패수",
    "통설_09_낙랑군의_자리",
    "통설_10_발해와_신라의_경계",
    "통설_11_고려의_서북_경계",
    "통설_12_초기_고구려의_자리",
    "통설_13_통일신라의_북쪽_끝",
    "통설_14_고구려의_평양",
    "한국_고대_나라의_크기",
})
SPAN = r"(기원전\s*)?(\d{1,4})(?:\s*~\s*(\d{1,4}))?\s*(년|세기)"
DATED = re.compile(r"^(#{2,3})\s+" + SPAN + r"\s*(?:무렵|까지|부터|앞뒤|뒤|앞)?\s*(?::|$)")  # 때만 적거나 "때: 일"로 적은 제목. "1370년에 …"처럼 원문 하나를 다룬 제목은 아니다
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+\.(?:svg|png|jpg))\)")
NONE = re.compile(r"지도 없음\s*:\s*(\S.{9,})")


def years(m: re.Match, at: int = 2) -> tuple[int, int]:
    """제목의 때를 해의 처음과 끝으로."""
    before, a, b, unit = m[at], int(m[at + 1]), int(m[at + 2] or m[at + 1]), m[at + 3]
    if unit == "세기":
        return (-a * 100, -b * 100 + 99) if before else (a * 100 - 99, b * 100)
    return (-a, -b) if before else (a, b)


def map_years(path: Path) -> list[tuple[int, int]]:
    """지도에 적힌 때. 모아 보기는 안의 지도마다 있다. 없으면 빈 목록."""
    if path.suffix != ".svg":
        return []
    return [(int(a), int(b)) for a, b in re.findall(r'data-years="(-?\d+),(-?\d+)"', path.read_text(encoding="utf-8"))]


def sections(text: str) -> list[tuple[int, str, str]]:
    """제목마다 줄 번호, 제목 줄, 다음의 같거나 높은 제목 앞까지의 글."""
    lines, heads, fence = text.splitlines(), [], False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fence = not fence
        elif not fence and re.match(r"#{1,6}\s", line):
            heads.append((i, len(line) - len(line.lstrip("#"))))
    out = []
    for k, (i, level) in enumerate(heads):
        end = next((j for j, other in heads[k + 1:] if other <= level), len(lines))
        out.append((i + 1, lines[i], "\n".join(lines[i + 1:end])))
    return out


def title(path: Path, text: str) -> str:
    m = re.search(r"(?m)^title:\s*(.+)$", text) or re.search(r"(?m)^#\s+(.+)$", text)
    return m[1].strip() if m else path.stem.replace("_", " ")


def about_land(path: Path, text: str) -> bool:
    return path.stem not in EXEMPT and bool(LAND.search(path.stem.replace("_", " ") + " " + title(path, text)))


def check(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    if not about_land(path, text):
        return []
    out = []
    for name in IMAGE.findall(text):
        if not (path.parent / unquote(name)).exists():
            out.append(f"그림 파일이 없다: {name}")
    parts = sections(text)
    top = next((body for _, head, body in parts if re.match(r"##\s+한눈에 보기", head)), None)
    if top is None:
        if not IMAGE.search(text):
            out.append("지도가 하나도 없다")
    elif not IMAGE.search(top):
        out.append('"한눈에 보기"에 지도가 없다')
    for line, head, body in parts:
        m = DATED.match(head)
        if not m or NONE.search(body):
            continue
        found = [path.parent / unquote(n) for n in IMAGE.findall(body)]
        if not found:
            out.append(f"{line}줄 '{head.lstrip('# ')}': 이 때의 지도가 없다. 그릴 수 없으면 '지도 없음: 까닭'을 적는다")
            continue
        a, b = years(m)
        spans = [map_years(p) for p in found if p.exists()]
        if spans and all(spans) and not any(x <= b and a <= y for s in spans for x, y in s):
            out.append(f"{line}줄 '{head.lstrip('# ')}': 지도의 때가 제목의 때와 겹치지 않는다")
    return out


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or sorted((ROOT / "topics").glob("*.md"))
    bad = late = seen = 0
    for path in paths:
        if not about_land(path, path.read_text(encoding="utf-8")):
            continue
        seen += 1
        problems = check(path)
        if path.stem in BACKLOG:
            if problems:
                late += 1
                print(f"밀린 것  {path.stem}: {len(problems)}곳")
            else:
                bad += 1
                print(f"{path.stem}: 지도를 갖추었다. BACKLOG에서 뺀다")
        elif problems:
            bad += 1
            print(f"{path.stem}")
            print("".join(f"   - {p}\n" for p in problems), end="")
    print(f"땅을 다루는 문서 {seen}, 통과 {seen - bad - late}, 떨어짐 {bad}, 지도가 밀린 문서 {late}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
