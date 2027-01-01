"""나라와 때로 원문을 찾는다. 원문 목록은 data/passages.jsonl 하나에 있다.

사용:
  python src/sources.py find --nation 신라 --when 7세기 --kind 크기
  python src/sources.py find --text "東西千里南北二千里"      (쉼표와 띄어쓰기는 맞춰 준다)
  python src/sources.py build                                  (topics/나라와_때로_찾는_원문.md를 다시 만든다)

--when에는 "7세기", "642년", "기원전 2세기", "600~668"처럼 적는다.
목록에 없다는 것은 기록이 없다는 뜻이 아니다. 때를 확인한 원문만 실었다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASSAGES = ROOT / "data" / "passages.jsonl"
PAGE = ROOT / "topics" / "나라와_때로_찾는_원문.md"
KINDS = ["크기", "경계", "거리", "이웃", "방향", "얻고 잃은 땅", "도읍", "고을의 주인", "싸움", "새긴 글", "그 밖"]
NATIONS = ["고조선", "부여", "삼한", "고구려", "백제", "신라", "발해", "고려", "조선", "낙랑", "요동", "당나라의 산동", "후백제", "후고구려(태봉)", "중국 쪽 고을", "옥저"]
NOT_HANJA = re.compile(r"[^\u3400-\u9fff\uf900-\ufaff]")


def hanja(text: str) -> str:
    return NOT_HANJA.sub("", text)


def load(path: Path = PASSAGES) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_when(text: str) -> tuple[int, int]:
    """'7세기' -> (601, 700), '기원전 2세기' -> (-200, -101), '642년' -> (642, 642)."""
    before = "기원전" in text
    numbers = [int(n) for n in re.findall(r"\d+", text)]
    if not numbers:
        raise ValueError(f"때를 읽을 수 없다: {text}")
    first, last = numbers[0], numbers[-1]
    if "세기" in text:
        return (-first * 100, -last * 100 + 99) if before else (first * 100 - 99, last * 100)
    return (-first, -last) if before else (first, last)


def find(items: list[dict], nation: str = "", when: str = "", kind: str = "", text: str = "") -> list[dict]:
    """조건을 모두 채우는 쓰임이 하나라도 있는 구절을 돌려준다."""
    span = parse_when(when) if when else None
    needle = hanja(text)
    found = []
    for item in items:
        if text and needle not in hanja(item["원문"]):
            continue
        uses = [
            use for use in item["쓰임"]
            if (not nation or nation in use["나라"])
            and (not kind or kind in use["종류"])
            and (not span or (use["해"][0] <= span[1] and use["해"][1] >= span[0]))
        ]
        if uses:
            found.append({**item, "쓰임": uses})
    return found


def century(year: int) -> str:
    return f"기원전 {(-year + 99) // 100}세기" if year < 0 else f"{(year + 99) // 100}세기"


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render(items: list[dict]) -> str:
    """원문 목록을 사람이 읽는 문서 하나로 만든다. 나라마다 때의 차례로, 같은 때에는 크기부터 싣는다."""
    rows = []
    for item in items:
        use = item["쓰임"][0]
        rows.append((NATIONS.index(use["나라"][0]), use["해"][0], min(KINDS.index(k) for k in use["종류"]), item, use))
    rows.sort(key=lambda r: r[:3])
    read = sum(i["공인_쪽과_대조"] == "화상을 읽음" for i in items)
    same = sum(i["공인_쪽과_대조"] != "대조하지 못함" for i in items) - read
    no_link = sum(not i["주소"] for i in items)
    out = [
        "---", "title: 나라와 때로 찾는 원문", "kind: 원문 목록", "---", "",
        "# 나라와 때로 찾는 원문", "",
        "[통설 14개를 한눈에 보기](통설을_원문에_대어_보면.md)", "",
        f"어느 나라의 어느 때를 적은 원문인지 확인한 **{len(items)}구절**을 나라와 때로 나누어 실었다. 같은 때에는 나라의 크기를 먼저 싣는다.", "",
        "- **여기 없다는 것은 기록이 없다는 뜻이 아니다.** 영상 검증 문서에만 있고 때를 따로 적어 두지 않은 원문은 싣지 않았다.",
        '- **"때"와 "무엇"은 원문에 적힌 말이 아니라 이 저장소가 읽은 것이다.** 점검을 한 번 받고 고쳤으며, 고친 뒤에 다시 점검받지는 않았다.',
        f"- **확인**은 받아 둔 공인 원문 쪽과 글자를 맞춘 결과다. {same}구절이 맞았고, {read}구절은 옛 책의 화상을 읽어 옮겼으며(글자를 프로그램으로 맞추지는 못함), {len(items) - same - read}구절은 맞출 쪽이 없거나 찾지 못했다. 틀렸다는 뜻은 아니다.",
        f"- 원문 주소를 찾지 못한 {no_link}구절은 \"주소 없음\"이라고 적었다.",
        "- …은 가운데를 줄인 곳이다. 해(海)는 바다인지 호수나 강인지 정하지 않고 그대로 두었다.",
        "- 여러 나라가 나오는 원문은 한 곳에만 실었다. 모두 찾으려면 `python src/sources.py find --nation 백제 --when 6세기`처럼 찾는다.", "",
        "## 차례", "", "| 나라 | 구절 | 크기를 적은 것 |", "|---|---|---|",
    ]
    used = [n for n in NATIONS if any(r[0] == NATIONS.index(n) for r in rows)]
    for name in used:
        mine = [r for r in rows if r[0] == NATIONS.index(name)]
        out.append(f'| <a href="#n{NATIONS.index(name)}">{name}</a> | {len(mine)} | {sum(r[2] == 0 for r in mine)} |')
    for name in used:
        number = NATIONS.index(name)
        out += ["", f'<a id="n{number}"></a>', "", f"## {name}"]
        last = None
        for _, start, _, item, use in (r for r in rows if r[0] == number):
            if century(start) != last:
                last = century(start)
                out += ["", f"### {name} {last}부터", "", "| 번호 | 때 | 무엇 | 원문 | 책 | 확인 | 쓰인 곳 |", "|---|---|---|---|---|---|---|"]
            links = " ".join(f"[원문{i + 1 if len(item['주소']) > 1 else ''}]({u})" for i, u in enumerate(item["주소"])) or "주소 없음"
            topics = ", ".join(f"[{t.replace('_', ' ')}]({t}.md)" for t in item["쟁점_문서"][:3])
            if len(item["쟁점_문서"]) > 3:
                topics += f" 등 {len(item['쟁점_문서'])}편"
            places = "<br>".join(p for p in (topics, f"영상의 주장 {len(item['주장'])}개" if item["주장"] else "") if p) or "없음"
            when = use["언제"] if use["언제"] not in ("", "-") else "적지 않음"
            out.append("| " + " | ".join(cell(c) for c in (f'<a id="{item["번호"]}"></a>{item["번호"]}', when, use["설명"], item["원문"], f"{item['책']} {links}", item["공인_쪽과_대조"], places)) + " |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="나라와 때로 원문을 찾는다")
    sub = parser.add_subparsers(dest="command", required=True)
    search = sub.add_parser("find")
    for name in ("nation", "when", "kind", "text"):
        search.add_argument(f"--{name}", default="")
    sub.add_parser("build")
    args = parser.parse_args(argv)
    items = load()
    if args.command == "build":
        PAGE.write_text(render(items), encoding="utf-8", newline="\n")
        print(f"{len(items)}구절을 실었습니다: {PAGE.name}")
        return 0
    found = find(items, args.nation, args.when, args.kind, args.text)
    for item in found:
        for use in item["쓰임"]:
            print(f"[{item['번호']}] {'·'.join(use['나라'])} | {use['언제']} | {use['설명']}")
        print(f"  {item['원문']}\n  {item['책']} | {item['등급']} | {item['공인_쪽과_대조']} | {' '.join(item['주소']) or '주소 없음'}")
        print(f"  쓰인 곳: 쟁점 문서 {len(item['쟁점_문서'])}편, 주장 {', '.join(item['주장'][:8]) or '없음'}\n")
    print(f"{len(found)}구절" if found else "때와 나라를 확인한 목록에는 없다. 기록이 없다는 뜻은 아니다.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
