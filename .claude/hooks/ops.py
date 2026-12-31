"""운영 방식을 잊지 않게 하는 훅.

prompt : 사용자의 말을 번호를 붙여 그대로 저장하고, 지킬 것을 문맥에 넣는다(UserPromptSubmit).
gate   : 점검 세션이나 advisor에 보내기 전에, 받은 지시를 모두 대조했는지 본다(PreToolUse).
         보내는 명령을 파일에 넣어 실행해도 본다. 경로에 변수가 있거나, 같은 명령에서 만든 파일이거나, 파일이 다른 파일을 불러도 본다.

저장하는 곳은 local_sources/check/ 이며 Git에 올리지 않는다. 세션마다 파일을 따로 쓴다.
대조표의 꼴:
    일 시작: 12
    | 번호 | 지시 | 상태 |
    | 12 | ... | 반영 |
상태는 '반영', '해당 없음', '질문', '이번에 보냄'이면 통과하고, 그 밖의 말(빠짐, 안 됨 등)이면 막는다.
'이번에 보냄'은 "검토받아라"처럼 보내야 이행되는 지시에만 쓴다.
"""
import json, os, re, sys, time
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
DIR = ROOT / "local_sources" / "check"
RULES = """[이 저장소에서 일하는 방식. 답하거나 일을 시작하기 전에 본다]
- 목표: 원문을 누구나 확인하게 보여 주고, 원문대로라면 성립할 수 없는 통설을 찾는다. 모든 자료에 "원문이 이렇다면 통설이 성립할 수 있는가"를 먼저 묻는다(AGENTS.md 0절, 1절).
- 보리스 체르니의 방법: 단계가 아니라 목표와 끝났다고 할 숫자, 스스로 확인할 방법을 먼저 정한다. 나눌 수 있는 일은 동시에 한다. 사람이 정할 것만 모아 한 번 묻는다(CLAUDE.md, WORKFLOW.md 5절과 8절).
- 질문이면 답만 한다. 승인받지 않은 일은 시작하지 않는다.
- 새 일을 제안할 때는 "시작할까요"부터 묻지 않는다. 앞서 승인받은 계획과 맞춘 계획서를 쓰고 advisor의 검토를 받은 뒤, 고친 계획을 보이고 묻는다.
- 새 지시만 보지 말고 앞서 받은 지시와 함께 맞춘다. 이번 말은 {n}번이다. 받은 말은 {log}, 대조표는 {chk}에 있다."""
# 명령이 놓이는 자리에 있을 때만 막는다. 글 안에 같은 말이 들어 있는 것은 막지 않는다.
SEND = re.compile(r"(?:^|[;&|(]|\bdo\s|\bthen\s)[ \t]*(?:\w+=\S*[ \t]+|timeout[ \t]+\S+[ \t]+)*"
                  r"(?:herdr(?:\.exe)?\s+agent\s+(?:prompt|send|run)\b|herdr(?:\.exe)?\s+pane\s+(?:send-text|run)\b|python3?\b[^|;&\n]*\bsend\w*\.py\b)", re.M)
OK = ("반영", "해당 없음", "질문", "이번에 보냄")


def files(sid: str):
    sid = re.sub(r"[^\w-]", "", sid or "none")[:8] or "none"
    return DIR / f"prompts_{sid}.jsonl", DIR / f"check_{sid}.md"


def read_log(path: Path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def prompt(d: dict) -> int:
    text = (d.get("prompt") or "").strip()
    log, chk = files(d.get("session_id"))
    rows = read_log(log)
    n = rows[-1]["n"] if rows else 0
    if text and not re.match(r"<task-notification|\[SYSTEM NOTIFICATION|<local-command|Another Claude session|<agent-message|<cross-session", text):
        n += 1
        DIR.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"n": n, "t": time.time(), "text": text}, ensure_ascii=False) + "\n")
    rel = lambda p: p.relative_to(ROOT).as_posix()
    print(RULES.format(n=n, log=rel(log), chk=rel(chk)))
    return 0


def problems(log: Path, chk: Path):
    rows = read_log(log)
    if not chk.exists():
        return [f"대조표가 없다: {chk.name}"]
    s = chk.read_text(encoding="utf-8")
    m = re.search(r"일 시작\s*:\s*(\d+)", s)
    if not m:
        return ["대조표에 '일 시작: 번호'가 없다"]
    start, out = int(m[1]), []
    state = {int(a): b.strip() for a, b in re.findall(r"(?m)^\|\s*(\d+)\s*\|.*\|\s*([^|]*?)\s*\|\s*$", s)}
    need = [r for r in rows if r["n"] >= start]
    if rows and not need:
        out.append(f"'일 시작' {start}이 마지막 말 {rows[-1]['n']}번보다 뒤다")
    out += [f"{r['n']}번이 대조표에 없다: {r['text'][:40]}" for r in need if r["n"] not in state]
    out += [f"{n}번이 '{v or '빈칸'}'이다" for n, v in sorted(state.items()) if n >= start and not v.startswith(OK)]
    if rows and chk.stat().st_mtime < rows[-1]["t"]:
        out.append("마지막 말을 들은 뒤에 대조표를 고치지 않았다")
    return out


