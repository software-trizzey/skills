# Install QA Report

Copy the `qa-report` directory into a skills location your agent reads. Keep
the folder name `qa-report` and the filename `SKILL.md`.

## Requirements

- An agent that can follow `SKILL.md` and run local commands.
- `python3` for report generation.
- For annotated screenshots, [`uv`](https://docs.astral.sh/uv/), which installs
  Pillow for the script on first run. Without `uv`, use a `python3` environment
  with Pillow 10.1 or later.
- Optional: [`gh`](https://cli.github.com/) for publishing a report into a pull
  request body. Your version must support `gh pr edit --attach`.
- Optional for browser steps: [`agent-browser`](https://github.com/vercel-labs/agent-browser).
  The skill uses `agent-browser` by default, but you can use another browser or
  automation tool that can navigate, inspect state, and capture screenshots.

## Install

| Tool | Personal skills directory | Project skills directory | Invoke |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/build-skills) | `~/.agents/skills/` | `.agents/skills/` | `$qa-report` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` | `/qa-report` |
| [OpenCode](https://opencode.ai/docs/skills) | `~/.config/opencode/skills/` | `.opencode/skills/` | `@qa-report` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) | `~/.agents/skills/` | `.agents/skills/` | `/skill:qa-report` |

Codex, OpenCode, and Pi can share the same copy under `~/.agents/skills/`.

## Notes

- To use Playwright, MCP browser tools, or another browser runner instead of
  `agent-browser`, name it in your request or in your project's agent
  instructions, such as `AGENTS.md`: “Use Playwright for QA reports.”
- Publishing to a PR uploads images with `gh pr edit --attach`. Review screenshots
  for secrets or personal data before publishing.
