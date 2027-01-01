"""한 시기의 기록으로 다른 때나 나라 전체를 판정한 문장을 찾는다.

나라의 영역은 가변이다. 기록은 그것이 적힌 해와 곳만 말한다. 쟁점 문서(topics/*.md)에서 실제로 했던 잘못의 꼴만 좁게 잡는다.
  가. 자리를 말한 견해나 주장을 판정하면서 그 문장에 때가 없는 것
      예) "대륙에 도읍이 있었다는 견해에 불리하다"
  나. 새긴 글을 들어, 해를 밝히지 않거나 세기로만 적고 나라를 한 지역에 놓는 데 맞거나 맞지 않는다고 한 것
      예) "새긴 글은 모두 한반도에서 나왔다. … 6세기의 세 나라를 대륙에 놓는 데에는 맞지 않는 기록이다"
  다. 한 해의 글로, 그 해가 든 여러 해나 세기의 나라를 판정한 것
      예) "49년의 글이 맞지 않는다. 1~3세기 고구려를 압록강 가운데쯤의 나라로만 두면 …"
  라. 때가 서로 다른 두 기록을 한 판정에 묶은 것
      예) "거리(후한)와 거리(7세기)에 맞지 않는다"
  마. 때가 다른 새긴 글 여러 곳을 한 자리에 묶어, 그 자리뿐이라고 하거나 없다고 한 것
      예) "새긴 글 다섯 곳을 모두 지키는 자리는 한반도뿐이다"
옛글을 옮긴 인용(>)과 큰따옴표 안은 보지 않는다. 표의 칸에 때가 없으면 그 줄의 다른 칸에 적힌 때를 쓴다.
앞뒤 문장에만 때가 있으면 없는 것으로 본다. "그때", "그해"라고 이어 적은 것은 받는다.
적어 둔 꼴만 찾는다. 다른 말로 쓴 같은 잘못은 찾지 못하고, 통과했다고 해서 문서가 맞다는 뜻은 아니다. 읽어서 확인한다.

사용: python src/check_scope.py [파일 ...]
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

from check_periods import TOPICS, years

ERAS = {"전한": (-206, 8), "후한": (25, 220), "위나라": (220, 265), "진나라 때": (265, 420), "북위": (386, 534), "유송": (420, 479), "양나라": (502, 557),
        "북주": (557, 581), "수나라": (581, 618), "당나라": (618, 907)}
WHEN = r"(?:기원전 )?\d{1,4}(?:년)?(?:\s*~\s*\d{1,4})?(?:년|세기)|" + "|".join(ERAS)
TIME = re.compile(r"(?:기원전 )?\d{1,4}(?:년|세기)|(?:" + "|".join(k.removesuffix(" 때") for k in ERAS) + r")(?: 때|\))|[그이]때|그해|같은 때|때마다|통일한 뒤|처음부터|내내|언제나")
NATION = r"고구려|백제|신라|발해|부여|삼한|마한|진한|변한|가야|세 나라|삼국"
REGION = r"대륙|하북|산동|요서|요동|만주|한반도|강소|절강|양자강|통설의 자리"
INSCRIBED = r"새긴 글|지석|묵서|비문|비명|왕릉비|순수비|척경비|탑비|고구려비|신라비|(?<![가-힣])비(?=[가는를에의와]?(?:\s|$))"
VERDICT = re.compile(r"불리하|유리하|(?:안 맞|맞지 않)(?:는다|는 (?:[가-힣]+ )?기록|음|고|으며)|성립할 수 없|걸리는 것이 있|어긋난다|어긋나고|반박된다")
DENIED = re.compile(r"[^.]{0,6}(?:고|고는|고도)\s*(?:잘라 )?(?:하지|적지|말하지|볼|할)[^.]{0,12}(?:않|못|없)")  # "맞지 않는다고 하지 않는다"
CLAIM = re.compile(r"(?:[있없였이]었?다는|두는|놓는|놓은|보는|않는) (?:견해|주장|설명|자리)")
PLACED = re.compile(rf"(?=.*(?:{NATION}))(?=.*(?:{REGION})).*(?:놓|두는|두면|있었)")
EVIDENCE = r"(?:거리|크기|글|기록|방향|사방|싸움|비|지석)"


def when(text: str) -> tuple[int, int] | None:
    """글에 적힌 때를 (처음, 끝)으로."""
    return years(text) or next((v for k, v in ERAS.items() if k in text), None)


def plain(text: str) -> str:
    """링크의 주소, 굵은 글씨, 큰따옴표 안을 뺀 글."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r'"[^"]*"|“[^”]*”|\*\*|<[^>]+>', "", text)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[^\d.]\.)\s+", plain(text)) if s.strip()]


def judged(s: str) -> bool:
    """맞지 않다거나 불리하다고 판정한 문장인지. "맞지 않는다고 하지 않는다"는 뺀다."""
    return any(not DENIED.match(s, m.end()) for m in VERDICT.finditer(s))


def kinds(parts: list[str], row: str = "") -> list[tuple[str, str]]:
    """이어진 문장들에서 걸린 (까닭, 문장). row는 표에서 같은 줄에 적힌 글이다."""
    out = []
    for i, s in enumerate(parts):
        after = parts[i + 1] if i + 1 < len(parts) else ""
        if judged(s):
            timed = TIME.search(s) or TIME.search(row)
            if CLAIM.search(s) and not timed:
                out.append(("가. 자리에 대한 판정에 때가 없다", s))
            # 새긴 글의 해는 그 글의 해이지 판정의 해가 아니다
            own = re.sub(rf"\d+년(?:에 새긴|의)?\s*(?:[가-힣]+\s){{0,3}}?(?:{INSCRIBED})", "", s)
            dated = re.search(r"\d년", own) or re.search(r"\d년", row) or re.search(r"[그이]때|그해", own)
            if PLACED.search(s) and not dated and any(re.search(INSCRIBED, p) for p in parts):
                out.append(("나. 새긴 글로 나라 전체를 판정했다", s))
            for m in re.finditer(r"(?<![\d~])(\d{1,4})년의 (?:[가-힣]+ )?" + EVIDENCE, s):
                for w in re.finditer(rf"({WHEN})(?:의)? (?:{NATION})[^.]*?(?:두면|놓으면|보면|있었다면)", f"{s} {after}"):
                    span = when(w[1])
                    if span and span[0] <= int(m[1]) <= span[1] and span[1] - span[0] >= 50:
                        out.append((f"다. {m[1]}년의 글로 {w[1]} 전체를 판정했다", s))
            for part in re.split(r"(?<=않고)[,\s]|(?<=않으며)[,\s]|(?<=맞고)[,\s]|(?<=않지만)[,\s]", s):
                told = [when(a or b) for a, b in re.findall(rf"{EVIDENCE}\s*\(([^)]*)\)|({WHEN})의 (?:[가-힣]+ ){{0,2}}?{EVIDENCE}", part)]
                told = [t for t in told if t]
                if VERDICT.search(part) and any(a[1] < b[0] for a in told for b in told):
                    out.append(("라. 때가 다른 기록을 한 판정에 묶었다", s))
        if re.search(r"새긴 글 [가-힣]+ 곳.*?자리[는가].*?(?:뿐|없다)", s):
            out.append(("마. 때가 다른 새긴 글을 한 자리에 묶었다", s))
    return list(dict.fromkeys(out))


def check(path: Path) -> list[str]:
    out = []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith((">", "- **해석", "#")):
            continue
        if line.startswith("|"):
            found = [z for cell in line.strip().strip("|").split("|") for z in kinds(sentences(cell), plain(line))]
        else:
            found = kinds(sentences(line))
        out += [f"{path.name}:{no} {why}: {s}" for why, s in found]
    return out


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or sorted(TOPICS.glob("*.md"))
    found = [z for p in paths for z in check(p)]
    print("\n".join(found) if found else "적어 둔 꼴의 문장은 없습니다. 다른 말로 쓴 것은 읽어서 확인합니다.")
    print(f"본 문서 {len(paths)}, 걸린 문장 {len(found)}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