# 파일 안에서 다른 세션으로 보내는 말
INSIDE = re.compile(r"herdr(?:\.exe)?[\s\"',]+agent[\s\"',]+(?:prompt|send|run)\b|['\"]agent['\"]\s*,\s*['\"](?:prompt|send|run)['\"]|\bsend-text\b")
# 파일을 실행하는 꼴: bash x.sh, python x.py, source x.sh, . x.sh, ./x.sh, "$D/x.sh"
RUN = re.compile(r"(?:^|[;&|(\s])(?:(?:python3?|py|bash|sh|zsh|source|powershell(?:\.exe)?|pwsh)\b[^|;&\n]*?|\.[ \t]+|&[ \t]*)[\"']?([^\s\"';&|()]+\.(?:py|sh|ps1))\b"
                 r"|(?:^|[;&|(]|\bdo\s|\bthen\s)[ \t]*(?:\w+=\S*[ \t]+|timeout[ \t]+\S+[ \t]+)*[\"']?([^\s\"';&|()=]+\.(?:py|sh|ps1))\b", re.M)


def fill_vars(cmd: str) -> str:
    """명령 안에서 정한 변수와 환경 변수를 값으로 바꾼다. 모르는 변수는 그대로 둔다."""
    known = dict(os.environ)
    known.update((k, v.strip("\"'")) for k, v in re.findall(r"(?:^|[\s;&|(])\$?(?:env:)?(\w+)[ \t]*=[ \t]*(\"[^\"\n]*\"|'[^'\n]*'|[^\s;&|()]+)", cmd))
    for _ in range(3):  # 변수 안에 변수가 든 것까지
        cmd = re.sub(r"\$\{?(?:env:)?(\w+)\}?", lambda m: known.get(m[1], m[0]), cmd)
    return cmd


def find(name: str):
    for p in (Path(name), ROOT / name):
        try:
            if p.is_file():
                return p.resolve()
        except OSError:
            pass
    return None


def body(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def sends_by_script(cmd: str, depth: int = 0) -> bool:
    """실행하는 파일 안에서 다른 세션으로 보내는지 본다. 그 파일이 부르는 파일까지 세 겹을 본다."""
    text = fill_vars(cmd)
    for m in RUN.finditer(text):
        name = m[1] or m[2]
        if re.search(r"[*?\[\]]", name):  # 여러 파일을 뜻하는 이름은 실행하는 파일이 아니다
            continue
        p, base = find(name), re.split(r"[\\/]", name)[-1]
        if p == Path(__file__).resolve():
            continue
        made = re.search(r"(?:>|\btee\b|\bcp\b|\bmv\b|Out-File|Set-Content)[^\n;]*" + re.escape(base), text)
        if p and not made:
            s = body(p)
            if INSIDE.search(s) or (depth < 3 and sends_by_script(s, depth + 1)):
                return True
            continue
        # 아직 없거나 이 명령이 만드는 파일: 명령에 적힌 글, 명령에 나온 파일, 이름이 같은 파일을 본다
        if depth:
            continue
        near = [q for q in (find(z) for z in re.findall(r"[^\s\"';&|()<>=#]+\.(?:py|sh|ps1)\b", text)) if q and q != Path(__file__).resolve()]
        near += [q for d in ("local_sources", "src") if (ROOT / d).is_dir() for q in (ROOT / d).rglob(base)] if not p else []
        if INSIDE.search(text) or any(INSIDE.search(body(q)) for q in near):
            return True
    return False


def gate(d: dict) -> int:
    tool = d.get("tool_name") or ""
    cmd = (d.get("tool_input") or {}).get("command") or ""
    if tool in ("Bash", "PowerShell") and not SEND.search(cmd) and not sends_by_script(cmd):
        return 0
    log, chk = files(d.get("session_id"))
    bad = problems(log, chk)
    if bad:
        why = "보내기 전에 받은 지시와 대조하지 않았다. " + " / ".join(bad[:8]) + f". {log.name}의 말을 하나씩 대조해 {chk.name}를 채운 뒤 다시 보낸다."
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    for st in (sys.stdin, sys.stdout):
        st.reconfigure(encoding="utf-8")
    data = json.loads(sys.stdin.read() or "{}")
    sys.exit({"prompt": prompt, "gate": gate}[sys.argv[1]](data))
