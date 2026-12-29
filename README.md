# AI Team Up

Use Claude Code, Codex and Antigravity as one team, and start from any of them:

1. **Same rules.** You write how you like to work once, and all three read it in every project.
2. **Same notes.** All three read and update one set of notes in your project, so you can stop in one app and carry on in another.
3. **They call each other.** Ask Claude, GPT and Gemini the same question from the app you are in, and get one combined answer: what they agree on, where
   they differ, and what to do. You can also give each one a part of a job.

It uses the apps and plans you already have. Two of the three are enough to start.

## Set it up once
> /ai-team-up setup

Your agent shows you every file it would create, link or change, and waits for your yes. Say "undo the ai-team-up setup" to go back. That also ends the shared
rules in every project, so to go back in one project only, say "undo the ai-team-up setup in this project only". Your notes stay either way.

| What | Where |
|---|---|
| Your rules, the one file you edit | `~/.agents/AGENTS.md`, or the file you already share between apps |
| How the apps find them | `~/.claude/CLAUDE.md` loads it with one line. `~/.codex/AGENTS.md` and `~/.gemini/AGENTS.md` link to it |
| This project's instructions | `AGENTS.md`, and a `CLAUDE.md` that loads it with one line |
| This project's notes | `memory/MEMORY.md`, and more files beside it when needed |
| This skill, for all three | `~/.claude/skills` and `~/.agents/skills` |

- **It is instructions, not a program.** Your agent makes the changes with its own file tools, following
  [SKILL.md](skills/ai-team-up/SKILL.md). Read the plan before you say yes.
- **You already have rules?** Several files that differ are joined into one text, which you see and agree first.
- **Run it once in each project** where you want shared notes. The rules part is only needed once.
- **Project in git?** It asks if the notes should stay on your computer or be shared with the project. `AGENTS.md` and `CLAUDE.md` are normally committed.
- **Project not in git?** Start each app in that exact folder.
- **Backups** of anything it changes, and a list of the changes, go in `~/.agents/ai-team-up/backups/`. They hold the full text of your rules, so if your home folder is
  tracked by git, keep that folder out of it.
- **All three companies' apps read these rules and notes.** Keep passwords and private details out. It should stop at lines that look like a password, but it can miss some.
- **Rules and notes are not locks.** The apps usually follow them, but one can forget to update the notes. Then say "update the notes".
- **With [memory-index](https://github.com/49tabsopen/memory-index):** both use the same `memory/` folder. This skill shares it between the apps, that one keeps it
  tidy. You do not need both.

## Ask the team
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
One of the two is enough: the setup can add the other, as a link.

**Update:** run `git pull`, then only the copy command you used before. A place that the setup linked is updated with it, and copying onto that link fails.

**3.** Start a new session and type `/ai-team-up setup`, in Codex `$ai-team-up setup`. Or say "use ai-team-up to check my setup" to only see which apps are
ready. It never installs an app or signs in for you.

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

The setup was tested on 29 December 2026 on one Mac, in a pretend home folder. Codex did all of it: plan, setup and undo. Claude Code and Antigravity made
the plan, then stopped because the test could not answer their permission questions, so expect to approve a few files there. How each app finds the rules
is documented by its maker: [Claude Code](https://code.claude.com/docs/en/memory), [Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md),
[Antigravity](https://antigravity.google/docs/rules).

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
Say "undo the ai-team-up setup" first, in each project you set up, then delete `ai-team-up` from `~/.claude/skills` and `~/.agents/skills`.

MIT licence.
