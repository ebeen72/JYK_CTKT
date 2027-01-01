"""때의 차례로 이어진 지도에서 앞 지도의 땅이 까닭 없이 사라지지 않는지 본다.

앞 시기의 땅은 빼앗겼거나 주인이 바뀌었다는 글이 있을 때만 바꾼다. 바꾸었으면 다음 지도의 설명에 한 줄로 적는다.
  이어짐: <나라>, <해>에 <까닭>      예) "이어짐: 삼한, 009년에 백제가 마한을 아우름(『삼국사기』)"
나라 이름은 앞 지도의 data-land와 똑같이 적는다. 이름이 바뀐 나라도 이 줄로 알리고, 이어받은 나라의 이름을 까닭에 넣는다.
다음을 떨어뜨린다.
  - 앞 지도에 땅이 있던 나라가 다음 지도에 하나도 없는데 그 나라의 "이어짐:" 줄이 없는 것
  - 앞 지도의 그 나라 땅 가운데 다음 지도에서 같은 나라로도, "이어짐:" 줄에 적힌 이어받은 나라로도 칠하지 않은 비율이
    열에 넷을 넘는데 그 나라의 "이어짐:" 줄이 없는 것. 땅은 10km 칸으로 세고, 한 나라의 여러 땅은 합친다. 옅게 남긴 땅도 칠한 땅이다
  - "이어짐:" 줄에 해(숫자 1~4자리와 년 또는 세기)나 까닭이 없는 것
  - 고구려, 백제, 신라 가운데 땅이 없는 나라가 있는데 "<나라>: <까닭> 그리지 않음"이라고 적지 않은 것. 모든 지도에서 본다
땅은 data-land가 있는 묶음의 칠한 path다. 이름표와 점(data-nation만 있는 것)은 땅으로 치지 않는다.
까닭이 원문에 있는지, 이어받았다는 나라가 정말 그 땅에 칠해졌는지는 떨어뜨리지 않는다. 뒤의 것은 비율로 보여 주기만 한다.
없어진 땅이 열에 넷을 넘지 않으면 떨어뜨리지 않는다. 비율을 함께 적으니 읽어서 본다.

사용: python src/check_carry.py [SVG 파일 ...]   파일을 주면 준 차례대로 잇는다. 주지 않으면 PREFIXES의 묶음을 번호 차례로 본다.
"""
from __future__ import annotations

from pathlib import Path
import math
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_maps import ROOT, _tag, fill, rings  # noqa: E402

PREFIXES = ("초기_나라들",)  # 여러 나라를 함께 놓고 때마다 이은 묶음. 파일 이름은 "<앞말>_<번호>_<때>.svg"
THREE = ("고구려", "백제", "신라")
STEP, HALF = 10.0, 0.4  # 칸의 크기(km), 없어져도 되는 비율
UNKNOWN = re.compile(r"찾지 못|찾지 못함|모름|모른다|글이 없|적혀 있지 않")
CHANGED = re.compile(r"빼앗|차지|아우|얻|잃|항복|옮|쫓|나뉨|나라로|이어받|끝나|가짐|고구려의 땅|침")
CARRY = re.compile(r"이어짐\s*:\s*([^,]*?)\s*(?:,\s*(.*))?$")
YEAR = re.compile(r"(?<!\d)\d{1,4}\s*(?:년|세기)(?:\s*(?:무렵|앞|뒤))?에?")


def series(prefix: str, folder: Path = ROOT / "topics") -> list[Path]:
    """한 묶음의 지도를 번호 차례로."""
    found = [(int(m[1]), p) for p in folder.glob("*.svg") if (m := re.fullmatch(re.escape(prefix) + r"_(\d+)_.+\.svg", p.name))]
    return [p for _, p in sorted(found)]


class Map:
    def __init__(self, text: str) -> None:
        root = ET.fromstring(text)
        self.lands: dict[str, list[list]] = {}  # 나라마다 땅(path)의 목록. path는 고리의 목록
        self.bad: list[str] = []
        for g in root.iter():
            who = g.get("data-land")
            for e in g.iter() if who else ():
                if _tag(e) != "path" or e.get("fill") == "none" or 0 in (float(e.get("opacity", 1)), float(e.get("fill-opacity", 1))):
                    continue
                if re.search(r"[^MLZ\d\s,.\-]", e.get("d", "")):
                    self.bad.append(f"{who}: 땅의 path를 읽지 못한다. M, L, Z로만 그린다")
                elif shape := rings(e.get("d", "")):
                    self.lands.setdefault(who, []).append(shape)
        self.notes = ["".join(e.itertext()).strip() for e in root.iter() if _tag(e) == "text"]
        self.lines = [(m[1], m[2] or "") for t in self.notes if (m := CARRY.match(t))]
        self.carry: dict[str, str] = {}  # 한 나라에 줄이 여럿이면 잇는다
        for n, why in self.lines:
            self.carry[n] = f"{self.carry.get(n, '')} {why}".strip()


