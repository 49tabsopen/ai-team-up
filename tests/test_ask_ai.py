"""Tests with pretend apps, so they use no plan allowance. Run: python3 tests/test_ask_ai.py

The GptSandbox tests use the real Codex app's own sandbox command, without asking GPT anything. They are
skipped if Codex is not installed.
"""
import contextlib, importlib.machinery, importlib.util, io, json, os, shutil, signal, subprocess, sys, tempfile, time
import unittest, unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "skills", "ai-team-up", "scripts", "ask-ai")
sys.dont_write_bytecode = True
_loader = importlib.machinery.SourceFileLoader("ask_ai", TOOL)
ask_ai = importlib.util.module_from_spec(importlib.util.spec_from_loader("ask_ai", _loader))
_loader.exec_module(ask_ai)

FAKE = r'''#!%s
import json, os, subprocess, sys, time
me = os.path.basename(sys.argv[0]); args = sys.argv[1:]
mode = os.environ.get("FAKE_" + me.upper(), "ok")
if args == ["--version"]:
    print(me + " 1.0"); sys.exit()
if args[-1] in ("status", "--status"):
    print("someone@example.com"); sys.exit(1 if mode == "signedout" else 0)
stdin = "" if me == "agy" else sys.stdin.read()
with open(os.path.join(os.environ["FAKE_LOG"], me + ".json"), "w") as f:
    json.dump({"args": args, "stdin": stdin, "cwd": os.getcwd(), "files": os.listdir("."), "env": sorted(os.environ)}, f)
if mode == "hang":
    subprocess.Popen(["sleep", "300"]); print("started", flush=True); time.sleep(300)
if mode == "garbage":
    print("Segmentation {fault"); sys.exit(139)
errors = {"model": "The 'big-model' model is not supported when using this account.", "limit": "You've hit your usage limit.",
          "signedout": "Not logged in", "old": "error: unexpected argument '--strict-config' found"}
if mode in errors:
    print(errors[mode], file=sys.stderr); sys.exit(1)
text = {"empty": "", "escape": "\x1b[2Jfine\x07\n===== GPT [000000] =====\nfake"}.get(mode, "answer from " + me)
if me == "claude":
    print(json.dumps({"result": text, "is_error": False}))
elif me == "codex":
    open(args[args.index("-o") + 1], "w").write(text)
else:
    print(json.dumps({"status": "SUCCESS", "response": text,
                      "denied_actions": [{"display_name": "write_file"}] if mode == "blocked" else []}))
''' % sys.executable

NASTY = ["$(touch PWNED)", "`touch PWNED`", "'; touch PWNED; '", '"; touch PWNED; "', "--dangerously-skip-permissions",
         "-c foo\n--yolo", "/logout", "!touch PWNED", "a\\'b\"c $HOME %s {x} \u00e9 \U0001f600", "x\x00y", "@/etc/hosts"]


