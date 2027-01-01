"""땅 덩이의 자료(data/eras.json)가 기록을 그 기록의 해에만 쓰는지 본다.

나라의 영역은 가변이다. 단위는 나라가 아니라 땅 덩이이고, 덩이마다 얻은 해와 잃은 해와 조건을 적는다.
조건은 data/conditions.json에 이름으로 모아 두고 덩이와 시험은 그 이름만 쓴다. 다음을 떨어뜨린다.
  - 조건의 목록: 이름이 겹치거나, 원문이 data/passages.jsonl에 없거나, 해가 원문의 해를 벗어난 것.
    "말"에 "북쪽은 낙랑"처럼 이웃의 방향을 적었는데 원문에 그 방향의 글자나 이름이 없는 것
  - 목록에 없는 조건을 쓴 땅이나 시험
  - 자기 해보다 앞의 때에 건 조건. 조건의 처음 해가 그 때의 끝 해보다 뒤이거나, 그 때의 처음 해보다 60년 넘게 뒤인 것이다.
    한 덩이는 모든 때에 같은 땅이므로, 덩이의 조건은 덩이가 나오는 때 모두에 건 것으로 본다. 뒤의 기록으로 새로 아는 땅은 따로 한 덩이로 둔다
  - 얻음의 원문이 없거나 목록에 없는 땅, 얻은 해보다 앞의 때에 나온 땅
  - 다음 때부터 사라졌는데 잃음의 원문이 없거나, 잃은 해가 그 다음 때의 끝보다 뒤인 땅. 사라졌다가 다시 나온 땅은 따로 한 덩이로 둔다
  - "짙음"에 든 때 가운데, 겹치는 조건이 하나도 없거나 땅의 "때"에 없는 것
  - 때의 "나라"나 "크기_없음"에 있는데 땅에도 "자리를_모름"에도 없는 나라
  - 시험의 자리마다 댄 조건이 서로 다르거나, 묶음의 "조건"과 다르거나, 대지 않고 비워 둔 것
  - 다른 때의 크기를 쓰고 "빌린_크기"를 적지 않은 것, 크기가 없는데 "크기_없음"에 적지 않은 나라, 0보다 큰 수가 아닌 1리_km
  - "사방"이 있으면, 그 원문에 방향의 글자나 이웃의 이름이 없는 것
  - 나라를 한 지역에 놓고 여러 때를 묶어 푼 "갈래"가 남아 있는 것
그린 땅의 모양이 조건에 정말 맞는지, 원문을 옳게 읽었는지는 보지 못한다. 조건을 적지 않은 땅은 거슬러 걸었는지 알 수 없어, 떨어뜨리지 않고 이름을 보여 준다.

사용: python src/check_eras.py
"""
from __future__ import annotations

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import check_maps as M  # noqa: E402

SIDE = {"북": "北", "동북": "東北", "동": "東", "동남": "東南", "남": "南", "서남": "西南", "서": "西", "서북": "西北"}
NAME = {"고구려": r"高句|高麗|髙麗|句驪|句麗", "백제": "百濟", "신라": "新羅", "발해": "渤海",
        "부여": "夫餘|扶餘", "삼한": "韓", "마한": "馬韓", "진한": "辰韓", "변한": "弁韓|弁辰|卞韓", "낙랑": "樂浪", "대방": "帶方",
        "현도": "玄菟", "예": "濊|穢|薉", "옥저": "沃沮", "왜": "倭"}
LATE = 60  # 때의 처음 해보다 이만큼 넘게 뒤의 기록은 그 때의 것으로 쓰지 않는다


def _span(v) -> tuple[int, int]:
    """해. 숫자 하나나 [처음, 끝]."""
    return (v, v) if isinstance(v, int) else (v[0], v[-1])


def _meets(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] <= b[1] and a[1] >= b[0]


