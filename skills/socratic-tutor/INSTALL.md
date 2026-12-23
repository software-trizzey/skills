# Install Socratic Tutor

Use the same [SKILL.md](SKILL.md) on every platform. If you already installed the
older ChatGPT-specific version, replace or disable it before enabling this one.

## Codex, Claude Code, OpenCode, and Pi

Copy the `socratic-tutor` directory into one of the locations for your tool.
Keep the filename `SKILL.md` and the folder name `socratic-tutor`.

| Tool | Personal skills directory | Project skills directory | Invoke |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/build-skills) | `~/.agents/skills/` | `.agents/skills/` | `$socratic-tutor` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` | `/socratic-tutor` |
| [OpenCode](https://opencode.ai/docs/skills) | `~/.config/opencode/skills/` | `.opencode/skills/` | `@socratic-tutor` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) | `~/.agents/skills/` | `.agents/skills/` | `/skill:socratic-tutor` |

Codex, OpenCode, and Pi can share the same copy under `~/.agents/skills/`.
You only need one copy in the locations a tool searches.

## ChatGPT and Claude chat

- **ChatGPT:** If your account has [custom Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt),
  open **Plugins → Skills → Add → Create with editor**. Use `socratic-tutor`
  as the name and copy the description and instructions from `SKILL.md`.
  Save the skill, then select it with `@` in chat.
- **Claude:** Follow the [custom skill upload instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude).
  Zip the `socratic-tutor` folder with `SKILL.md` inside, upload it, and enable it.

If your chat app doesn't offer custom skills, paste the contents of `SKILL.md`
into a new conversation and ask: “Use Socratic Tutor to teach me [topic].”

## Save or resume progress

Tutoring works without storage. To continue later, ask for a Markdown learning
record and save it somewhere you control. In an agent that can write files,
you can instead designate a path and ask it to update the record there.

To resume in any agent, attach or paste the record or supply its path if the
agent can read it. Say: “Resume Socratic Tutor from this record and continue
with the pending exercise.” In ChatGPT or Claude, you can keep the record in
your project's files if available, and replace or reattach it when progress
changes. If the agent can't update the stored copy, ask for the updated Markdown
in chat and save it yourself.