def lost(a: Map, b: Map) -> dict[str, tuple[float, list[str]]]:
    """앞 지도의 나라마다, 다음 지도에서 없어진 땅의 비율과 "이어짐:" 줄에 적힌 이어받은 나라."""
    points = [q for m in (a, b) for shapes in m.lands.values() for s in shapes for r in s for q in r]
    if not points:
        return {}
    # 두 지도에 같은 칸을 쓴다. 가장자리 칸이 잘리지 않게 한 칸씩 넓힌다
    x0, y0 = (math.floor(min(q[k] for q in points) / STEP) * STEP - STEP for k in (0, 1))
    x1, y1 = (max(q[k] for q in points) + STEP for k in (0, 1))
    cells = lambda shapes: set().union(*(fill(s, STEP, (x0, y0, x1, y1)) for s in shapes))  # 땅마다 따로 칠해 합친다
    after = {n: cells(s) for n, s in b.lands.items()}
    out = {}
    for n, shapes in a.lands.items():
        heirs = [k for k in after if k != n and k in b.carry.get(n, "")]
        before = cells(shapes)
        left = before - after.get(n, set()).union(*(after[k] for k in heirs))
        out[n] = (len(left) / len(before) if before else 0.0, heirs)
    return out


def alone(m: Map) -> list[str]:
    """지도 한 장만 보고 아는 것."""
    out = list(m.bad)
    for n in THREE:
        if n not in m.lands and not any(re.match(rf"{n}\s*:\s*\S.*\s그리지 않음", t) for t in m.notes):
            out.append(f"{n}의 땅이 없다. 까닭을 '{n}: … 그리지 않음'으로 적는다")
    for n, why in m.lines:
        if not YEAR.search(why):
            out.append(f"'이어짐: {n}' 줄에 해가 없다")
        elif len(re.sub(r"\W", "", YEAR.sub("", why))) < 2:
            out.append(f"'이어짐: {n}' 줄에 까닭이 없다")
        elif UNKNOWN.search(why) and not CHANGED.search(why):
            out.append(f"'이어짐: {n}': 글을 찾지 못했거나 주인을 모른다는 것은 땅이 없어진 까닭이 아니다. 땅을 옅게 이어 그린다")
    return out


def between(a: Map, b: Map) -> list[str]:
    """앞 지도에서 다음 지도로 넘어오며 까닭 없이 사라진 땅."""
    out = []
    for n, (part, _) in lost(a, b).items():
        if n in b.carry:
            continue
        if n not in b.lands:
            out.append(f"{n}: 앞 지도에 있던 땅이 하나도 없다. '이어짐: {n}, <해>에 <까닭>'을 적는다")
        elif part > HALF:
            out.append(f"{n}: 앞 지도에 있던 땅의 {part:.0%}가 없다. 그대로 두거나 '이어짐: {n}, <해>에 <까닭>'을 적는다")
    return out


def run(paths: list[Path]) -> int:
    """차례대로 이어 보고 떨어진 지도의 수를 돌려준다."""
    fail, before = 0, None
    for p in paths:
        now = Map(p.read_text(encoding="utf-8"))
        bad = alone(now) + (between(before, now) if before else [])
        fail += bool(bad)
        print(f"{'떨어짐' if bad else '통과'} {p.name}")
        for b in bad:
            print("   -", b)
        if before:
            parts = [f"{n} {part:.0%}" + (f"({', '.join(heirs)}의 땅까지 셈)" if heirs else "") for n, (part, heirs) in lost(before, now).items()]
            print("   앞 지도의 땅 가운데 없어진 비율:", ", ".join(parts))
        before = now
    print(f"이어 본 지도 {len(paths)}장, 통과 {len(paths) - fail}장, 떨어짐 {fail}장")
    return fail


def main(argv: list[str]) -> int:
    fail = 0
    for paths in [[Path(a) for a in argv]] if argv else [series(n) for n in PREFIXES]:
        if not paths:
            print("이어 볼 지도를 찾지 못했다. PREFIXES의 앞말을 본다")
        fail += run(paths) if paths else 1
    return 1 if fail else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
