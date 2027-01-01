"""지도에 그린 것마다 근거가 있는지 본다.

지도(SVG)의 뿌리에는 data-years="처음,끝"을, 그린 것은 저마다 <g data-kind="…"> 안에 둔다.

  base    바탕의 땅과 물. 첫 path가 땅이다
  ui      제목과 설명. 지도의 위아래 가장자리에만 둔다
  city    지금 도시. data/map_places.json의 "도시"에 있는 이름만
  record  기록에 있는 땅
  place   기록에 있는 자리(점)
  route   기록에 있는 길
  guess   정한 것. 옅게 칠하고 "추정"이라고 적는다

record, place, route, guess에는 두 가지를 따로 단다.
  data-src  무엇이 적혀 있나: data/passages.jsonl의 번호(쉼표로 여럿)
  data-loc  왜 그 자리인가:
            solved:고을          거리로 구한 고을(data/solved_places.json)
            inscribed:곳         새긴 글이 나온 곳(data/map_places.json의 "새긴 글")
            measured:고을;az=90;li=680;km=0.355;say=東/百八十里/五百里
                                 고을에서 잰 자리. 여러 번 이어 재면 ">"로 잇는다. say는 원문의 방향과 리 수이고, 원문에 있는지와 방향이 맞는지를 본다
            chosen:닻;까닭       정한 것. guess에만 쓴다. 닻은 푼 고을이나 새긴 글이 나온 곳이고, 그린 땅에 들어야 한다
  data-locsrc  자리를 정한 글이 따로 있으면 그 번호. 지도의 때와 150년 넘게 떨어지면 추정에만 쓴다
  새긴 글은 "이 글이 여기서 나왔다"까지만 받친다. 도읍이나 나라의 자리라는 뜻이 아니다.
  data-role    held(차지한 곳), raid(친 곳), lost(잃은 곳), rival(다른 나라의 것), base(원문의 동서와 남북의 크기로 깐 바탕의 땅), land(더한 땅), reach(친 곳과 맞닿은 땅), added(뒤에 더한 땅), neighbor(이웃의 땅), compare(견준 자리)
               차지한 곳이나 친 곳을 적은 지도에는 바탕의 땅(base)이 먼저 있어야 한다. 크기(data-size)와 그린 네모의 폭(data-box, km)이 있어야 한다.
               1리는 후한과 3세기에 0.32km, 그 뒤에 0.355km 하나씩만 쓴다. 같은 기록은 어느 지도에서나 같은 크기다.
               차지한 곳을 모두 품고, 친 곳과 다른 나라의 것은 품지 않아야 한다(45km까지는 흔들림으로 본다).
               그보다 어긋나는 곳은 지도의 설명에 "안 맞은 것"으로 적어야 한다. 땅을 덧붙이거나 구멍을 뚫어 맞추지 않는다. 더한 땅은 바탕과 이어져야 한다
               친 곳이 있으면 그 옆에 맞닿은 땅이 있어야 한다. 건너뛰고 칠 수는 없기 때문이다
               칠한 땅(land)은 차지한 곳을 하나는 품어야 하고, 친 곳과 다른 나라의 것을 품으면 안 된다
  data-land    한 나라만 놓은 지도에 이웃의 땅을 함께 칠하면, 누구의 땅인지 적는다
  data-nation  한 지도에 여러 나라를 놓으면 땅과 점마다 어느 나라의 것인지 단다. 나라마다 따로 본다. 땅은 겹쳐도 된다. 뺏고 빼앗긴
               땅이거나 때가 다른 땅일 수 있다. 다만 아래 땅이 비치게 칠하고(불투명도 0.7 아래), 설명에 "겹친 곳: "으로
               두 나라의 이름, 해, "다툰 땅" "주인이 바뀐 땅" "싸운 기록은 찾지 못함" 가운데 하나를 적어야 한다
칠한 땅의 경계는 정확히 알 수 없으므로 번지게(표준편차 25km 넘게) 그린다. 딱 끊어 그리면 떨어진다.
기록으로 칠한 땅에는 data-size="ew=450;ns=900;km=0.30,0.43"을 단다. 그려진 땅을 재어 견준다. 없으면 추정으로만 그린다.
"사방 몇 리(方)"를 한 변의 폭이 아니라 네모로 고친 넓이로 읽은 땅에는 data-read="area"를 단다. "동서 몇 리, 남북 몇 리"에는 쓸 수 없다.
  - 짙은 땅(data-core="1"인 path 하나)의 넓이가 적힌 크기의 네모와 같고(6%까지), 한 덩어리이고, 잰 자리를 품는다
  - 원문이 땅이 산과 해 사이에 있다고 적은 나라는 data-sea="1"을 달아 해까지 넣어 센다. 지도에 "해까지 넣은 넓이"라고 적는다
  - 짙은 땅 안에 구멍을 뚫거나(3% 넘게) 가지를 뻗어(볼록하게 감싼 넓이의 55% 아래) 맞추지 않는다
  - 드물게 드는 곳까지 넣은 옅은 땅은 짙은 땅의 1.6배까지다
  - 지도의 설명에 "넓이로 읽음: (나라) 동서 N배, 남북 N배"를 적는다. 그린 땅을 재어 0.15배까지 맞아야 한다
원문의 크기를 옅은 네모로 깐 지도(data-size="나라"처럼 값이 나라 이름인 것이 하나라도 있는 지도)에는 다음을 더 건다.
  - data-land가 있는 나라마다 data-size="나라"인 네모가 하나씩 있다. 네모는 path로 그리고, 바다 위에도 깔므로 땅으로 자르거나 번지게 하지 않는다
  - 칠한 땅에는 data-fill="뭍 %"와 data-box="x0,y0,x1,y1"(네모를 감싸는 지도 좌표)을 단다. data-box는 viewBox 안에 모두 들어가고, 네모는 data-box 안에 든다
  - 앞 시기의 땅이거나 크기가 적혀 있지 않은 땅은 data-role="neighbor"로 달고, 그 까닭을 그 나라의 글에 적으면 네모를 깔지 않아도 된다
  - 나라마다 "원문의 크기 가운데 뭍 N%"라고 적고 data-fill과 같은 수다. 90% 아래면 "크기가 모자람"도 적는다
    글은 그 나라의 묶음(data-land, data-size, data-nation) 안에 두거나, 나라 이름을 앞에 함께 적는다
  - "지도 밖으로 더 나감"으로 넘어가지 못한다
해의 폭이 150년을 넘거나, 그 일보다 한참 뒤에 엮은 책의 글은 추정에만 쓴다.

사용: python src/check_maps.py [SVG 파일 ...]   파일을 주지 않으면 쟁점 문서가 싣는 지도를 모두 본다.
근거 표시를 달기 전에 만든 지도는 UNMARKED에 이름을 적어 두고 따로 센다.
이 검사는 원문을 옳게 읽었는지는 보지 못한다.
"""
from __future__ import annotations

