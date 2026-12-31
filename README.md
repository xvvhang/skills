<div align="center">

# Skills

### Reusable Agent Skills following the open standard.

Compatible with Antigravity, Claude Code, Codex, OpenCode, and `npx skills`.

[Skills](#skills-1) · [Installation](#installation) · [Creating a Skill](#creating-a-skill) · [Structure](#repository-structure)

</div>

---

## Skills

| Skill | Purpose | Template |
| --- | --- | --- |
| [repository-bootstrap](skills/repository-bootstrap/SKILL.md) | Scaffolds new repositories and improves `AGENTS.md`, local setup, and verification scripts in existing ones. | [Project parameters](skills/repository-bootstrap/assets/project-parameters.yaml) |
| [capy](skills/capy/SKILL.md) | Checks scope and acceptance criteria, then iterates through implementation, verification, and fixes until the task is complete or blocked. | — |
| [spec-alignment](skills/spec-alignment/SKILL.md) | Checks expected behavior against the PRD when a request arrives or a conflict surfaces, and determines whether a reported bug needs a fix. | — |
| [design-principles](skills/design-principles/SKILL.md) | Scopes changes and rework in existing code and identifies effects on schemas, API contracts, and other services. | — |
| [verify-and-evidence](skills/verify-and-evidence/SKILL.md) | Uses repository checks to reproduce bugs and verify changes, requires evidence and cleanup, and stops repeated failed fixes. | — |
| [commit-zh](skills/commit-zh/SKILL.md) | Writes and validates Git commit messages using English type prefixes (with `doc:` for docs) and concise Chinese descriptions. | — |

Use `capy` for end-to-end implementation. It coordinates `spec-alignment`, `design-principles`, and `verify-and-evidence` as needed. If a decision affects only part of the work, the agent asks for clarification and continues independent tasks within the agreed scope.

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

# Install the four runtime skills globally
./scripts/install.sh --scope global --skill capy --skill spec-alignment --skill design-principles --skill verify-and-evidence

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
│   ├── capy/                  # Autonomous development and verification loop
│   ├── commit-zh/             # Chinese Git commit message conventions
│   ├── design-principles/     # Change scope and compatibility
│   ├── repository-bootstrap/  # Repository assessment and setup
│   ├── spec-alignment/        # Requirements and bug triage
│   └── verify-and-evidence/   # Verification and failure handling
├── templates/
│   └── SKILL.md.tmpl        # Frontmatter and section template
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Specification & License

- Format specification: [agentskills.io/specification](https://agentskills.io/specification)
- License: [MIT](LICENSE)
