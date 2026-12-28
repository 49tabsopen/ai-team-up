# AI Team Up

Ask Claude, GPT and Gemini the same question from the AI agent you already use, and get one combined answer: what they agree on, where they
differ, and what to do. You can also give each one a part of a job.

It works from Claude Code, Codex and Antigravity, with the apps and plans you already have. One of the others is enough to start.

## Use it
> /ai-team-up Should a small booking app start with SQLite or Postgres?

> Ask GPT and Gemini to review the plan in docs/launch, then tell me where they disagree

> Ask Gemini to watch the video in my review folder and tell me what is hard to read

In Claude Code and Antigravity you can also type `/ai-team-up`, in Codex `$ai-team-up`.

## Install
**1.** Get this folder:
```
git clone https://github.com/49tabsopen/ai-team-up && cd ai-team-up
```
**2.** Copy the skill to where your agent looks for it:
```
# Claude Code
mkdir -p ~/.claude/skills && cp -R skills/ai-team-up ~/.claude/skills/

# Codex and Antigravity (both read this folder)
mkdir -p ~/.agents/skills && cp -R skills/ai-team-up ~/.agents/skills/
```
**3.** Start a new session and say "use ai-team-up to check my setup". It lists what is ready and what is missing. It never installs anything or signs in
for you.

## What you need
- A Mac with Python 3.9 or later (`python3 --version`). Linux should work too. On Windows, use it inside
  [WSL](https://learn.microsoft.com/windows/wsl/install), with the AI apps installed and signed in there.
- At least two of these three, one of them the agent you work in:

| AI | App | Install | Sign in |
|---|---|---|---|
| Claude | Claude Code | [official steps](https://code.claude.com/docs/en/setup) | `claude auth login` |
| GPT | Codex CLI | [official steps](https://learn.chatgpt.com/docs/cli) | `codex login` |
| Gemini | Antigravity CLI | [official steps](https://antigravity.google/docs/cli/getting-started) | `agy login` |

Tested with Claude Code 2.1.358, Codex 0.180.0 and Antigravity CLI 1.5.30. All three were tested with
real answers. A much older app may stop with an error: update it.

## What it runs, sends and uses
- **Runs:** one script, `scripts/ask-ai`, which starts the official `claude`, `codex` and `agy` apps. It never reads or stores your sign-ins.
- **Sends:** your question, and any file a helper opens, goes to OpenAI (GPT), Google (Gemini) and Anthropic (Claude). On personal plans they may
  use it to improve their AI, depending on your settings: [OpenAI](https://help.openai.com/en/articles/5722486),
  [Google](https://antigravity.google/terms), [Anthropic](https://code.claude.com/docs/en/data-usage). Do not send work you are not allowed to share.
- **Uses:** each question counts towards your own plan limit with that company, or your bill if the app uses an API key.
- **Asks first:** your agent asks before running the script, unless you have told it not to ask. Codex and Antigravity ask because the helpers need the
  internet.

## What helpers can and cannot do
- They cannot edit files, and they cannot call more helpers.
- They get no project files unless a folder is chosen, and then only that folder. GPT and Gemini also get your own standing instructions for those
  apps, such as `~/.codex/AGENTS.md`. Your home folder, hidden folders in it such as `~/.ssh`, and the whole disk are refused.
- GPT reads files by running commands, inside its app's sandbox: no writing, no internet. Those commands can also see general system files and settings,
  such as `/etc`, but not your home folder, apps, logs or temporary files. What they print goes to OpenAI. Claude and Gemini cannot run commands.
- Files with common names for passwords and keys are blocked, such as `.env`, `*.pem`, `id_rsa`, `credentials.json`, `passwords.txt` and `.ssh`. The full list is
  at the top of `scripts/ask-ai`. A password in a file with an ordinary name is not noticed.
- Web search and your chosen folder cannot be used together, so a bad web page cannot trick a helper into sending your project out. With web search on,
  GPT can still see general system files.
- These limits rely on the three apps enforcing them, and an update could change that. `python3 tests/test_ask_ai.py` checks this tool without using any
  plan limit.

## Models
Each app picks its own model. For GPT, your saved Codex settings are skipped, so it uses Codex's own default. To choose, say "use MODEL for GPT". If your
plan does not include a model, the message says so and how to see the choices.

## Use it without an agent
```
~/.claude/skills/ai-team-up/scripts/ask-ai gpt,gemini 'Name three risks of this plan'
```
(or `~/.agents/skills/...`, if you copied it there.) `ask-ai --help` lists the options.

## Is this allowed?
Checked on 28 December 2026. Rules change, so look again if you rely on this.
- **Codex:** OpenAI documents [running it from scripts](https://learn.chatgpt.com/docs/non-interactive-mode) with your saved sign-in.
- **Antigravity:** Google's [terms](https://antigravity.google/terms) allow the unmodified app in headless mode and "calling it as a tool or subagent from
  another harness". Sharing one account between people is not allowed.
- **Claude Code:** Anthropic documents [running it from scripts](https://code.claude.com/docs/en/headless). Its
  [rules](https://code.claude.com/docs/en/legal-and-compliance) expect ordinary, individual use on a personal plan.

Not made or endorsed by Anthropic, OpenAI or Google.

## Remove
Delete the `ai-team-up` folder from `~/.claude/skills` or `~/.agents/skills`.

MIT licence.