def _conditions(conditions: list[dict], passages: dict) -> list[str]:
    out, seen = [], set()
    for c in conditions:
        n, p = c["이름"], passages.get(c.get("원문"))
        if n in seen:
            out.append(f"조건 '{n}': 같은 이름이 둘이다")
        seen.add(n)
        if not p:
            out.append(f"조건 '{n}': 원문 {c.get('원문', '번호')}이(가) 목록에 없다")
            continue
        (a, b), (y0, y1) = _span(c["해"]), (min(y[0] for y in p["해"]), max(y[-1] for y in p["해"]))
        if a < y0 or b > y1:
            out.append(f"조건 '{n}': 해 {a}~{b}년이 원문 {c['원문']}의 해 {y0}~{y1}년을 벗어난다")
        for side, who in re.findall(rf"({'|'.join(sorted(SIDE, key=len, reverse=True))})쪽(?:은|이|으로) ({'|'.join(NAME)})", c.get("말", "")):
            if SIDE[side] not in p["글"] or not re.search(NAME[who], p["글"]):
                out.append(f"조건 '{n}': \"{side}쪽은 {who}\"의 방향이나 이름이 {c['원문']}에 없다")
    return out


def _applied(head: str, names: list[str], when: list[tuple[str, tuple[int, int]]], known: dict) -> list[str]:
    """조건이 목록에 있는지, 자기 해보다 앞의 때에 걸리지 않았는지."""
    out = []
    for n in names:
        if n not in known:
            out.append(f"{head}: 조건 '{n}'이(가) data/conditions.json에 없다")
            continue
        first = _span(known[n]["해"])[0]
        out += [f"{head}: {first}년의 조건 '{n}'을(를) 앞의 때 {key}({a}~{b}년)에 걸었다" for key, (a, b) in when if first > b or first > a + LATE]
    return out


def _land(land: dict, order: list[str], when: dict, known: dict, passages: dict) -> list[str]:
    """땅 덩이 하나."""
    head, out = f"땅 {land.get('나라', '나라 없음')} '{land.get('이름', '이름 없음')}'", []
    keys = land.get("때") or []
    out += [f"{head}: 때 {k}이(가) 때의 목록에 없다" for k in keys if k not in when]
    if not keys:
        out.append(f"{head}: 나오는 때가 없다")
    out += _applied(head, land.get("조건") or [], [(k, when[k]) for k in order if k in keys], known)

    got = land.get("얻음") or {}
    if not got.get("원문") or "해" not in got:
        out.append(f"{head}: 얻음의 해나 원문이 없다")
    elif got["원문"] not in passages:
        out.append(f"{head}: 얻음의 원문 {got['원문']}이(가) 목록에 없다")
    if "해" in got:
        out += [f"{head}: 얻은 해({_span(got['해'])[0]}년)보다 앞의 때 {k}에 나온다" for k in order if k in keys and when[k][1] < _span(got["해"])[0]]

    lost = land.get("잃음") or {}
    if lost.get("원문") and lost["원문"] not in passages:
        out.append(f"{head}: 잃음의 원문 {lost['원문']}이(가) 목록에 없다")
    shown = [k in keys for k in order]
    for i, k in enumerate(order[1:], 1):
        if shown[i - 1] and not shown[i]:
            if not lost.get("원문") or "해" not in lost:
                out.append(f"{head}: {k}부터 사라졌는데 잃음의 해나 원문이 없다")
            elif _span(lost["해"])[0] > when[k][1]:
                out.append(f"{head}: {k}부터 사라졌는데 잃은 해({_span(lost['해'])[0]}년)가 그 뒤다")
        elif shown[i] and not shown[i - 1] and any(shown[:i]):
            out.append(f"{head}: 사라졌다가 {k}에 다시 나온다. 다시 얻은 땅은 따로 한 덩이로 둔다")

    for k in land.get("짙음") or []:
        if k not in keys:
            out.append(f"{head}: 짙음의 {k}이(가) 땅의 때에 없다")
        elif k in when and not any(_meets(_span(known[n]["해"]), when[k]) for n in land.get("조건") or [] if n in known):
            out.append(f"{head}: {k}의 글이 하나도 없는데 짙음에 들었다")
    return out


