<div align="center">

# Skills

### Reusable Agent Skills following the open standard.

A personal collection of Agent Skills by [Alec Xu](https://github.com/xvvhang), compatible with Antigravity, Claude Code, Codex, OpenCode, and `npx skills`.

[Skills](#skills) · [Installation](#installation) · [Creating a Skill](#creating-a-skill) · [Structure](#repository-structure)

</div>

---

## Skills

| Skill | Purpose | Template |
| --- | --- | --- |
| [repository-bootstrap](skills/repository-bootstrap/SKILL.md) | Set up new repositories or assess and maintain existing ones for coding agents. Covers project structure, documentation, local development, and isolated verification. | [Project parameters](skills/repository-bootstrap/assets/project-parameters.yaml) |

## Installation

### Using `npx skills`

Use the [Skills CLI](https://github.com/vercel-labs/skills) to install published skills.

```bash
# Interactive install (project scope)
npx skills add xvvhang/skills

# Install a single skill
npx skills add xvvhang/skills --skill <skill-name>

# Install globally
npx skills add xvvhang/skills -g

# List available skills without installing
npx skills add xvvhang/skills --list
```

### Using the Local Installer

If you prefer not to use `npx`, clone this repository and run `./scripts/install.sh`:

```bash
git clone https://github.com/xvvhang/skills.git
cd skills

# List available skills
./scripts/install.sh --list

# Install all skills to the current project (.agents/skills)
./scripts/install.sh

# Install a specific skill globally for a target agent
./scripts/install.sh --agent antigravity --scope global --skill <skill-name>

# Symlink instead of copying
./scripts/install.sh --agent claude --scope project --symlink
```

| `--agent` | Project Scope (`--scope project`) | Global Scope (`--scope global`) |
| --- | --- | --- |
| `agents` (default) | `./.agents/skills` | `~/.agents/skills` |
| `antigravity` | `./.agents/skills` | `~/.gemini/config/skills` |
| `claude` | `./.claude/skills` | `~/.claude/skills` |
| `codex` | `./.agents/skills` | `~/.codex/skills` |
| `opencode` | `./.opencode/skills` | `~/.config/opencode/skills` |

You can also pass `--target <dir>` to override the destination directory.

## Creating a Skill

```bash
# Create skills/<skill-name>/SKILL.md from templates/SKILL.md.tmpl
./scripts/new-skill.sh <skill-name>

# Include optional scripts/, references/, and assets/ subdirectories
./scripts/new-skill.sh <skill-name> --with-dirs

# Validate all skills against the Agent Skills specification
python3 scripts/validate-skills.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for frontmatter rules and authoring guidelines.

## Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── validate.yml     # CI validation for pull requests and pushes to main
├── scripts/
│   ├── install.sh           # Local installer for supported agent directories
│   ├── new-skill.sh         # Scaffold a new skill from the template
│   └── validate-skills.py   # Pure-Python validator (agentskills.io spec)
├── skills/
│   └── repository-bootstrap/  # Repository assessment and setup
├── templates/
│   └── SKILL.md.tmpl        # Frontmatter and section template
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Specification & License

- Format specification: [agentskills.io/specification](https://agentskills.io/specification)
- License: [MIT](LICENSE) © 2026 Alec Xu
