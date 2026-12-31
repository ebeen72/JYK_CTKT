import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "ops.py"


class OpsHook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name); self.dir = self.root / "local_sources" / "check"

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, mode, **data):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(HOOK), mode], input=json.dumps({"session_id": "abcd1234-x", **data}).encode(), capture_output=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.root)})
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace")); return r.stdout.decode("utf-8")

    def say(self, text):
        return self.run_hook("prompt", prompt=text)

    def send(self, command="herdr agent prompt w1:p1 '점검해'", tool="Bash"):
        return self.run_hook("gate", tool_name=tool, tool_input={"command": command})

    def check(self, body):
        time.sleep(0.02); (self.dir / "check_abcd1234.md").write_text(body, encoding="utf-8")

    def test_prompt_is_logged_and_rules_shown(self):
        out = self.say("계획서 고쳐줘"); self.assertIn("보리스 체르니", out); self.assertIn("advisor의 검토를 받은 뒤", out); self.assertIn("1번", out)
        self.assertIn("2번", self.say("둘째 말")); self.say("<task-notification>끝</task-notification>"); self.say("Another Claude session sent a message:\n<agent-message>보고</agent-message>")
        self.assertEqual(len((self.dir / "prompts_abcd1234.jsonl").read_text(encoding="utf-8").splitlines()), 2)

    def test_blocks_without_check(self):
        self.say("하나"); self.assertIn("deny", self.send())

    def test_blocks_missing_or_unmet(self):
        self.say("하나"); self.say("둘")
        self.check("일 시작: 1\n| 1 | 하나 | 반영 |\n"); self.assertIn("2번이 대조표에 없다", self.send())
        self.check("일 시작: 1\n| 1 | 하나 | 반영 |\n| 2 | 둘 | 빠짐 |\n"); self.assertIn("빠짐", self.send())

    def test_allows_when_all_met_and_blocks_after_new_prompt(self):
        self.say("하나"); self.check("일 시작: 1\n| 1 | 하나 | 반영 |\n"); self.assertEqual(self.send(), ""); self.assertEqual(self.send("", "advisor"), "")
        self.say("새 지시"); self.assertIn("deny", self.send()); self.assertIn("deny", self.send("", "advisor"))

    def test_other_commands_pass(self):
        self.say("하나")
        for c in ("ls", "herdr agent list", "herdr agent read w1:p1", "cat send.py", "git push origin main"):
            self.assertEqual(self.send(c), "", c)
        for c in ("python -X utf8 a/send.py x y z", "MSYS_NO_PATHCONV=1 herdr pane send-text w1:p1 hi", "cd x && (timeout 300 herdr agent prompt w1:p1 hi) & wait", "ls\nherdr agent prompt w1:p1 hi"):
            self.assertIn("deny", self.send(c), c)

    def test_script_that_sends_is_blocked(self):
        self.say("하나"); f = self.root / "kit.py"; f.write_text("subprocess.run(['herdr','agent','prompt',P])", encoding="utf-8"); g = self.root / "calc.py"; g.write_text("print(1)", encoding="utf-8")
        self.assertIn("deny", self.send(f"python -X utf8 {f.as_posix()} c1")); self.assertEqual(self.send(f"python {g.as_posix()}"), "")

    def test_script_behind_a_variable_is_blocked(self):
        """2026-12-31에 실제로 빠져나간 꼴: N=…; bash $N/send.sh"""
        self.say("하나"); d = self.root / "local_sources" / "goal"; d.mkdir(parents=True); (d / "send.sh").write_text('herdr agent prompt $1 "일해라"', encoding="utf-8"); (d / "calc.sh").write_text("echo 1", encoding="utf-8")
        n = d.as_posix()
        for c in (f'N={n}; mkdir -p $N/ans; (bash $N/send.sh w1:p1 a "네 몫") & wait', f'export N="{n}"\nbash "$N/send.sh" w1:p1', f"D={self.root.as_posix()}; N=$D/local_sources/goal; bash ${{N}}/send.sh", "bash $UNKNOWN_DIR/send.sh w1:p1", f"source {n}/send.sh", f". {n}/send.sh", f"{n}/send.sh w1:p1", f"cd x && timeout 60 {n}/send.sh w1:p1"):
            self.assertIn("deny", self.send(c), c)
        for c in (f"N={n}; bash $N/calc.sh", f"N={n}; cat $N/send.sh", f"N={n}; sed -n 1,9p $N/send.sh | head", "bash $UNKNOWN_DIR/calc.sh", f"ls {n}/send.sh", f"sed -n 1,5p {n}/*.sh", "for x in a b; do python -X utf8 tools/*.py; done"):
            self.assertEqual(self.send(c), "", c)

    def test_script_made_in_the_same_command_is_blocked(self):
        self.say("하나"); old = self.root / "old.sh"; old.write_text('herdr agent prompt $1 "일해라"', encoding="utf-8"); n = self.root.as_posix()
        for c in (f'sed "s/a/b/" "{n}/old.sh" > {n}/new.sh; bash {n}/new.sh w1:p1', f"cat > {n}/x.sh <<'E'\nherdr agent prompt w1:p1 hi\nE\nbash {n}/x.sh", f"cp {n}/old.sh {n}/y.sh && bash {n}/y.sh"):
            self.assertIn("deny", self.send(c), c)
        for c in (f"cat > {n}/z.sh <<'E'\necho 1\nE\nbash {n}/z.sh", f"cat > {n}/w.md <<'E'\n보낼 때는 herdr agent prompt 를 쓴다\nE\nls"):
            self.assertEqual(self.send(c), "", c)

    def test_script_that_calls_a_sending_script_is_blocked(self):
        self.say("하나"); n = self.root.as_posix(); (self.root / "in.sh").write_text("herdr pane send-text $1 hi", encoding="utf-8"); (self.root / "out.sh").write_text(f"for p in a b; do bash {n}/in.sh $p; done", encoding="utf-8")
        self.assertIn("deny", self.send(f"bash {n}/out.sh"))

    def test_mention_inside_text_passes(self):
        self.say("하나")
        for c in ('echo "herdr agent prompt 를 쓴다"', "grep -n 'herdr agent prompt' a.md", "git commit -m 'send.py 고침'"):
            self.assertEqual(self.send(c), "", c)

    def test_review_order_is_met_by_sending(self):
        self.say("검토받아"); self.check("일 시작: 1\n| 1 | 검토받아 | 이번에 보냄 |\n"); self.assertEqual(self.send(), "")


if __name__ == "__main__":
    unittest.main()