def _sizes(key: str, e: dict, passages: dict) -> list[str]:
    """크기와 사방의 원문."""
    out, none = [], e.get("크기_없음", [])
    li = e.get("1리_km", 0.355)
    if isinstance(li, bool) or not isinstance(li, (int, float)) or li <= 0:
        out.append(f"{key}: 1리_km가 0보다 큰 수가 아니다({li})")
    for n, v in e.get("나라", {}).items():
        if not v.get("크기"):
            if n not in none:
                out.append(f"{key} {n}: 크기도 없고 '크기_없음'에도 없다")
            continue
        p = passages.get(v.get("크기_원문"))
        if not p:
            out.append(f"{key} {n}: 크기의 원문 {v.get('크기_원문', '번호')}이(가) 목록에 없다")
        elif not any(_meets(_span(y), _span(e["해"])) for y in p["해"]) and not v.get("빌린_크기"):
            out.append(f"{key} {n}: 다른 때의 크기를 쓰고 그렇다고 적지 않았다")
    for s in e.get("사방", []):
        p, told = passages.get(s["원문"]), f"{s['갑']}의 {s['쪽']}쪽이 {s['을']}라는"
        if s["쪽"] not in SIDE or s["을"] not in NAME:
            out.append(f"{key}: {told} 글을 볼 수 없다. 방향(SIDE)이나 이름의 한자(NAME)를 src/check_eras.py에 넣는다")
        elif not p or SIDE[s["쪽"]] not in p["글"] or not re.search(NAME[s["을"]], p["글"]):
            out.append(f"{key}: {told} 말이 {s['원문']}에 없다")
    return out


def _tests(tests: dict, when: dict, known: dict) -> list[str]:
    """여러 자리에 같은 조건을 대었는지."""
    out = []
    for name, t in tests.items():
        head, want = f"시험 '{name}'", set(t.get("조건") or [])
        if t.get("때") not in when:
            out.append(f"{head}: 때 {t.get('때', '')}이(가) 때의 목록에 없다")
        if not want or not t.get("자리"):
            out.append(f"{head}: 조건이나 자리가 없다")
        out += _applied(head, t.get("조건") or [], [(k, when[k]) for k in [t.get("때")] if k in when], known)
        for place, got in (t.get("자리") or {}).items():
            if odd := sorted(want ^ set(got)):
                out.append(f"{head}: {place}에 댄 조건이 묶음의 조건과 다르다({', '.join(odd)})")
            if empty := sorted(n for n, v in got.items() if v is None):
                out.append(f"{head}: {place}에 대지 않고 비워 둔 조건이 있다({', '.join(empty)})")
    return out


def check(eras: dict, conditions: list[dict], passages: dict) -> list[str]:
    if "땅" not in eras or "때" not in eras:
        return ["data/eras.json이 땅 덩이의 꼴이 아니다('때'나 '땅'이 없다)"]
    known = {c["이름"]: c for c in conditions}
    when = {k: _span(e["해"]) for k, e in eras["때"].items()}
    order = sorted(when, key=when.get)
    out = _conditions(conditions, passages)
    for land in eras["땅"]:
        out += _land(land, order, when, known, passages)
    for key, e in eras["때"].items():
        out += _sizes(key, e, passages)
        placed = {z.get("나라") for z in eras["땅"] if key in (z.get("때") or [])} | set(eras.get("자리를_모름", {}).get(key, []))
        out += [f"{key} {n}: 땅에도 '자리를_모름'에도 없다" for n in dict.fromkeys([*e.get("나라", {}), *e.get("크기_없음", [])]) if n not in placed]
    out += _tests(eras.get("시험", {}), when, known)
    if eras.get("갈래"):
        out.append(f"나라를 한 지역에 놓고 여러 때를 묶은 갈래가 남아 있다({', '.join(eras['갈래'])})")
    return out


def main() -> int:
    eras, conditions = (json.loads((ROOT / "data" / n).read_text(encoding="utf-8")) for n in ("eras.json", "conditions.json"))
    found = check(eras, conditions, M.Data().passages)
    print("\n".join(found) if found else "땅 덩이마다 기록을 그 기록의 해에만 썼습니다.")
    if blind := [f"{z.get('나라')} '{z.get('이름')}'" for z in eras.get("땅", []) if not z.get("조건")]:
        print(f"조건을 적지 않아 거슬러 걸었는지 보지 못한 땅 {len(blind)}: {', '.join(blind)}")
    print(f"때 {len(eras.get('때', {}))}, 땅 {len(eras.get('땅', []))}, 조건 {len(conditions)}, 시험 {len(eras.get('시험', {}))}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
