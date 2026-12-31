"""시대마다 모든 나라를 한 판에 놓은 자리(data/eras.json)가 원문의 크기와 사방을 지키는지 본다.

한 나라나 한 글만 보고 자리를 정하지 않게 하는 검사다. 다음을 떨어뜨린다.
  - 크기를 적은 글의 사방이 놓은 자리에서 맞지 않는 것
  - 사방의 원문에 그 방향이나 그 이웃의 이름이 없는 것
  - 다른 때의 크기를 쓰고 그렇다고 적지 않은 것
  - 잃거나 옮겼다는 글 없이 앞의 땅과 이어지지 않는 것(이어짐을 지켰다고 적은 갈래만)
  - 크기의 기록이 없는데 "크기_없음"에 적지 않은 나라
1리는 때마다 적은 "1리_km"로 잰다. 없으면 자료 맨 위의 값, 그것도 없으면 0.355km다.

때에 "1리_km"나 "닻"이 있거나 갈래에 "채움"이 있으면 새 꼴의 자료로 보고 다음도 떨어뜨린다.
  - 보기에 놓은 나라에 채움(뭍, 동서, 남북)이 없거나, 0~100의 정수가 아닌 것
  - 때에 닻의 목록이 없거나, 닻의 이름이 data/anchors.json에 없는 것
  - "크기_없음"에 적은 나라를 보기에 놓은 것

사용: python src/check_eras.py
"""
from __future__ import annotations

from pathlib import Path
import json
import math
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import anchors as A  # noqa: E402
import check_maps as M  # noqa: E402

SIDE = {"북": (0, "北"), "동북": (45, "東北"), "동": (90, "東"), "동남": (135, "東南"), "남": (180, "南"), "서남": (225, "西南"), "서": (270, "西"), "서북": (315, "西北")}
NAME = {"고구려": r"高句|高麗|髙麗|句驪|句麗", "백제": "百濟", "신라": "新羅", "발해": "渤海",
        "부여": "夫餘|扶餘", "삼한": "韓", "마한": "馬韓", "진한": "辰韓", "변한": "弁韓|弁辰|卞韓", "낙랑": "樂浪", "대방": "帶方",
        "현도": "玄菟", "예": "濊|穢|薉", "옥저": "沃沮", "왜": "倭"}
FILL = ("뭍", "동서", "남북")
WIDE, TOUCH, KEEP = 50, 130, 0.70  # 방향은 50도, 맞닿음은 130km까지. 앞의 땅과는 작은 쪽의 7할 넘게(풀 때는 4분의 3) 겹쳐야 한다
CHANGED = 0.45  # 잃었거나 바뀐 기록이 있는 사이(풀 때는 절반)


def _box(p: list[float], size: list[int], li: float) -> tuple[float, float, float, float]:
    x, y = M.project(*p)
    return x, y, size[0] * li, size[1] * li


def _gap(a: tuple, b: tuple) -> float:
    dx, dy = abs(a[0] - b[0]) - (a[2] + b[2]) / 2, abs(a[1] - b[1]) - (a[3] + b[3]) / 2
    return math.hypot(max(dx, 0), max(dy, 0)) if max(dx, dy) > 0 else max(dx, dy)


def _share(a: tuple, b: tuple) -> float:
    dx = min((a[2] + b[2]) / 2 - abs(a[0] - b[0]), a[2], b[2])
    dy = min((a[3] + b[3]) / 2 - abs(a[1] - b[1]), a[3], b[3])
    return max(dx, 0) * max(dy, 0) / min(a[2] * a[3], b[2] * b[3])


def fresh(eras: dict) -> bool:
    """닻과 채움을 적는 새 꼴의 자료인지."""
    return any("1리_km" in e or "닻" in e for e in eras["때"].values()) or any("채움" in v for v in eras["갈래"].values())


def _new(eras: dict, anchors: dict) -> list[str]:
    """새 꼴의 자료에만 거는 규칙."""
    out = []
    for key, e in eras["때"].items():
        li = e.get("1리_km", 0.355)
        if isinstance(li, bool) or not isinstance(li, (int, float)) or li <= 0:
            out.append(f"{key}: 1리_km가 0보다 큰 수가 아니다({li})")
        if not isinstance(e.get("닻"), list):
            out.append(f"{key}: 계산에 넣은 자리의 목록(닻)이 없다")
            continue
        out += [f"{key}: 닻 {a}이(가) data/anchors.json에 없다" for a in e["닻"] if a not in anchors]
    for b, v in eras["갈래"].items():
        for key, places in v["보기"].items():
            for n in places:
                if n in eras["때"][key].get("크기_없음", []):
                    out.append(f"갈래 {b} {key}: 크기의 기록이 없는 {n}을(를) 보기에 놓았다")
                part = v.get("채움", {}).get(key, {}).get(n)
                if not part:
                    out.append(f"갈래 {b} {key}: {n}의 채움이 없다")
                    continue
                for k in FILL:
                    if type(part.get(k)) is not int or not 0 <= part[k] <= 100:
                        out.append(f"갈래 {b} {key}: {n}의 채움에서 {k}이(가) 0~100의 정수가 아니다({part.get(k, '없음')})")
    return out