from pathlib import Path
import json
import math
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
R, S1, S2, LON0, LAT0 = 6371.0, 30.0, 44.0, 121.0, 37.0  # 람베르트 원뿔 도법. 지도의 1단위는 1km
UNSURE = re.compile(r"해 없음|적혀 있지 않|모름|따라 다름|어느 쪽인지")
NATION = re.compile(r"고구려|고려|신라|백제|부여|가야|낙랑|대방|삼한|마한|진한|변한|말갈|발해|왜|남제|북위|옥저|예맥|조선")
DRAWN = {"path", "circle", "ellipse", "rect", "polygon", "polyline", "line", "text", "image", "use"}
LATER = re.compile(r"삼국사기|삼국유사|일본서기|자치통감|고려사")
DIRS = {"東": 90, "西": 270, "南": 180, "北": 0, "東南": 135, "東北": 45, "西南": 225, "西北": 315}
UNMARKED = {
    "대륙에_놓아_보기_고구려.svg", "대륙에_놓아_보기_신라_바닷가.svg", "대륙에_놓아_보기_신라_산동.svg",
    "함께_놓기_3세기.svg", "함께_놓기_3세기_비율.svg", "함께_놓기_7세기.svg",
    "지명_풀이_확인.svg", "백제_6세기의_크기.svg", "백제_다섯_성의_거리.svg", "백제_요서.svg",
}
KINDS = {"record", "place", "route", "guess"}


def number(text: str) -> int:
    """한자로 적은 수. 千四百里 → 1400"""
    total = now = 0
    for c in text:
        if c in "一二三四五六七八九":
            now = "一二三四五六七八九".index(c) + 1
        elif c in "十百千萬":
            total += (now or 1) * {"十": 10, "百": 100, "千": 1000, "萬": 10000}[c]
            now = 0
    return total + now


def _cone() -> tuple[float, float, float]:
    a, b = math.radians(S1), math.radians(S2)
    t = lambda x: math.tan(math.pi / 4 + x / 2)
    n = math.log(math.cos(a) / math.cos(b)) / math.log(t(b) / t(a))
    f = math.cos(a) * t(a) ** n / n
    return n, f, R * f / t(math.radians(LAT0)) ** n


def project(lat: float, lon: float) -> tuple[float, float]:
    n, f, q0 = _cone()
    q = R * f / math.tan(math.pi / 4 + math.radians(lat) / 2) ** n
    w = n * math.radians(lon - LON0)
    return q * math.sin(w), -(q0 - q * math.cos(w))


def tilt(x: float, y: float) -> float:
    """그 자리에서 정북이 화면의 위에서 기운 각도(라디안)."""
    _, _, q0 = _cone()
    return math.atan2(x, q0 + y)


def go(lat: float, lon: float, az: float, km: float) -> tuple[float, float]:
    a, z, d = math.radians(lat), math.radians(az), km / R
    b = math.asin(math.sin(a) * math.cos(d) + math.cos(a) * math.sin(d) * math.cos(z))
    c = math.atan2(math.sin(z) * math.sin(d) * math.cos(a), math.cos(d) - math.sin(a) * math.sin(b))
    return math.degrees(b), lon + math.degrees(c)


def rings(d: str) -> list[list[tuple[float, float]]]:
    out = []
    for part in re.split(r"(?=M)", d or ""):
        v = [float(z) for z in re.findall(r"-?\d+(?:\.\d+)?", part)]
        if len(v) >= 6:
            out.append(list(zip(v[::2], v[1::2])))
    return out


def fill(rs: list, step: float, box: tuple[float, float, float, float]) -> set[tuple[int, int]]:
    """고리들이 덮는 칸(짝홀 규칙)."""
    x0, y0, x1, y1 = box
    out: set[tuple[int, int]] = set()
    edges = [(p, q) for r in rs for p, q in zip(r, r[1:] + r[:1]) if p[1] != q[1]]
    for j in range(int((y1 - y0) / step) + 1):
        y = y0 + (j + 0.5) * step
        xs = sorted(p[0] + (y - p[1]) * (q[0] - p[0]) / (q[1] - p[1]) for p, q in edges if (p[1] <= y) != (q[1] <= y))
        for a, b in zip(xs[::2], xs[1::2]):
            for i in range(max(0, math.ceil((a - x0) / step - 0.5)), int((min(b, x1) - x0) / step - 0.5) + 1):
                out.add((i, j))
    return out


def painted(shapes, step: float, box: tuple[float, float, float, float]) -> set[tuple[int, int]]:
    """칠한 path들이 덮는 칸. 짙기를 달리해 겹쳐 칠한 것은 path마다 재어 합친다. 한데 모아 재면 겹친 가운데가 구멍이 된다."""
    out: set[tuple[int, int]] = set()
    for e in shapes:
        out |= fill(rings(e.get("d")), step, box)
    return out


class Data:
    def __init__(self, root: Path = ROOT) -> None:
        self.passages: dict[str, dict] = {}
        for line in (root / "data/passages.jsonl").read_text(encoding="utf-8").splitlines():
            x = json.loads(line)
            for u in x["쓰임"]:
                p = self.passages.setdefault(u["번호"], {"해": [], "언제": "", "종류": set(), "글": "", "책": ""})
                p["글"] += " " + x["원문"]
                p["책"] = x["책"]
                if u.get("해"):
                    p["해"].append(u["해"])
                p["언제"] += " " + u["언제"]
                p["종류"] |= set(u["종류"])
        s = json.loads((root / "data/solved_places.json").read_text(encoding="utf-8"))
        self.solved = s["고을"]
        m = json.loads((root / "data/map_places.json").read_text(encoding="utf-8"))
        self.inscribed, self.city = m["새긴 글"], m["도시"]
        f = root / "data/eras.json"
        self.eras = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"때": {}, "1리_km": 0.355}


