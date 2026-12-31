"""계산에 넣은 자리(data/anchors.json)를 근거와 함께 꺼낸다.

풀이 프로그램은 get(이름)으로만 자리를 꺼낸다. 목록에 없는 이름이면 멈춘다.
목록에서 다음이 하나라도 있으면 읽지 않고 멈춘다.
  - 갈래가 다섯(KINDS) 밖인 자리
  - 근거를 적지 않은 자리
  - 좌표가 없거나 수가 아닌 자리
  - 이름이 없거나 겹치는 자리
근거를 적었는지만 본다. 그 근거가 통설의 자리인지는 목록을 읽어 확인한다.

사용: python src/anchors.py
"""
from __future__ import annotations

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
KINDS = ("거리로 구함", "새긴 글이 나온 곳", "풀이의 결과", "사용자가 정한 기준", "지금 자리에 고정한 곳")


def _number(v: object, most: float) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and -most <= v <= most


def load(path: str | Path = "data/anchors.json") -> dict[str, dict]:
    """자리를 이름으로 찾는 사전. 잘못된 자리는 모두 모아 ValueError로 알린다."""
    items = json.loads((ROOT / path).read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError(f"{path}: 자리의 목록이 아니다")
    out: dict[str, dict] = {}
    bad = []
    for k, a in enumerate(items, 1):
        if not isinstance(a, dict):
            bad.append(f"{path} {k}번째: 자리의 꼴이 아니다")
            continue
        name = str(a.get("이름") or "").strip()
        head = f"{path} {k}번째 {name or '이름 없음'}"
        if not name:
            bad.append(f"{head}: 이름이 없다")
        elif name in out:
            bad.append(f"{head}: 이름이 겹친다")
        if a.get("갈래") not in KINDS:
            bad.append(f"{head}: 갈래 '{a.get('갈래') or ''}'이(가) 다섯 갈래에 없다")
        if not str(a.get("근거") or "").strip():
            bad.append(f"{head}: 근거를 적지 않았다")
        if not _number(a.get("북위"), 90) or not _number(a.get("동경"), 180):
            bad.append(f"{head}: 좌표(북위, 동경)가 없거나 수가 아니다")
        out[name] = a
    if bad:
        raise ValueError("\n".join(bad))
    return out


def get(name: str, path: str | Path = "data/anchors.json") -> dict:
    """근거를 적은 자리 하나. 목록에 없으면 KeyError로 멈춘다."""
    found = load(path)
    if name not in found:
        raise KeyError(f"{path}에 '{name}'이(가) 없다. 근거를 적어 넣기 전에는 계산에 쓸 수 없다")
    return found[name]


def main() -> int:
    try:
        found = load()
    except (OSError, ValueError) as err:
        print(f"data/anchors.json을 쓸 수 없다\n{err}")
        return 1
    for k in KINDS:
        print(f"{k} {sum(a['갈래'] == k for a in found.values())}")
    print(f"모두 {len(found)}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