def _unsized(eras: dict) -> list[str]:
    """크기도 없고 크기가 없다고 적지도 않은 나라. 사방에만 나온 이름은 새 꼴에서만 보고, 닻으로 놓은 자리여도 된다."""
    out = []
    for key, e in eras["때"].items():
        told = set(e.get("크기_없음", [])) | {n for n, v in e["나라"].items() if v.get("크기")}
        spots = {z for a in e.get("닻") or [] for z in (a, a.split("(")[0])}
        where = {n: "나라" for n in e["나라"]}
        where.update({n: f"갈래 {b}의 보기" for b, v in eras["갈래"].items() for n in v["보기"].get(key, {})})
        if fresh(eras):
            where.update({n: "사방" for s in e["사방"] for n in (s["갑"], s["을"]) if n not in where and n not in spots})
        out += [f"{key} {n}: {w}에 있는데 크기도 없고 '크기_없음'에도 없다" for n, w in where.items() if n not in told]
    return out


def check(eras: dict, passages: dict, anchors: dict | None = None) -> list[str]:
    out = _unsized(eras)
    if fresh(eras):
        new = _new(eras, anchors or {})
        out += new
        if any("1리_km" in z for z in new):
            return out  # 1리를 모르면 잴 수 없다
    size = {key: {n: v["크기"] for n, v in e["나라"].items() if v.get("크기")} for key, e in eras["때"].items()}
    for key, e in eras["때"].items():
        for n, v in e["나라"].items():
            if n not in size[key]:
                continue
            p = passages.get(v.get("크기_원문"))
            if not p:
                out.append(f"{key} {n}: 크기의 원문 {v.get('크기_원문', '번호')}이(가) 목록에 없다")
            elif not any(y[0] <= e["해"][1] and y[1] >= e["해"][0] for y in p["해"]) and not v.get("빌린_크기"):
                out.append(f"{key} {n}: 다른 때의 크기를 쓰고 그렇다고 적지 않았다")
        for s in e["사방"]:
            p = passages.get(s["원문"])
            if s["쪽"] not in SIDE or s["을"] not in NAME:
                out.append(f"{key}: {s['갑']}의 {s['쪽']}쪽이 {s['을']}라는 글을 볼 수 없다. 방향(SIDE)이나 이름의 한자(NAME)를 src/check_eras.py에 넣는다")
            elif not p or SIDE[s["쪽"]][1] not in p["글"] or not re.search(NAME[s["을"]], p["글"]):
                out.append(f"{key}: {s['갑']}의 {s['쪽']}쪽이 {s['을']}라는 말이 {s['원문']}에 없다")
    for b, v in eras["갈래"].items():
        for key, places in v["보기"].items():
            e = eras["때"][key]
            box = {n: _box(p, size[key][n], M.li_of(eras, key)) for n, p in places.items() if n in size[key]}
            for s in e["사방"]:
                a, c = box.get(s["갑"]), box.get(s["을"])
                if not a or not c or s["쪽"] not in SIDE:
                    continue
                turn = abs((math.degrees(math.atan2(c[0] - a[0], -(c[1] - a[1]))) - SIDE[s["쪽"]][0] + 180) % 360 - 180)
                inside = abs(c[0] - a[0]) <= a[2] / 2 and abs(c[1] - a[1]) <= a[3] / 2
                if turn > WIDE + 1 or (inside and not v["감쌈"]) or (s["닿음"] and _gap(a, c) > TOUCH + 1):
                    out.append(f"갈래 {b} {key}: {s['갑']}의 {s['쪽']}쪽이 {s['을']}라는 글({s['원문']})과 맞지 않는다")
        if v["이어짐"]:
            keys = [k for k in eras["때"] if k in v["보기"]]
            for k1, k2 in zip(keys, keys[1:]):
                for n in set(v["보기"][k1]) & set(v["보기"][k2]):
                    if n not in size[k1] or n not in size[k2]:
                        continue
                    a, c = (_box(v["보기"][k][n], size[k][n], M.li_of(eras, k)) for k in (k1, k2))
                    # 잃었거나 바뀌었다는 원문이 있는 사이는 절반쯤만 이어져도 된다(때의 "바뀜"에 나라와 원문 번호를 적는다)
                    changed = eras["때"][k2].get("바뀜", {}).get(n)
                    if _share(a, c) < (CHANGED if changed else KEEP):
                        out.append(f"갈래 {b}: {n}의 땅이 {k1}과 {k2} 사이에 이어지지 않는다")
    return out


def main() -> int:
    eras = json.loads((ROOT / "data/eras.json").read_text(encoding="utf-8"))
    found, anchors = [], {}
    if fresh(eras):
        try:
            anchors = A.load()
        except (OSError, ValueError) as err:
            found.append(f"data/anchors.json을 쓸 수 없다: {err}")
    found += check(eras, M.Data().passages, anchors)
    print("\n".join(found) if found else "시대마다 놓은 자리가 원문의 크기와 사방을 지킵니다.")
    print(f"때 {len(eras['때'])}, 갈래 {len(eras['갈래'])}, 지킨 사방 {sum(len(e['사방']) for e in eras['때'].values())}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
