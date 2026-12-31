"""시대마다 모든 나라를 한 판에 놓은 자리(data/eras.json)가 원문의 크기와 사방을 지키는지 본다.

한 나라나 한 글만 보고 자리를 정하지 않게 하는 검사다. 다음을 떨어뜨린다.
  - 크기를 적은 글의 사방이 놓은 자리에서 맞지 않는 것
  - 사방의 원문에 그 방향이나 그 이웃의 이름이 없는 것
  - 다른 때의 크기를 쓰고 그렇다고 적지 않은 것
  - 잃거나 옮겼다는 글 없이 앞의 땅과 이어지지 않는 것(이어짐을 지켰다고 적은 갈래만)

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
import check_maps as M  # noqa: E402

SIDE = {"북": (0, "北"), "동북": (45, "東北"), "동": (90, "東"), "남": (180, "南"), "서": (270, "西")}
NAME = {"고구려": r"高句|高麗|髙麗|句驪|句麗", "백제": "百濟", "신라": "新羅", "발해": "渤海"}
WIDE, TOUCH, KEEP = 50, 130, 0.70  # 방향은 50도, 맞닿음은 130km까지. 앞의 땅과는 작은 쪽의 7할 넘게(풀 때는 4분의 3) 겹쳐야 한다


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


def check(eras: dict, passages: dict) -> list[str]:
    out, li = [], eras["1리_km"]
    for key, e in eras["때"].items():
        for n, v in e["나라"].items():
            p = passages.get(v["크기_원문"])
            if not p:
                out.append(f"{key} {n}: 크기의 원문 {v['크기_원문']}이(가) 목록에 없다")
            elif not any(y[0] <= e["해"][1] and y[1] >= e["해"][0] for y in p["해"]) and not v.get("빌린_크기"):
                out.append(f"{key} {n}: 다른 때의 크기를 쓰고 그렇다고 적지 않았다")
        for s in e["사방"]:
            p = passages.get(s["원문"])
            if not p or SIDE[s["쪽"]][1] not in p["글"] or not re.search(NAME[s["을"]], p["글"]):
                out.append(f"{key}: {s['갑']}의 {s['쪽']}쪽이 {s['을']}라는 말이 {s['원문']}에 없다")
    for b, v in eras["갈래"].items():
        for key, places in v["보기"].items():
            e = eras["때"][key]
            box = {n: _box(p, e["나라"][n]["크기"], li) for n, p in places.items()}
            for s in e["사방"]:
                a, c = box.get(s["갑"]), box.get(s["을"])
                if not a or not c:
                    continue
                turn = abs((math.degrees(math.atan2(c[0] - a[0], -(c[1] - a[1]))) - SIDE[s["쪽"]][0] + 180) % 360 - 180)
                inside = abs(c[0] - a[0]) <= a[2] / 2 and abs(c[1] - a[1]) <= a[3] / 2
                if turn > WIDE + 1 or (inside and not v["감쌈"]) or (s["닿음"] and _gap(a, c) > TOUCH + 1):
                    out.append(f"갈래 {b} {key}: {s['갑']}의 {s['쪽']}쪽이 {s['을']}라는 글({s['원문']})과 맞지 않는다")
        if v["이어짐"]:
            keys = [k for k in eras["때"] if k in v["보기"]]
            for k1, k2 in zip(keys, keys[1:]):
                for n in set(v["보기"][k1]) & set(v["보기"][k2]):
                    a, c = (_box(v["보기"][k][n], eras["때"][k]["나라"][n]["크기"], li) for k in (k1, k2))
                    if _share(a, c) < KEEP:
                        out.append(f"갈래 {b}: {n}의 땅이 {k1}과 {k2} 사이에 이어지지 않는다")
    return out


def main() -> int:
    eras = json.loads((ROOT / "data/eras.json").read_text(encoding="utf-8"))
    found = check(eras, M.Data().passages)
    print("\n".join(found) if found else "시대마다 놓은 자리가 원문의 크기와 사방을 지킵니다.")
    print(f"때 {len(eras['때'])}, 갈래 {len(eras['갈래'])}, 지킨 사방 {sum(len(e['사방']) for e in eras['때'].values())}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