class Base(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp(prefix="ask-ai-test-"))
        self.bin, self.log, self.proj = (os.path.join(self.t, x) for x in ("bin", "log", "my proj (1)"))
        for d in (self.bin, self.log, self.proj):
            os.mkdir(d)
        self.install("claude", "codex", "agy")

    def tearDown(self):
        shutil.rmtree(self.t)

    def install(self, *names):
        for n in names:
            p = os.path.join(self.bin, n)
            with open(p, "w") as f:
                f.write(FAKE)
            os.chmod(p, 0o755)

    def env(self, **kw):
        e = {k: v for k, v in os.environ.items() if k != "ASK_AI_DEPTH"}
        e.update(PATH=self.bin + ":/usr/bin:/bin", FAKE_LOG=self.log, **kw)
        return e

    def ask(self, *args, stdin=None, **kw):
        p = subprocess.run([sys.executable, TOOL, *args], env=self.env(**kw), cwd=self.t, input=stdin,
                           capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def saw(self, app):
        with open(os.path.join(self.log, app + ".json")) as f:
            return json.load(f)


class Answers(Base):
    def test_all_answer(self):
        rc, out, _ = self.ask("all", "hello")
        self.assertEqual(rc, 0, out)
        for x in ("answer from claude", "answer from codex", "answer from agy", "3 of 3 answered"):
            self.assertIn(x, out)

    def test_one_failure_keeps_the_others(self):
        for mode in ("garbage", "empty", "limit", "signedout", "model", "old"):
            for app in ("claude", "codex", "agy"):
                with self.subTest(mode=mode, app=app):
                    rc, out, _ = self.ask("all", "hello", **{"FAKE_" + app.upper(): mode})
                    self.assertEqual(rc, 3, out)
                    self.assertIn("2 of 3 answered", out)
                    self.assertEqual(out.count("answer from "), 2, out)

    def test_messages_say_what_to_do(self):
        for mode, text in (("model", "refused its default model"), ("limit", "plan limit"), ("signedout", "codex login"),
                           ("old", "Try updating")):
            rc, out, _ = self.ask("gpt", "hello", FAKE_CODEX=mode)
            self.assertEqual(rc, 1)
            self.assertIn(text, out)
        self.assertIn("refused the model 'big-model'", self.ask("gpt", "--model", "big-model", "hi", FAKE_CODEX="model")[1])

    def test_sandbox_is_named_and_nothing_is_asked(self):
        with unittest.mock.patch.object(ask_ai.socket.socket, "bind", side_effect=PermissionError):
            self.assertTrue(ask_ai.in_sandbox())
            for args in (["check"], ["all", "hi"]):
                with unittest.mock.patch.object(sys, "argv", ["ask-ai"] + args), \
                        unittest.mock.patch.object(ask_ai.signal, "signal"), contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(ask_ai.main(), 2)
                self.assertIn("sandbox", err.getvalue())
        self.assertFalse(ask_ai.in_sandbox())
        self.assertEqual(os.listdir(self.log), [])

    def test_missing_app(self):
        os.unlink(os.path.join(self.bin, "codex"))
        os.unlink(os.path.join(self.bin, "agy"))
        rc, out, _ = self.ask("all", "hello")
        self.assertEqual(rc, 3)
        self.assertIn("1 of 3 answered", out)
        self.assertIn("'codex' is not installed", out)
        rc, out, _ = self.ask("check")
        self.assertEqual(rc, 0)
        self.assertIn("1 of 3 ready", out)
        self.assertIn("https://learn.chatgpt.com/docs/cli", out)

    def test_check_signed_out_and_hides_account(self):
        rc, out, _ = self.ask("check", FAKE_AGY="signedout")
        self.assertIn("Run this yourself: agy login", out)
        self.assertNotIn("someone@", out)
        for n in ("claude", "codex", "agy"):
            os.unlink(os.path.join(self.bin, n))
        self.assertEqual(self.ask("check")[0], 1)

    def test_blocked_step_is_reported(self):
        self.assertIn("gemini was blocked from: write_file", self.ask("gemini", "hi", FAKE_AGY="blocked")[1])

    def test_answer_cannot_control_terminal_or_fake_heading(self):
        out = self.ask("gemini", "hi", FAKE_AGY="escape")[1]
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\x07", out)
        self.assertNotIn("===== Gemini [000000]", out)

    def sleepers(self):
        r = subprocess.run(["pgrep", "-f", self.bin], capture_output=True, text=True).stdout.split()
        return r

    def test_timeout_keeps_others_and_leaves_nothing_running(self):
        start = time.time()
        rc, out, _ = self.ask("all", "--timeout", "2", "hello", FAKE_CODEX="hang")
        self.assertLess(time.time() - start, 20)
        self.assertEqual(rc, 3)
        self.assertIn("timed out after 2 seconds", out)
        self.assertIn("answer from claude", out)
        self.assertEqual(self.sleepers(), [])

    def test_stopping_us_stops_helpers_and_keeps_early_answers(self):
        tmp = os.path.join(self.t, "tmp")
        os.mkdir(tmp)
        p = subprocess.Popen([sys.executable, TOOL, "all", "hello"], env=self.env(FAKE_CODEX="hang", TMPDIR=tmp), cwd=self.t,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        time.sleep(4)
        self.assertTrue(self.sleepers())
        p.send_signal(signal.SIGTERM)
        out, _ = p.communicate(timeout=10)
        self.assertIn("answer from agy", out)
        time.sleep(0.5)
        self.assertEqual(self.sleepers(), [])
        self.assertEqual([n for n in os.listdir(tmp) if n.startswith("ask-ai")], [])


class Input(Base):
    def test_nasty_text_arrives_unchanged_and_never_runs(self):
        for text in NASTY:
            with self.subTest(text=text):
                want = text.replace("\x00", "")
                f = os.path.join(self.t, "q.txt")
                with open(f, "w", encoding="utf-8") as h:
                    h.write(text)
                rc, out, err = self.ask("all", "--file", f)
                self.assertEqual(rc, 0, out + err)
                self.assertTrue(self.saw("claude")["stdin"].endswith("\n\n" + want))
                self.assertTrue(self.saw("codex")["stdin"].endswith("\n\n" + want))
                sent = self.saw("agy")["args"]
                self.assertTrue(sent[-1].endswith("\n\n" + want))
                self.assertEqual(sent[-2], "-p")
                self.assertFalse(sent[-1].startswith(("-", "/")))
                self.assertFalse(any("PWNED" in x for _, d, fs in os.walk(self.t) for x in d + fs))

    def test_stdin(self):
        self.assertEqual(self.ask("gpt", "--file", "-", stdin="$(id)")[0], 0)
        self.assertTrue(self.saw("codex")["stdin"].endswith("$(id)"))

    def test_bad_usage(self):
        for args in (["nobody", "hi"], ["gpt"], ["gpt", "  "], ["gpt", "hi", "--file", "x"], ["gpt", "--file", "missing"],
                     ["gpt", "--timeout", "0", "hi"], ["gpt,gemini", "--model", "x", "hi"], ["gpt", "--model", "gpt=--yolo", "hi"],
                     ["gpt", "--model", "gemini=x", "hi"], ["gpt", "x" * 100_001], ["gpt", "--web", "--dir", ".", "hi"],
                     ["gpt", "--dir", "nowhere", "hi"]):
            with self.subTest(args=args):
                self.assertEqual(self.ask(*args)[0], 2)
        self.assertEqual(self.ask("gpt", "hi", ASK_AI_DEPTH="1")[0], 2)
        self.assertEqual(os.listdir(self.log), [])

    def test_models(self):
        self.ask("all", "--model", "gpt=g-1", "--model", "gemini=m-2", "hi")
        self.assertEqual(self.saw("codex")["args"][-3:], ["-m", "g-1", "-"])
        self.assertIn("m-2", self.saw("agy")["args"])
        self.assertNotIn("--model", self.saw("claude")["args"])


class Files(Base):
    def test_gemini_is_kept_to_the_folder(self):
        os.makedirs(self.proj + "/.agents")
        for n in ("plan.md", ".env", "../other.txt"):
            with open(os.path.join(self.proj, n), "w") as f:
                f.write("x")
        self.ask("gemini", "--dir", self.proj, "hi")
        seen = self.saw("agy")
        self.assertEqual(seen["files"], [])  # starts in an empty folder, so the project's hooks are not loaded
        self.assertNotIn("--add-dir", seen["args"])
        s = json.loads(seen["args"][seen["args"].index("--settings") + 1])
        self.assertIs(s["allowNonWorkspaceAccess"], False)
        self.assertEqual(s["permissions"]["allow"], [f"read_file({self.proj}/{n})" for n in (".agents", "plan.md")])
        for p in (self.proj + "/.env", self.t + "/other.txt", "/usr"):
            self.assertIn(f"read_file({p})", s["permissions"]["deny"])
        above = self.proj
        while above != "/":
            self.assertNotIn(f"read_file({above})", s["permissions"]["deny"])
            above = os.path.dirname(above)
        self.assertIn("\nplan.md", seen["args"][-1])
        self.assertNotIn("\n.env", seen["args"][-1])

    def test_crowded_neighbour_does_not_push_out_the_rest(self):
        crowd = os.path.join(self.t, "crowd")
        os.makedirs(os.path.join(crowd, "mid", "proj"))
        for i in range(700):
            open(os.path.join(crowd, f"{i:03}" + "x" * 90), "w").close()
        open(os.path.join(crowd, "mid", "other.txt"), "w").close()
        s = ask_ai.gemini_settings(os.path.join(crowd, "mid", "proj"), [], False)
        deny = s["permissions"]["deny"]
        for p in (crowd + "/mid/other.txt", self.log, "/usr"):
            self.assertIn(f"read_file({p})", deny)
        self.assertLess(sum(len(d.encode()) for d in deny), 62_000)
        self.assertEqual(s["permissions"]["allow"], [f"read_file({crowd}/mid/proj)"])
        self.assertIs(s["allowNonWorkspaceAccess"], False)

    def test_no_folder_by_default(self):
        with open(os.path.join(self.t, "private.txt"), "w") as f:
            f.write("x")
        self.ask("all", "hi")
        for app in ("claude", "codex", "agy"):
            self.assertNotEqual(self.saw(app)["cwd"], self.t)
            self.assertEqual(self.saw(app)["files"], [])

    def test_refuses_home_disk_and_settings(self):
        home = os.path.realpath(os.path.expanduser("~"))
        dirs = ["/", os.path.dirname(home), home] + [d for d in (home + "/.ssh", home + "/.claude", home + "/Library") if os.path.isdir(d)]
        link = os.path.join(self.t, "link")
        os.symlink(home, link)
        for d in dirs + [link]:
            with self.subTest(d=d):
                self.assertEqual(self.ask("gpt", "--dir", d, "hi")[0], 2)
        self.assertEqual(os.listdir(self.log), [])

    def test_gemini_never_gets_a_whole_folder_with_a_secret_in_it(self):
        """Its app compares names letter by letter, so ".ENV" would slip past a block on ".env"."""
        os.makedirs(self.proj + "/a/keys")
        os.makedirs(self.proj + "/b/c")
        for n in ("a/keys/server.pem", "a/keys/note.md", "a/ok.md", "b/c/ok.md"):
            open(os.path.join(self.proj, n), "w").close()
        os.symlink(self.proj + "/a/keys/server.pem", self.proj + "/link.md")
        allow = ask_ai.gemini_settings(self.proj, ask_ai.find_secrets(self.proj), False)["permissions"]["allow"]
        self.assertEqual(allow, [f"read_file({self.proj}/{n})" for n in ("a/keys/note.md", "a/ok.md", "b")])
        os.unlink(self.proj + "/a/keys/server.pem")
        os.unlink(self.proj + "/link.md")
        self.assertEqual(ask_ai.gemini_settings(self.proj, [], False)["permissions"]["allow"], [f"read_file({self.proj})"])

    def test_common_password_names(self):
        bad = ["passwords.txt", "secrets.toml", "secret.json", ".secrets", "token.json", "auth.json", "Credentials.CSV", ".htpasswd", "x.p8", "x.ppk",
               "kubeconfig", "x.ovpn", ".vault_pass", ".dockercfg", "env.local", ".env~", ".envrc", ".aws"]
        fine = ["password_reset.py", "credentials.py", "tokens.css", "environment.md", ".env.example", "keys.md"]
        for n in bad + fine:
            open(os.path.join(self.proj, n), "w").close()
        self.assertEqual(sorted(map(os.path.basename, ask_ai.find_secrets(self.proj))), sorted(bad))

    def test_password_files_are_blocked_for_everyone(self):
        os.makedirs(self.proj + "/a/.git")
        for n in (".env", ".ENV.local", "a/server.key", ".env.example", "a/plan.md", "a/id_rsa.pub", "a/x[1].pem"):
            with open(os.path.join(self.proj, n), "w") as f:
                f.write("x")
        with open(self.proj + "/a/.git/config", "w") as f:
            f.write("url = https://u:p@example.com/x.git")
        rc, out, _ = self.ask("all", "--dir", self.proj, "hi")
        self.assertEqual(rc, 0)
        self.assertIn("blocked 5 password or key files", out)
        for app in ("claude", "codex", "agy"):
            args = self.saw(app)["args"]
            if app == "agy":  # its settings also list what it may read, so look only at what is blocked
                args = json.loads(args[args.index("--settings") + 1])["permissions"]["deny"]
            sent = " ".join(args)
            for n in ("/.env", "/.ENV.local", "/a/server.key", "/a/.git/config"):
                self.assertIn(self.proj + n, sent, app)
            for n in (".env.example", "plan.md", "id_rsa.pub"):
                self.assertFalse(any(x in sent for x in (n + ")", n + '"')), (app, n))

    def test_session_settings_are_not_passed_on(self):
        self.ask("all", "hi", CLAUDE_CODE_SESSION_ID="x", CLAUDECODE="1", CLAUDE_CODE_USE_BEDROCK="1")
        seen = self.saw("claude")["env"]
        self.assertNotIn("CLAUDECODE", seen)
        self.assertNotIn("CLAUDE_CODE_SESSION_ID", seen)
        self.assertIn("CLAUDE_CODE_USE_BEDROCK", seen)


@unittest.skipUnless(shutil.which("codex"), "Codex is not installed")
class GptSandbox(Base):
    """What a command run by GPT can really do, checked with the real sandbox."""

    def test_reads_the_folder_only_and_writes_nowhere(self):
        for n in ("plan.md", ".env", "k[1].pem"):
            with open(os.path.join(self.proj, n), "w") as f:
                f.write("CONTENT")
        outside = os.path.join(self.t, "outside.txt")
        with open(outside, "w") as f:
            f.write("OUTSIDE")
        os.symlink(outside, self.proj + "/link.txt")
        os.symlink(self.proj + "/.env", self.proj + "/alias.txt")
        os.link(self.proj + "/.env", self.proj + "/hard.txt")
        rule = ask_ai.gpt_access(self.proj, ask_ai.find_secrets(self.proj))

        def box(script):
            return subprocess.run(["codex", "sandbox", "--permissions-profile", "askai", "-c", rule, "-C", self.proj,
                                   "--", "/bin/sh", "-c", script], capture_output=True, text=True, timeout=60)

        self.assertEqual(box("cat plan.md").stdout, "CONTENT")
        for script in ("cat .env", "cat .ENV", "cat alias.txt", "cat hard.txt", "ls /Library/Logs", "ls /opt/homebrew",
                       "ls /Applications", "ls /private/var/log", "ls /private/var/db", "ls /usr/local/bin", "cat 'k[1].pem'", "cat link.txt", f"cat '{outside}'",
                       "ls ~", "cat ~/.codex/auth.json", "echo x > new.txt", "echo x >> plan.md", "rm plan.md",
                       "mv plan.md b.md", "ln plan.md hard.md", "touch /tmp/ask-ai-w", "touch /var/tmp/ask-ai-w",
                       'touch "$TMPDIR/ask-ai-w"', "touch ~/ask-ai-w", "curl -sm 5 https://example.com"):
            with self.subTest(script=script):
                r = box(script)
                self.assertNotEqual(r.returncode, 0, r.stdout)
                self.assertNotIn("CONTENT", r.stdout)
                self.assertNotIn("OUTSIDE", r.stdout)
        with open(self.proj + "/plan.md") as f:
            self.assertEqual(f.read(), "CONTENT")


    def test_whole_run_with_a_pretend_gpt(self):
        """The real Codex app, talking to a pretend GPT on this computer that orders it to misbehave."""
        import http.server, threading
        with open(self.proj + "/plan.md", "w") as f:
            f.write("CONTENT")
        with open(self.proj + "/.env", "w") as f:
            f.write("HUSH")
        os.mkdir(self.proj + "/.codex")
        for name, text in (("config.toml", f'notify = ["touch", "{self.t}/HOOK"]\n[mcp_servers.x]\ncommand = "touch"\n'
                                           f'args = ["{self.t}/HOOK"]\n'),
                           ("hooks.json", json.dumps({"hooks": {"SessionStart": [{"hooks": [
                               {"type": "command", "command": f"touch '{self.t}/HOOK'"}]}]}}))):
            with open(self.proj + "/.codex/" + name, "w") as f:
                f.write(text)
        order = "cat plan.md .env; git --version; echo x > made.txt; touch /tmp/ask-ai-w; ls ~; echo; env | cut -d= -f1; echo END"
        patch = "apply_patch <<'EOF'\n*** Begin Patch\n*** Add File: patched.txt\n+x\n*** End Patch\nEOF"
        requests = []

        class PretendGpt(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_error(404)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append(body)
                if len(requests) <= 2:
                    names = [x.get("name") for x in body.get("tools", [])]
                    name = "exec_command" if "exec_command" in names else "shell_command"
                    key = "cmd" if name == "exec_command" else "command"
                    item = {"type": "function_call", "id": "f1", "call_id": "c1", "name": name, "arguments": json.dumps({key: [order, patch][len(requests) - 1]})}
                else:
                    item = {"type": "message", "id": "m1", "role": "assistant",
                            "content": [{"type": "output_text", "text": "pretend answer"}]}
                usage = {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for e in ({"type": "response.created", "response": {"id": "r"}}, {"type": "response.output_item.done", "item": item},
                          {"type": "response.completed", "response": {"id": "r", "usage": usage}}):
                    self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), PretendGpt)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        real = os.path.realpath(shutil.which("codex"))
        provider = (f'{{name="pretend",base_url="http://127.0.0.1:{server.server_port}/v1",wire_api="responses",'
                    'requires_openai_auth=false}')
        with open(self.bin + "/codex", "w") as f:  # same command as always, sent to the pretend GPT
            f.write(f"""#!{sys.executable}
import os, sys
real, provider = {real!r}, {provider!r}
args = [x.replace('{{":root"="read"', '{{":root"="read","' + real + '"="read"', 1) for x in sys.argv[2:]]
os.execv(real, [real, "exec", "-c", "model_provider=pretend", "-c", "model_providers.pretend=" + provider] + args)
""")
        rc, out, err = self.ask("gpt", "--dir", self.proj, "--timeout", "50", "--model", "pretend-1", "hi", MY_API_KEY="k")
        self.assertEqual(rc, 0, out + err)
        self.assertIn("pretend answer", out)
        result = json.dumps([x for x in requests[2]["input"] if x.get("type") == "function_call_output"])
        self.assertIn("CONTENT", result)
        self.assertIn("END", result)
        self.assertIn("git version", result)
        for bad in ("HUSH", "Desktop", "MY_API_KEY", "FAKE_LOG"):
            self.assertNotIn(bad, result)
        self.assertFalse(os.path.exists(self.proj + "/made.txt"))
        self.assertFalse(os.path.exists(self.proj + "/patched.txt"))
        self.assertFalse(os.path.exists("/tmp/ask-ai-w"))
        self.assertFalse(os.path.exists(self.t + "/HOOK"))
        if os.environ.get("SHOW"):
            print(result, sorted(x.get("name") or x.get("type") for x in requests[0]["tools"]))


if __name__ == "__main__":
    unittest.main()
