# Contributing Skills

Every skill in this repository lives under `skills/<skill-name>/` and follows the open [Agent Skills specification](https://agentskills.io/specification).

## Directory Layout

```text
skills/<skill-name>/
├── SKILL.md          # Required: YAML frontmatter + Markdown instructions
├── scripts/          # Optional: executable helper scripts
├── references/       # Optional: detailed documentation loaded on demand
└── assets/           # Optional: templates or static resources
```

Do not place any file named `SKILL.md` outside `skills/<skill-name>/` (for example, keep templates as `*.tmpl`), so discovery tools only detect real skills.

## Creating a New Skill

1. Scaffold the directory from `templates/SKILL.md.tmpl`:

   ```bash
   ./scripts/new-skill.sh <skill-name>
   # or include scripts/, references/, and assets/
   ./scripts/new-skill.sh <skill-name> --with-dirs
   ```

2. Edit `skills/<skill-name>/SKILL.md` with clear, third-person trigger guidance in `description` and concise, actionable instructions in the body.
3. Keep `SKILL.md` focused (recommended under 500 lines) and move bulky reference material into `references/`.
4. Validate locally before committing:

   ```bash
   python3 scripts/validate-skills.py
   # optionally fail on warnings as well
   python3 scripts/validate-skills.py --strict
   ```

5. Add a row for the skill under `## Skills` in [README.md](README.md).

## Frontmatter Rules

| Field | Required | Constraints |
| --- | --- | --- |
| `name` | Yes | 1–64 chars, lowercase `a-z`, `0-9`, single hyphens (`-`), no leading/trailing/consecutive hyphens, must match folder name, unique across the repo |
| `description` | Yes | 1–1024 non-empty chars describing what the skill does and when to trigger it |
| `license` | No | Non-empty string (e.g. `MIT`) |
| `compatibility` | No | 1–500 chars describing environment requirements |
| `metadata` | No | Mapping from string keys to string values (quote version strings like `"0.1.0"`) |
| `allowed-tools` | No | Non-empty space-separated string of pre-approved tools (experimental) |
