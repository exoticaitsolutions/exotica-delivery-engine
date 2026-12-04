# Claude Code project kit

The runner copies this kit into every generated project, so all ADE projects
get the same guardrails and know-how.

```
base/.claude/                 every project
  settings.json               allow-list, deny rules, guard hook registration
  hooks/guard_bash.py         blocks .env access, cloud CLIs, push, network calls
  skills/open-questions/      what to decide vs. record in OPEN_QUESTIONS.md
stacks/<stack>/               one folder per stack
  settings.json               extra allow rules, passed with --settings
  .claude/skills/...          stack-specific skills
```

Stacks today: `python-fastapi` (skills: `fastapi-endpoint`, `alembic-migration`).

## Adding a stack

1. Create `stacks/<name>/settings.json` with the build and test commands the
   stack needs, for example `Bash(npm run test:*)`.
2. Add skills under `stacks/<name>/.claude/skills/<skill>/SKILL.md`.
3. Run the runner with `ADE_STACK=<name>`.

## Changing the kit

Everything here ends up in client repos. Keep deny rules broad and allow rules
narrow. After editing the hook, check it still blocks:

```bash
echo '{"tool_input":{"command":"cat .env"}}' | python3 base/.claude/hooks/guard_bash.py; echo $?   # expect 2
```

Later step: package this kit as a Claude Code plugin so projects install and
update it instead of getting a copy.
