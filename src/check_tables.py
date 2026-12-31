"""쟁점 문서의 표가 자료(data/eras.json)의 수와 같은지 본다.

자료에서 옮긴 표 바로 앞에는 닻을 둔다(사이에는 빈 줄만 둔다).
  <a id="t-pairs-sea"></a>     가능한_짝의_수
  <a id="t-pairs-nosea"></a>   대해를_바다로_정하지_않은_수
  <a id="t-fill"></a>          갈래마다의 채움

표의 칸은 줄의 이름, 칸의 제목, 칸 안의 이름을 모아 자료의 한 수와 짝짓는다. 가로와 세로는 바꾸어도 된다.
  t-pairs-*  | 1리 0.355km, 뭍 65% | 네모 | 하북·산동 5,811, 요동 2,445 | … |   칸의 제목은 "같은 때", "6세기부터" …
  t-fill     | 가 | 600~660년 | 신라 | 97% | 100% | 98% |                      칸의 제목은 뭍, 동서, 남북
             갈래는 "가", "갈래 가", 자료의 이름으로, 때는 "660"이나 자료의 이름으로 적는다
다음을 떨어뜨린다.
  - 자료와 다른 수, 자료에 없는 수, 자료의 어느 수인지 알 수 없는 수
  - 자료에 있는데 표에서 빠진 수("없음"이라고 적은 것도 같다)
  - 한 문서에서 한 표의 줄이 모두 다른 표에 글자까지 같게 있는 것. 닻이 없는 표에도 건다
  - 표가 뒤따르지 않는 닻, 모르는 t- 닻, 겹치는 닻

사용: python src/check_tables.py [문서 ...]   파일을 주지 않으면 쟁점 문서를 모두 본다.
"""
from __future__ import annotations

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
PAIRS = {"t-pairs-sea": "가능한_짝의_수", "t-pairs-nosea": "대해를_바다로_정하지_않은_수"}
NONE = {"", "-", "없음", "기록 없음"}
Leaf = tuple[tuple[frozenset, ...], float, str]  # 자리마다 쓸 수 있는 이름들, 수, 알릴 때 쓰는 이름


