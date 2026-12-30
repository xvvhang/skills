#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_DIR="${REPO_ROOT}/skills"

AGENT="agents"
SCOPE="project"
TARGET_OVERRIDE=""
USE_SYMLINK=false
LIST_ONLY=false
REQUESTED_SKILLS=()

usage() {
  cat <<'EOF'
Usage: ./scripts/install.sh [options]

Install skills from this repository into a local agent skills directory.

Options:
  --agent <name>    Target agent: agents, antigravity, claude, codex, opencode (default: agents)
  --scope <scope>   Install scope: project or global (default: project)
  --target <dir>    Custom destination directory (overrides --agent and --scope)
  --skill <name>    Install a specific skill (may be repeated; default: all skills)
  --symlink         Create symlinks instead of copying skill directories
  --list            List available skills in skills/ and exit
  -h, --help        Show this help message
EOF
}

resolve_target_dir() {
  if [[ -n "${TARGET_OVERRIDE}" ]]; then
    echo "${TARGET_OVERRIDE}"
    return 0
  fi

  case "${SCOPE}:${AGENT}" in
    project:agents|project:antigravity|project:codex)
      echo "${PWD}/.agents/skills"
      ;;
    project:claude)
      echo "${PWD}/.claude/skills"
      ;;
    project:opencode)
      echo "${PWD}/.opencode/skills"
      ;;
    global:agents)
      echo "${HOME}/.agents/skills"
      ;;
    global:antigravity)
      echo "${HOME}/.gemini/config/skills"
      ;;
    global:claude)
      echo "${HOME}/.claude/skills"
      ;;
    global:codex)
      echo "${HOME}/.codex/skills"
      ;;
    global:opencode)
      echo "${HOME}/.config/opencode/skills"
      ;;
    *)
      echo "Error: unsupported --scope '${SCOPE}' or --agent '${AGENT}'." >&2
      echo "Valid scopes: project, global" >&2
      echo "Valid agents: agents, antigravity, claude, codex, opencode" >&2
      exit 1
      ;;
  esac
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --agent)
      [[ $# -ge 2 ]] || { echo "Error: --agent requires a value." >&2; exit 1; }
      AGENT="$2"
      shift 2
      ;;
    --scope)
      [[ $# -ge 2 ]] || { echo "Error: --scope requires a value." >&2; exit 1; }
      SCOPE="$2"
      shift 2
      ;;
    --target)
      [[ $# -ge 2 ]] || { echo "Error: --target requires a value." >&2; exit 1; }
      TARGET_OVERRIDE="$2"
      shift 2
      ;;
    --skill)
      [[ $# -ge 2 ]] || { echo "Error: --skill requires a value." >&2; exit 1; }
      REQUESTED_SKILLS+=("$2")
      shift 2
      ;;
    --symlink)
      USE_SYMLINK=true
      shift
      ;;
    --list)
      LIST_ONLY=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown option '$1'" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ ! -d "${SKILLS_DIR}" ]]; then
  echo "Error: skills directory not found: ${SKILLS_DIR}" >&2
  exit 1
fi

AVAILABLE_SKILLS=()
while IFS= read -r entry; do
  base="$(basename "${entry}")"
  [[ "${base}" == .* ]] && continue
  if [[ -d "${entry}" ]]; then
    AVAILABLE_SKILLS+=("${base}")
  fi
done < <(find "${SKILLS_DIR}" -mindepth 1 -maxdepth 1 | sort)

if [[ ${#AVAILABLE_SKILLS[@]} -eq 0 ]]; then
  echo "No skills available in skills/ yet."
  exit 0
fi

if [[ "${LIST_ONLY}" == true ]]; then
  printf '%s\n' "${AVAILABLE_SKILLS[@]}"
  exit 0
fi

TO_INSTALL=()
if [[ ${#REQUESTED_SKILLS[@]} -eq 0 ]]; then
  TO_INSTALL=("${AVAILABLE_SKILLS[@]}")
else
  for req in "${REQUESTED_SKILLS[@]}"; do
    if [[ ! -d "${SKILLS_DIR}/${req}" ]]; then
      echo "Error: skill '${req}' not found in ${SKILLS_DIR}" >&2
      exit 1
    fi
    TO_INSTALL+=("${req}")
  done
fi

DEST_DIR="$(resolve_target_dir)"
mkdir -p "${DEST_DIR}"

for skill in "${TO_INSTALL[@]}"; do
  src="${SKILLS_DIR}/${skill}"
  dst="${DEST_DIR}/${skill}"
  rm -rf "${dst}"
  if [[ "${USE_SYMLINK}" == true ]]; then
    ln -s "${src}" "${dst}"
    echo "Linked ${skill} -> ${dst}"
  else
    cp -R "${src}" "${dst}"
    echo "Installed ${skill} -> ${dst}"
  fi
done