def li_of(eras: dict, when: str) -> float:
    """그때의 1리(km). 때마다 적은 값, 자료 맨 위의 값, 0.355의 차례로 쓴다."""
    return eras["때"].get(when, {}).get("1리_km", eras.get("1리_km", 0.355))


def _tag(e: ET.Element) -> str:
    return e.tag.split("}")[-1]


def _points(g: ET.Element) -> list[tuple[float, float]]:
    return [(float(e.get("cx")), float(e.get("cy"))) for e in g.iter() if _tag(e) in ("circle", "ellipse")]


def _opts(s: str) -> dict[str, str]:
    return dict(z.split("=", 1) for z in s.split(";") if "=" in z)


def _parts(cells: set[tuple[int, int]]) -> list[int]:
    """이어진 덩어리마다 칸의 수. 큰 것부터."""
    left, parts = set(cells), []
    while left:
        stack, n = [left.pop()], 1
        while stack:
            i, j = stack.pop()
            for q in ((i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                if q in left:
                    left.remove(q)
                    stack.append(q)
                    n += 1
        parts.append(n)
    return sorted(parts, reverse=True)


def _enclosed(cells: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """땅에 둘러싸인 빈 칸."""
    x0, x1 = min(i for i, _ in cells) - 1, max(i for i, _ in cells) + 1
    y0, y1 = min(j for _, j in cells) - 1, max(j for _, j in cells) + 1
    out, stack = {(x0, y0)}, [(x0, y0)]
    while stack:
        i, j = stack.pop()
        for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if x0 <= q[0] <= x1 and y0 <= q[1] <= y1 and q not in cells and q not in out:
                out.add(q)
                stack.append(q)
    return {(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1)} - out - cells


def _hull(cells: set[tuple[int, int]]) -> float:
    """땅을 볼록하게 감싼 넓이(칸의 수)."""
    pts = sorted({(i + a, j + b) for i, j in cells for a in (0, 1) for b in (0, 1)})
    half = []
    for row in (pts, pts[::-1]):
        h: list[tuple[int, int]] = []
        for p in row:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        half += h[:-1]
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(half, half[1:] + half[:1]))) / 2


def spans(cells, vx: float, vy: float) -> tuple[float, float]:
    """칠한 칸의 동서와 남북 폭(km). 가운데 자리의 방위로 잰다."""
    pts = [(vx + (i + .5) * 10, vy + (j + .5) * 10) for i, j in cells]
    a = tilt(sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    u = [x * math.cos(a) - y * math.sin(a) for x, y in pts]
    w = [x * math.sin(a) + y * math.cos(a) for x, y in pts]
    return max(u) - min(u) + 10, max(w) - min(w) + 10


def area_read(g: ET.Element, paths: list, box, ground, spot, texts: list[str], hanja: list[str]) -> list[str]:
    """사방 몇 리를 넓이로 읽은 땅. 넓이만 맞으면 어떤 모양도 되는 것을 막는다."""
    out: list[str] = []
    if not g.get("data-size"):
        return ["넓이로 읽은 땅에 원문의 크기(data-size)가 없다"]
    o, who = _opts(g.get("data-size", "")), g.get("data-nation", "")
    side = float(o.get("ew", 0)) * float(o.get("km", "0").split(",")[0])
    if not side or o.get("ew") != o.get("ns") or not any(re.search(r"方(?:可|數)?[一二三四五六七八九十百千萬]+(?:餘)?里", h) for h in hanja):
        out.append("넓이로 읽었는데 사방 몇 리라는 글이 아니다")
        return out
    core = [e for e in paths if e.get("data-core") == "1"]
    if len(core) != 1:
        out.append(f"짙은 땅(data-core)이 {len(core)}개다. 하나여야 한다")
        return out
    cells, wide = painted(core, 10, box), painted(paths, 10, box)
    if g.get("data-sea"):  # 땅이 산과 해 사이에 흩어져 있다고 적은 글에만 해까지 넣어 센다
        if not any(re.search(r"山海|以海", h) for h in hanja):
            out.append("해까지 넣어 셀 글이 없다")
        if not any("해까지 넣은 넓이" in z for z in texts):
            out.append("해까지 넣은 넓이라고 적지 않았다")
    else:
        cells, wide = cells & ground, wide & ground
    if not cells:
        out.append("넓이를 잴 땅이 없다")
        return out
    solid = painted(core, 10, box)
    hole = len(_enclosed(solid)) / len(solid)
    if hole > 0.03:
        out.append(f"짙은 땅 안에 빈 곳이 {hole:.0%} 있다. 고을 하나를 비키려고 구멍을 뚫지 않는다")
    if (full := len(solid) / _hull(solid)) < 0.55:
        out.append(f"짙은 땅이 감싼 넓이의 {full:.0%}뿐이다. 가지를 뻗어 맞춘 모양이다")
    if g.get("data-sea"):
        part = 100 * len(cells & ground) / len(cells)
        said = [float(z) for t in texts for z in re.findall(r"해까지 넣은 넓이이고 뭍은 (\d+)%", t) if not who or who in t]
        if part < 50:
            out.append(f"해까지 넣은 넓이의 뭍이 {part:.0f}%뿐이다")
        if not any(abs(z - part) <= 4 for z in said):
            out.append(f"뭍의 비율을 적지 않았거나 다르다. 재어 보니 {part:.0f}%다")
    got = len(cells) * 100 / side ** 2
    if abs(got - 1) > 0.06:
        out.append(f"짙은 땅의 넓이가 원문의 {got:.2f}배다")
    if len(wide) > 1.6 * len(cells):
        out.append(f"옅은 땅이 너무 넓다. 짙은 땅의 {len(wide) / len(cells):.1f}배다")
    if _parts(cells)[0] < 0.95 * len(cells):
        out.append("넓이로 읽은 땅이 한 덩어리가 아니다")
    if spot and not any(math.dist((box[0] + i * 10 + 5, box[1] + j * 10 + 5), spot) <= 30 for i, j in cells):
        out.append("넓이로 읽은 땅이 잰 자리를 품지 않는다")
    ew, ns = (z / side for z in spans(cells, box[0], box[1]))
    said = [(float(a), float(b)) for z in texts for a, b in re.findall(r"넓이로 읽음: " + (re.escape(who) + r"[^\n:]*?" if who else r"[^\n:]*?") + r"동서 ([\d.]+)배, 남북 ([\d.]+)배", z)]
    if not any(abs(a - ew) <= 0.15 and abs(b - ns) <= 0.15 for a, b in said):
        out.append(f"폭이 원문의 몇 배인지 적지 않았거나 다르다. 그린 땅은 동서 {ew:.1f}배, 남북 {ns:.1f}배다")
    return out


def _named(g: ET.Element) -> bool:
    """원문의 크기로 깐 옅은 네모인지. 값이 나라 이름이다(크기를 적은 옛 꼴은 "ew=…"다)."""
    return "=" not in g.get("data-size", "=")


def _drawn(g: ET.Element) -> list[ET.Element]:
    return [e for e in g.iter() if _tag(e) in ("path", "polygon", "rect") and e.get("fill") not in (None, "none")]


def _numbers(s: str) -> list[float]:
    return [float(z) for z in s.split(",")] if re.fullmatch(r"\s*-?[\d.]+\s*(,\s*-?[\d.]+\s*)*", s) else []


def _around(ew: float, ns: float, at: tuple[float, float]) -> tuple[float, float]:
    """동서와 남북의 길이(km)인 네모를 그 자리에 놓았을 때, 감싸는 화면의 폭과 높이."""
    a = abs(tilt(*at))
    return ew * math.cos(a) + ns * math.sin(a), ew * math.sin(a) + ns * math.cos(a)


def sizes(root: ET.Element, view: tuple[float, float, float, float]) -> list[str]:
    """원문의 크기를 네모로 깐 지도에만 거는 규칙. 뭍의 비율과 모자람을 적었는지 본다."""
    out: list[str] = []
    squares = [g for g in root.iter() if _named(g)]
    lands = [g for g in root.iter() if g.get("data-land")]
    # 앞 시기의 땅이나 크기가 적혀 있지 않은 땅은 네모를 깔 수 없다. 이웃(neighbor)으로 달고 그렇게 적은 것만 뺀다
    for g in [g for g in lands if g.get("data-role") == "neighbor" and g.get("data-read") != "area"]:
        n = g.get("data-land")
        told = " ".join("".join(e.itertext()) for h in root.iter() if n in (h.get("data-land"), h.get("data-nation")) for e in h.iter() if _tag(e) == "text")
        if not re.search(r"앞 시기|옛 땅|잃은 해|크기는 적혀 있지 않음", told):
            out.append(f"{n}: 원문의 크기를 네모로 깔지 않은 땅인데 까닭(앞 시기의 땅, 크기는 적혀 있지 않음)이 없다")
        if any(float(e.get("opacity", 1)) > 0.6 for e in _drawn(g)):
            out.append(f"{n}: 크기를 모르는 땅을 진하게 칠했다")
        lands.remove(g)
    who = sorted({g.get("data-land") for g in lands} - {g.get("data-land") for g in lands if g.get("data-read") == "area"})  # 넓이로 읽은 땅은 네모가 아니라 넓이로 잰다
    texts = ["".join(e.itertext()) for e in root.iter() if _tag(e) == "text"]
    if any("지도 밖으로 더 나감" in t for t in texts):
        out.append("원문의 크기를 네모로 깐 지도에 '지도 밖으로 더 나감'이라고 적었다. 네모가 다 들어가게 그린다")
    for g in root.iter():
        if g.get("data-role") == "base" and not g.get("data-land") and not _named(g):
            out.append(f"크기로 칠한 땅에 나라(data-land)가 없다: {''.join(g.itertext()).strip()[:16] or g.get('data-nation', '이름 없음')}")
    for n in sorted({g.get("data-size") for g in squares} - set(who)):
        out.append(f"{n}: 원문의 크기를 네모로 깔았는데 칠한 땅(data-land)이 없다")
    for n in who:
        mine = [g for g in squares if g.get("data-size") == n]
        if len(mine) != 1:
            out.append(f"{n}: 원문의 크기를 깐 네모(data-size)가 {len(mine)}개다. 하나여야 한다")
        fills = set()
        own = [g for g in lands if g.get("data-land") == n]
        for g in [g for g in own if _drawn(g)] or own[:1]:
            m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%?\s*", g.get("data-fill", ""))
            if not m or float(m[1]) > 100:
                out.append(f"{n}: 칠한 땅에 뭍의 비율(data-fill)이 없거나 0~100의 수가 아니다")
            else:
                fills.add(float(m[1]))
            b = _numbers(g.get("data-box", ""))
            if len(b) != 4 or b[0] >= b[2] or b[1] >= b[3]:
                out.append(f"{n}: 네모를 감싸는 좌표(data-box)가 x0,y0,x1,y1이 아니다")
                continue
            if b[0] < view[0] or b[1] < view[1] or b[2] > view[2] or b[3] > view[3]:
                out.append(f"{n}: 원문 크기의 네모가 지도 밖으로 나간다(data-box {g.get('data-box')})")
            for s in mine:
                v = [q for e in s.iter() if _tag(e) == "path" for z in rings(e.get("d")) for q in z]
                if not v:
                    out.append(f"{n}: 원문의 크기를 깐 네모에 그린 것(path)이 없다")
                elif min(x for x, _ in v) < b[0] - 2 or min(y for _, y in v) < b[1] - 2 or max(x for x, _ in v) > b[2] + 2 or max(y for _, y in v) > b[3] + 2:
                    out.append(f"{n}: 원문의 크기를 깐 네모가 data-box 밖으로 나간다")
        if len(fills) > 1:
            out.append(f"{n}: 뭍의 비율(data-fill)이 묶음마다 다르다")
        # 그 나라의 묶음 안에 적은 글과, 다른 곳에 나라 이름과 함께 적은 글
        inside = [e for g in root.iter() if n in (g.get("data-land"), g.get("data-nation")) or (_named(g) and g.get("data-size") == n) for e in g.iter() if _tag(e) == "text"]
        said, short = set(), False
        for e in root.iter():
            if _tag(e) != "text":
                continue
            t = "".join(e.itertext())
            for m in re.finditer(r"원문의 크기 가운데 뭍\s*(\d+(?:\.\d+)?)\s*%", t):
                before = [(t.rfind(z, 0, m.start()), len(z), z) for z in who if z in t[:m.start()]]
                if (max(before)[2] == n) if before else any(e is z for z in inside):
                    said.add(float(m[1]))
            short = short or "크기가 모자람" in t and (n in t or any(e is z for z in inside))
        if not said:
            out.append(f"{n}: '원문의 크기 가운데 뭍 N%'라고 적지 않았다")
        elif fills and said != fills:
            out.append(f"{n}: 글에는 뭍 {', '.join(f'{z:g}' for z in sorted(said))}%인데 data-fill은 {', '.join(f'{z:g}' for z in sorted(fills))}이다")
        if fills and min(fills) < 90 and not short:
            out.append(f"{n}: 뭍이 {min(fills):g}%인데 '크기가 모자람'이라고 적지 않았다")
    return out


def check(text: str, data: Data) -> list[str]:
    root = ET.fromstring(text)
    out: list[str] = []
    parts = [e for e in root if _tag(e) == "svg" and e.get("data-years")]
    if parts and not root.get("data-years"):  # 여러 장을 모은 그림은 한 장씩 본다
        for k, e in enumerate(parts, 1):
            one = f'<svg data-years="{e.get("data-years")}">{ET.tostring(e, encoding="unicode")}</svg>'
            out += [f"{k}번째 지도 {b}" for b in check(one, data)]
        for e in root:
            if e not in parts and e.get("data-kind") != "ui" and _tag(e) != "style" and NATION.search("".join(e.itertext())):
                out.append("모은 그림에 근거 없는 나라 이름을 적었다")
        return out
    if not root.get("data-years"):
        return ["지도의 때(data-years)가 없다"]
    y0, y1 = (int(z) for z in root.get("data-years").split(","))
    inner = [e for e in root.iter() if _tag(e) == "svg" and e.get("viewBox")][-1]
    vx, vy, vw, vh = (float(z) for z in inner.get("viewBox").split())
    clips = {c.get("id"): "".join(p.get("d", "") for p in c) for c in root.iter() if _tag(c) == "clipPath"}
    base = next((g for g in root.iter() if g.get("data-kind") == "base"), None)
    land = next((e.get("d") for e in base.iter() if _tag(e) == "path"), "") if base is not None else ""
    if not land:
        out.append("바탕의 땅(base)이 없다")
    box = (vx, vy, vx + vw, vy + vh)
    ground = fill(rings(land), 10, box)
    new = any(_named(g) for g in root.iter())
    if new:
        out += sizes(root, box)
    if "stroke-dasharray" in text:
        out.append("점선을 썼다")
    words = " ".join("".join(e.itertext()) for e in root.iter() if _tag(e) == "text")

    def said(loc: str, ids: list[str]) -> str | None:
        """잰 자리의 방향과 리 수가 원문에 있는지."""
        texts = [re.sub(r"[^\u3400-\u9fff]", "", data.passages[i]["글"]) for i in ids if i in data.passages]
        for step in loc.partition(":")[2].split(">"):
            o = _opts(step)
            words = [w for w in o.get("say", "").split("/") if w]
            if len(words) < 2 or words[0] not in DIRS:
                return "원문의 방향과 리 수(say)를 적지 않았다"
            for w in words:
                if not any(w in t for t in texts):
                    return f"'{w}'이(가) 단 원문에 없다"
            if sum(number(w) for w in words[1:]) != round(float(o["li"])):
                return f"원문의 리 수를 더하면 {sum(number(w) for w in words[1:])}리인데 {o['li']}리로 쟀다"
            turn = abs((float(o["az"]) - DIRS[words[0]] + 180) % 360 - 180)
            if turn > 45:
                return f"원문은 {words[0]}쪽인데 방위 {o['az']}도에 놓았다"
        return None

    def place_ok(loc: str) -> tuple[float, float] | None:
        kind, _, rest = loc.partition(":")
        name = rest.split(";")[0]
        if kind == "solved" and name in data.solved:
            return project(*data.solved[name])
        if kind == "inscribed" and name in data.inscribed:
            return project(*data.inscribed[name]["자리"])
        if kind == "measured":
            at = data.solved.get(name) or (data.inscribed.get(name) or {}).get("자리")
            for step in rest.split(">"):
                o = _opts(step)
                if not at or not {"az", "li", "km"} <= set(o):
                    return None
                at = go(*at, float(o["az"]), float(o["li"]) * float(o["km"]))
            return project(*at) if at else None
        return None

    def group(g: ET.Element, clipped: bool) -> None:
        kind, src, loc = g.get("data-kind"), g.get("data-src", ""), g.get("data-loc", "")
        name = f"[{kind}] {''.join(g.itertext()).strip()[:24] or src or '이름 없음'}"
        if kind == "base":
            return
        texts = [e for e in g.iter() if _tag(e) == "text"]
        if kind == "ui":
            for t in texts:
                y = float(t.get("y", 0))
                if vy + 175 < y < vy + vh - 230:
                    out.append(f"{name}: 설명 글이 지도 안쪽에 있다")
            if any(_tag(e) in ("circle", "ellipse") for e in g.iter()):
                out.append(f"{name}: 설명 묶음에 점을 그렸다")
            return
        if kind == "city":
            for t in texts:
                n = "".join(t.itertext()).strip()
                if n not in data.city:
                    out.append(f"{name}: 지금 도시 목록에 없는 이름이다")
                elif math.dist(project(*data.city[n]), (float(t.get("x")), float(t.get("y")))) > 60:
                    out.append(f"{name}: 지금 도시의 자리와 다르다")
            return
        if kind not in KINDS:
            out.append(f"{name}: 모르는 종류다")
            return
        ids = [z.strip() for z in src.split(",") if z.strip()]
        if not ids:
            out.append(f"{name}: 원문 번호(data-src)가 없다")
        for i in ids:
            p = data.passages.get(i)
            if not p:
                out.append(f"{name}: 원문 {i}이(가) 목록에 없다")
                continue
            if not any(a <= y1 and b >= y0 for a, b in p["해"]):
                out.append(f"{name}: 원문 {i}의 때가 지도의 때와 다르다({p['언제'].strip()[:30]})")
            elif kind != "guess" and (LATER.search(p["책"]) or max(b - a for a, b in p["해"]) > 150):
                out.append(f"{name}: 원문 {i}은(는) 뒤의 책이거나 때가 넓어 추정에만 쓸 수 있다")
            elif kind != "guess" and UNSURE.search(p["언제"]):
                out.append(f"{name}: 원문 {i}은(는) 때가 분명하지 않아 추정에만 쓸 수 있다")
        if not loc:
            out.append(f"{name}: 자리의 근거(data-loc)가 없다")
        elif kind == "guess":
            if loc.startswith("chosen:"):
                a, _, why = loc[7:].partition(";")
                far = {"reach": 130, "added": 250}.get(g.get("data-role"), 40)
                q = place_ok(f"solved:{a}") or place_ok(f"inscribed:{a}")
                r = [z for e in g.iter() if _tag(e) == "path" for ring in rings(e.get("d")) for z in ring] + _points(g)
                if q is None or len(why) < 5:
                    out.append(f"{name}: 정한 자리의 닻이나 까닭이 없다")
                elif r and not (min(x for x, _ in r) - far <= q[0] <= max(x for x, _ in r) + far and min(y for _, y in r) - far <= q[1] <= max(y for _, y in r) + far):
                    out.append(f"{name}: 그린 것에 닻 {a}이(가) 들지 않는다")
            elif any(place_ok(z) is None for z in loc.split("|")):
                out.append(f"{name}: 자리의 근거를 확인할 수 없다")
            if "추정" not in words:
                out.append(f"{name}: 지도에 '추정'이라고 적지 않았다")
        elif loc.startswith("chosen"):
            out.append(f"{name}: 정한 자리를 기록처럼 그렸다")
        else:
            for one in loc.split("|"):
                p = place_ok(one)
                if p is None:
                    out.append(f"{name}: 자리의 근거 {one}을(를) 확인할 수 없다")
                elif kind == "place" and not any(math.dist(p, q) <= 6 for q in _points(g)):
                    out.append(f"{name}: 점이 {one}의 자리에 있지 않다")
                elif kind == "record":
                    r = [q for e in g.iter() if _tag(e) == "path" for z in rings(e.get("d")) for q in z] + _points(g)
                    if r and not (min(a for a, _ in r) - 40 <= p[0] <= max(a for a, _ in r) + 40 and min(b for _, b in r) - 40 <= p[1] <= max(b for _, b in r) + 40):
                        out.append(f"{name}: 칠한 땅에 {one}이(가) 들지 않는다")
        for one in loc.split("|"):
            if one.startswith("measured:") and place_ok(one):
                far = [z.strip() for z in g.get("data-locsrc", "").split(",") if z.strip()]
                for i in far:
                    p = data.passages.get(i)
                    if not p:
                        out.append(f"{name}: 자리의 글 {i}이(가) 목록에 없다")
                    elif kind != "guess" and not any(a - 150 <= y1 and b + 150 >= y0 for a, b in p["해"]):
                        out.append(f"{name}: 자리의 글 {i}이(가) 150년 넘게 떨어져 추정에만 쓸 수 있다")
                why = said(one, ids + far)
                if why:
                    out.append(f"{name}: {why}")
        shapes = [e for e in g.iter() if _tag(e) in DRAWN - {"text"}]
        areas = [e for e in shapes if e.get("fill") not in (None, "none") and _tag(e) != "circle" or (_tag(e) == "circle" and float(e.get("r", 0)) > 14)]
        if _named(g):  # 바다 위에도 까는 옅은 네모. 땅으로 자르거나 번지게 하지 않는다
            if any(float(e.get("opacity", g.get("opacity", 1))) * float(e.get("fill-opacity", 1)) > 0.6 for e in areas):
                out.append(f"{name}: 원문의 크기를 깐 네모를 진하게 칠했다")
            return
        if kind != "route":
            for x, y in _points(g):
                i, j = int((x - vx) / 10), int((y - vy) / 10)
                if not any((i + a, j + b) in ground for a in (-1, 0, 1) for b in (-1, 0, 1)):
                    out.append(f"{name}: 점이 물 위에 있다")
            for e in shapes:
                if _tag(e) == "path" and e.get("fill") in (None, "none") and e.get("stroke") and not clipped and "clip-path" not in g.attrib:
                    out.append(f"{name}: 땅 밖으로 나갈 수 있는 선이 있다")
        for e in areas:
            if not clipped and "clip-path" not in g.attrib:
                out.append(f"{name}: 칠한 것이 땅으로 잘려 있지 않다")
                break
        blurs = {f.get("id"): float(b.get("stdDeviation", 0)) for f in root.iter() if _tag(f) == "filter" for b in f if _tag(b) == "feGaussianBlur"}
        for e in areas:
            m = re.match(r"url\(#(.+)\)", e.get("filter", ""))
            if blurs.get(m[1] if m else "", 0) < 25:
                out.append(f"{name}: 경계를 딱 끊어 그렸다. 정확히 알 수 없으므로 번지게 그린다")
                break
        if kind == "guess":
            for e in areas:
                if float(e.get("opacity", g.get("opacity", 1))) > 0.6:
                    out.append(f"{name}: 추정한 땅을 진하게 칠했다")
                    break
        size = g.get("data-size")
        if not new and g.get("data-nation") and re.search(r"지도 밖으로 더 나감: [^\n]*" + g.get("data-nation"), "\n".join("".join(e.itertext()) for e in root.iter() if _tag(e) == "text")):
            v = [q for e in areas if _tag(e) == "path" for z in rings(e.get("d")) for q in z]
            if v and size:  # 지도 끝에서 잘린 땅은 다 잴 수 없다. 끝에 닿는지와, 원문의 크기보다 크지 않은지만 본다
                o = _opts(size)
                li = float(o["km"].split(",")[1])
                half = 0.5 * math.hypot(float(o["ew"]), float(o["ns"])) * li * 1.06
                if min(x for x, _ in v) > vx + 15 and min(y for _, y in v) > vy + 15 and max(x for x, _ in v) < vx + vw - 15 and max(y for _, y in v) < vy + vh - 15:
                    out.append(f"{name}: 지도 밖으로 나간다고 적었는데 지도 끝에 닿지 않는다")
                if max(x for x, _ in v) - min(x for x, _ in v) > 2 * half or max(y for _, y in v) - min(y for _, y in v) > 2 * half:
                    out.append(f"{name}: 지도 밖으로 나간다고 적은 땅을 원문의 크기보다 크게 그렸다")
            return
        if kind == "record" and areas and not size:
            out.append(f"{name}: 넓이를 받치는 크기(data-size)가 없어 추정으로만 그릴 수 있다")
        for e in areas:
            if _tag(e) == "path":
                v = [q for z in rings(e.get("d")) for q in z]
                if v and size and (min(x for x, _ in v) < vx or max(x for x, _ in v) > vx + vw or min(y for _, y in v) < vy or max(y for _, y in v) > vy + vh):
                    out.append(f"{name}: 크기를 적은 땅이 지도 끝에서 잘렸다")
        paths = [e for e in areas if _tag(e) in ("path", "polygon")]
        if g.get("data-read") == "area":
            told = ["".join(e.itertext()) for e in root.iter() if _tag(e) == "text"]
            spot = place_ok(loc.split("|")[0]) if loc.startswith(("solved:", "measured:")) else None
            hanja = [data.passages[i]["글"] for i in ids if i in data.passages and "크기" in data.passages[i]["종류"]]
            out.extend(f"{name}: {z}" for z in area_read(g, paths, box, ground, spot, told, hanja))
        elif size:
            o = _opts(size)
            cells = painted(paths, 10, box)
            if not cells:
                out.append(f"{name}: 크기를 잴 땅이 없다")
                return
            on = cells & ground
            if len(on) < 0.95 * len(cells):
                out.append(f"{name}: 크기로 그린 땅의 {100 - round(100 * len(on) / len(cells))}%가 물에 빠졌다")
            pts = [(vx + (i + .5) * 10, vy + (j + .5) * 10) for i, j in on]
            cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            a = tilt(cx, cy)
            u = sorted((x - cx) * math.cos(a) - (y - cy) * math.sin(a) for x, y in pts)
            w = sorted((x - cx) * math.sin(a) + (y - cy) * math.cos(a) for x, y in pts)
            lo, hi = (float(z) for z in o["km"].split(","))
            for key, v, word in (("ew", u, "동서"), ("ns", w, "남북")):
                if key in o:
                    got, li = v[-1] - v[0] + 10, float(o[key])
                    least = 0 if new and g.get("data-fill") else lo * li * 0.94  # 네모를 깐 지도에서 모자란 것은 data-fill과 글로 적는다
                    # 땅이 적힌 폭에 닿지 못하면 숨기지 않고 "폭이 모자람: <나라>의 동서 70%"처럼 적은 것만 받아들인다. 수는 잰 것과 같아야 한다
                    owned = g.get("data-land") or g.get("data-nation") or ""
                    short = [float(n) for e in root.iter() if _tag(e) == "text" for t in ["".join(e.itertext())] if owned and t.startswith(f"폭이 모자람: {owned}") for n in re.findall(rf"{word} (\d+)%", t)]
                    if got < least and any(abs(n - 100 * got / (hi * li)) <= 4 for n in short):
                        continue
                    if not least <= got <= hi * li * 1.06:
                        out.append(f"{name}: {word} {li:.0f}리인데 그린 땅은 {got:.0f}km다({got / li:.2f}km가 1리)")

    def walk(e: ET.Element, clipped: bool) -> None:
        for c in e:
            t = _tag(c)
            if t in ("defs", "style"):
                continue
            m = re.match(r"url\(#(.+)\)", c.get("clip-path", ""))
            now = clipped or bool(m and clips.get(m[1]) == land and land)
            if c.get("data-kind"):
                if m and not now:
                    c.attrib.pop("clip-path")
                group(c, now)
            elif t in DRAWN:
                s = "".join(c.itertext()).strip()
                out.append(f"근거 표시가 없는 것을 그렸다: {t} {s[:20]}")
            else:
                walk(c, now)

    walk(root, False)
    nations = sorted({g.get("data-nation") for g in root.iter() if g.get("data-nation")})

    def nation(who: str | None) -> None:
        """한 나라의 땅과 점을 본다. 나라를 적지 않은 지도는 통째로 한 나라로 본다."""
        mine = lambda g: who is None or g.get("data-nation") == who
        spots = {k: [(q, next((z.strip() for z in g.itertext() if z.strip()), "")[:12]) for g in root.iter() if g.get("data-role") == k and mine(g) for q in _points(g)] for k in ("held", "raid", "rival")}
        # 자리의 흔들림(45km와 칸의 크기 10km)까지는 받아들인다. 그보다 어긋나면 설명의 "안 맞은 것"에 이름이 있어야 한다
        near = lambda q, cs: any(math.dist((vx + i * 10 + 5, vy + j * 10 + 5), q) <= 55 for i, j in cs)
        misses = " ".join(m for m in re.findall(r"안 맞은 것: ([^\n]*)", "\n".join("".join(e.itertext()) for e in root.iter() if _tag(e) == "text")))
        # 싸운 상대의 고을이 땅 안에 들면 "겹친 곳"에 해를 적는다
        misses += " ".join(m for m in re.findall(r"겹친 곳: ([^\n]*)", "\n".join("".join(e.itertext()) for e in root.iter() if _tag(e) == "text")) if re.search(r"\d{3}년", m) and "땅일 수 있음" in m)
        told = lambda n: len(n) > 1 and re.sub(r"[ ①②(].*|성$", "", n)[:3] in misses
        own: set[tuple[int, int]] = set()
        base_cells: set[tuple[int, int]] = set()
        for g in root.iter():
            if g.get("data-role") == "base" and mine(g) and not _named(g):
                four = _numbers(g.get("data-box", "")) if new else []
                o, li = _opts(g.get("data-size", "")), 0.32 if y1 <= 342 else 0.355
                if len(four) == 4 and {"ew", "ns"} <= set(o):  # 네모를 감싸는 좌표로 적은 것. 기운 만큼 넓어진 폭을 견준다
                    ew, ns = float(o["ew"]), float(o["ns"])
                    want = _around(ew * li, ns * li, ((four[0] + four[2]) / 2, (four[1] + four[3]) / 2))
                    drawn = (four[2] - four[0], four[3] - four[1])
                    if any(abs(p - q) > 0.04 * q + 2 for p, q in zip(drawn, want)):
                        out.append(f"바탕의 땅이 원문의 크기가 아니다. {ew:.0f}리와 {ns:.0f}리는 1리 {li}km로 {want[0]:.0f}×{want[1]:.0f}km인데 data-box는 {drawn[0]:.0f}×{drawn[1]:.0f}km다")
                elif g.get("data-read") == "area":
                    # 1리는 크기를 적은 글의 때를 따른다. 3세기의 크기를 뒤의 지도에 이어 쓰면 3세기의 1리다
                    ends = [b for i in g.get("data-src", "").split(",") if "크기" in data.passages.get(i.strip(), {}).get("종류", ()) for _, b in data.passages[i.strip()]["해"]]
                    li = 0.32 if ends and max(ends) <= 342 else 0.355
                    if "km" in o and any(abs(float(z) - li) > 0.001 for z in o["km"].split(",")):
                        out.append(f"넓이로 읽은 땅의 1리가 {li}km가 아니다")
                elif not g.get("data-size"):
                    out.append("바탕의 땅에 원문의 크기(data-size)가 없다")
                else:
                    drawn = [float(z) for z in g.get("data-box", "0,0").split(",")]
                    if any(abs(a - float(o[k]) * li) > 2 for a, k in zip(drawn, ("ew", "ns"))):
                        out.append(f"바탕의 땅이 원문의 크기가 아니다. {o['ew']}리와 {o['ns']}리는 1리 {li}km로 {float(o['ew']) * li:.0f}×{float(o['ns']) * li:.0f}km다")
                base_cells |= painted([e for e in g.iter() if _tag(e) == "path" and e.get("fill") not in (None, "none")], 10, box)
        if base_cells:  # 바탕의 땅은 하나로 이어져 있어야 한다(섬처럼 작은 조각은 뺀다)
            parts = _parts(base_cells)
            if sum(n >= 15 for n in parts) > 1:
                out.append("바탕의 땅이 여러 조각으로 끊겨 있다")
        if (spots["held"] or spots["raid"]) and not base_cells:
            out.append("원문의 동서와 남북의 크기를 바탕으로 깔지 않았다")
        for g in root.iter():
            if g.get("data-kind") not in ("record", "guess") or not mine(g) or _named(g):
                continue
            shapes = [e for e in g.iter() if _tag(e) == "path" and e.get("fill") not in (None, "none")]
            if not shapes or g.get("data-role") in ("neighbor", "compare"):
                continue
            cells = painted(shapes, 10, box)
            inside = lambda q: (int((q[0] - vx) / 10), int((q[1] - vy) / 10)) in cells
            own |= cells
            if g.get("data-role") == "base":
                for q, n in spots["held"]:
                    if not near(q, cells) and not told(n):
                        out.append(f"차지한 곳인 {n}이(가) 바탕의 땅에 들지 않는데, '안 맞은 것'에 적지 않았다")
            elif base_cells and not any((i + a, j + b) in base_cells for i, j in cells for a in (-1, 0, 1) for b in (-1, 0, 1)):
                out.append("더한 땅이 바탕의 땅과 이어지지 않는다")
            if g.get("data-role") == "reach":
                if not spots["raid"] or not any(math.dist((vx + i * 10, vy + j * 10), q) < 130 for q, _ in spots["raid"] for i, j in cells):
                    out.append("친 곳과 떨어진 땅을 맞닿은 땅으로 칠했다")
            elif g.get("data-role") not in ("base", "added") and not any(inside(q) for q, _ in spots["held"]):
                out.append("차지한 곳을 품지 않은 땅을 칠했다")
            for k, word in (("raid", "친 곳"), ("rival", "다른 나라의 것")):
                for q, n in spots[k]:
                    if inside(q) and not near(q, ground - cells) and not told(n):
                        out.append(f"{word}인 {n}을(를) 차지한 땅으로 칠했다")
        for q, n in spots["raid"]:
            if not told(n) and not any(math.dist((vx + i * 10, vy + j * 10), q) < 130 for i, j in own):
                out.append(f"친 곳인 {n}의 옆에 이어진 땅이 없다. 건너뛰고 칠 수 없다")

    for who in nations or [None]:
        nation(who)
    if nations:
        for g in root.iter():
            if g.get("data-role") in ("base", "held", "raid", "rival") and not g.get("data-nation"):
                out.append(f"여러 나라를 놓은 지도인데 어느 나라의 것인지(data-nation) 없다: {''.join(g.itertext())[:16]}")
    # 땅과 땅이 겹친 곳. 나라를 적지 않은 땅은 그 땅에 적힌 나라 이름으로 안다
    lands: dict[str, set] = {}
    pale: dict[str, bool] = {}
    for g in root.iter():
        if g.get("data-role") not in ("base", "neighbor") or _named(g):
            continue
        shapes = [e for e in g.iter() if _tag(e) == "path" and e.get("fill") not in (None, "none")]
        m = NATION.search("".join(g.itertext()))
        who = g.get("data-nation") or g.get("data-land") or (m[0] if m else "이름 없는 나라")
        lands.setdefault(who, set()).update(painted(shapes, 10, box) & ground)
        pale[who] = pale.get(who, True) and all(float(e.get("opacity") or 1) <= 0.7 for e in shapes)
    notes = [m for e in root.iter() if _tag(e) == "text" for m in re.findall(r"^겹친 곳: (.*)", "".join(e.itertext()))]
    for a in lands:
        for b in lands:
            both = lands[a] & lands[b]
            if a < b and len(both) > 0.01 * min(len(lands[a]), len(lands[b])):
                if not any(a in n and b in n and re.search(r"\d{3}|세기|진나라 때", n) and re.search(r"다툰 땅|주인이 바뀐 땅|싸운 기록은 찾지 못함", n) for n in notes):
                    out.append(f"{a}와 {b}의 땅이 겹치는데 '겹친 곳'에 해와 까닭을 적지 않았다")
                out += [f"{n}의 땅을 불투명하게 칠해 아래 땅이 가려진다" for n in (a, b) if not pale[n]]
    for c in root.iter():
        if c.get("data-kind") in ("city",) and NATION.search("".join(c.itertext())):
            out.append("도시로 나라 이름을 적었다")
    return list(dict.fromkeys(out))


def embedded(topics: Path = ROOT / "topics") -> list[Path]:
    """쟁점 문서가 싣는 지도."""
    names = {n for p in topics.glob("*.md") for n in re.findall(r"!\[[^\]]*\]\(([^)#]+\.svg)\)", p.read_text(encoding="utf-8"))}
    return [topics / n for n in sorted(names)]


def main(argv: list[str]) -> int:
    data, fail = Data(), 0
    files = [Path(a) for a in argv] or embedded()
    old = [] if argv else [p for p in files if p.name in UNMARKED]
    files = [p for p in files if p not in old]
    for p in files:
        bad = check(p.read_text(encoding="utf-8"), data)
        fail += bool(bad)
        print(f"{'떨어짐' if bad else '통과'} {p.name}")
        for b in bad:
            print("   -", b)
    print(f"본 지도 {len(files)}장, 통과 {len(files) - fail}장. 근거 표시를 달기 전에 만들어 보지 않은 지도 {len(old)}장")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