def _plain(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\*\*|<[^>]*>", "", s)).strip()


def tables(text: str) -> list[tuple[int, list[str], list[list[str]]]]:
    """표마다 첫 줄의 번호, 제목 칸, 본문 줄."""
    out, now = [], []
    for i, line in enumerate(text.splitlines() + [""], 1):
        if line.lstrip().startswith("|"):
            now.append((i, [_plain(c) for c in line.strip().strip("|").split("|")]))
        elif now:
            if len(now) > 1 and all(re.fullmatch(r":?-+:?", c) for c in now[1][1]):
                out.append((now[0][0], now[0][1], [r for _, r in now[2:]]))
            now = []
    return out


def leaves(eras: dict, anchor: str) -> list[Leaf]:
    out: list[Leaf] = []
    if anchor in PAIRS:
        for k, shapes in eras.get(PAIRS[anchor], {}).items():
            for shape, steps in shapes.items():
                for step, places in steps.items():
                    for place, n in places.items():
                        out.append((tuple(frozenset({z}) for z in (k, shape, step, place)), n, f"{k} / {shape} / {step} / {place}"))
        return out
    for b, v in eras.get("갈래", {}).items():
        for when, lands in v.get("채움", {}).items():
            for who, part in lands.items():
                for word, n in part.items():
                    names = (frozenset({b, f"갈래 {b}", v.get("이름", b)}), frozenset({when, eras["때"].get(when, {}).get("이름", when)}), frozenset({who}), frozenset({word}))
                    out.append((names, n, f"갈래 {b} / {when} / {who} / {word}"))
    return out


def _find(all_: list[Leaf], labels: set[str]) -> list[Leaf]:
    """이름이 모두 맞는 수. 적지 않은 자리는 가리지 않는다."""
    known = [set().union(*(f[0][d] for f in all_)) for d in range(4)]
    return [f for f in all_ if all(f[0][d] & labels or not known[d] & labels for d in range(4))]


def compare(head: list[str], rows: list[list[str]], all_: list[Leaf], fill: bool) -> list[str]:
    """표 하나를 자료와 견준다."""
    out: list[str] = []
    names = set().union(*(z for f in all_ for z in f[0]))
    title = [re.sub(r"\s*%$", "", h) for h in head]
    seen: set[str] = set()
    for row in rows:
        if len(row) != len(head):
            out.append(f"'{' | '.join(row)[:40]}' 줄의 칸 수가 제목과 다르다")
            continue
        keys = {c for c in row if c in names}
        for h, cell in zip(title, row):
            if cell in names:
                continue
            where = f"'{', '.join(c for c in row if c in keys) or row[0]}' 줄의 '{h}' 칸"
            here = keys | ({h} & names)
            if cell in NONE:
                continue  # 자료에 수가 있으면 끝에서 빠진 수로 잡힌다
            parts = [re.fullmatch(r"(?:(.*?\D)\s*)?(\d[\d,]*(?:\.\d+)?)\s*%?", p.strip()) for p in re.split(r",\s+|;|/", cell)]
            inline = [m for m in parts if m and (m[1] or "").strip() in names]
            if h not in names and not inline:
                if re.search(r"\d\s*%" if fill else r"\d", cell):
                    out.append(f"{where}이 자료의 무엇인지 알 수 없다: {cell[:40]}")
                continue
            for m in parts:
                word = (m[1] or "").strip() if m else ""
                if not m or (word and word not in names):
                    out.append(f"{where}을 읽을 수 없다: {cell[:40]}")
                    continue
                got = float(m[2].replace(",", ""))
                fit = _find(all_, here | ({word} if word else set()))
                if len(fit) > 1:
                    out.append(f"{where}의 {m[0]}이(가) 자료의 어느 수인지 알 수 없다")
                elif not fit:
                    if got:
                        out.append(f"{where}의 {m[0]}은(는) 자료에 없다")
                else:
                    seen.add(fit[0][2])
                    if got != fit[0][1]:
                        out.append(f"{where}의 {m[0]}이(가) 자료와 다르다. 자료는 {fit[0][1]:,}이다")
    lost = [f for f in all_ if f[1] and f[2] not in seen]
    out += [f"자료의 {f[2]} {f[1]:,}이(가) 표에 없다" for f in lost[:5]]
    if len(lost) > 5:
        out.append(f"그 밖에 표에 없는 수가 {len(lost) - 5}개 더 있다")
    return out


def check(text: str, eras: dict) -> list[str]:
    out: list[str] = []
    found = tables(text)
    for k, (i, _, a) in enumerate(found):
        for j, _, b in found[k + 1:]:
            few, many = (a, b) if len(a) <= len(b) else (b, a)
            if few and any(re.search(r"\d", c) for r in few for c in r) and all(r in many for r in few):
                out.append(f"{i}째 줄의 표와 {j}째 줄의 표가 글자까지 같다(본문 {len(few)}줄). 한 자료를 두 번 옮겼는지 본다")
    lines, used = text.splitlines(), set()
    for i, line in enumerate(lines, 1):
        for name in re.findall(r'<a id="(t-[^"]*)"', line):
            if name not in PAIRS and name != "t-fill":
                out.append(f"{i}째 줄: 모르는 표의 닻 {name}이다")
                continue
            if name in used:
                out.append(f"{i}째 줄: 표의 닻 {name}이(가) 겹친다")
            used.add(name)
            after = next((j for j in range(i + 1, len(lines) + 1) if lines[j - 1].strip()), 0)
            table = next((t for t in found if t[0] == after), None)
            if not table:
                out.append(f"{i}째 줄: 닻 {name} 바로 뒤에 표가 없다")
                continue
            data = leaves(eras, name)
            if not data:
                out.append(f"{i}째 줄: 닻 {name}의 자료가 data/eras.json에 없다")
                continue
            out += [f"표 {name}({after}째 줄): {b}" for b in compare(table[1], table[2], data, name == "t-fill")]
    return out


def main(argv: list[str]) -> int:
    eras = json.loads((ROOT / "data/eras.json").read_text(encoding="utf-8"))
    files, fail, count = [Path(a) for a in argv] or sorted((ROOT / "topics").glob("*.md")), 0, 0
    for p in files:
        text = p.read_text(encoding="utf-8")
        bad = check(text, eras)
        count += len(re.findall(r'<a id="t-', text))
        fail += bool(bad)
        if bad:
            print(f"떨어짐 {p.name}")
            for b in bad:
                print("   -", b)
    print(f"본 문서 {len(files)}, 통과 {len(files) - fail}. 자료와 견준 표의 닻 {count}")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
