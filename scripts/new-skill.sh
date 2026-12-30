#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMPLATE_FILE="${REPO_ROOT}/templates/SKILL.md.tmpl"
SKILLS_DIR="${REPO_ROOT}/skills"

usage() {
  cat <<'EOF'
Usage: ./scripts/new-skill.sh <skill-name> [--with-dirs]

Scaffold a new Agent Skill from templates/SKILL.md.tmpl under skills/<skill-name>/.

Options:
  --with-dirs  Also create scripts/, references/, and assets/ subdirectories
  -h, --help   Show this help message
EOF
}

SKILL_NAME=""
WITH_DIRS=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --with-dirs)
      WITH_DIRS=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    -*)
      echo "Error: unknown option '$1'" >&2
      usage >&2
      exit 1
      ;;
    *)
      if [[ -n "${SKILL_NAME}" ]]; then
        echo "Error: expected a single <skill-name>, got extra argument '$1'" >&2
        usage >&2
        exit 1
      fi
      SKILL_NAME="$1"
      shift
      ;;
  esac
done

if [[ -z "${SKILL_NAME}" ]]; then
  echo "Error: <skill-name> is required." >&2
  usage >&2
  exit 1
fi

if (( ${#SKILL_NAME} > 64 )); then
  echo "Error: skill name '${SKILL_NAME}' exceeds 64 characters." >&2
  exit 1
fi

if [[ ! "${SKILL_NAME}" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  echo "Error: invalid skill name '${SKILL_NAME}'." >&2
  echo "Use lowercase letters, numbers, and single hyphens only (no leading, trailing, or consecutive hyphens)." >&2
  exit 1
fi

if [[ ! -f "${TEMPLATE_FILE}" ]]; then
  echo "Error: template file not found: ${TEMPLATE_FILE}" >&2
  exit 1
fi

TARGET_DIR="${SKILLS_DIR}/${SKILL_NAME}"
if [[ -e "${TARGET_DIR}" ]]; then
  echo "Error: skill directory already exists: ${TARGET_DIR}" >&2
  exit 1
fi

TITLE="$(python3 -c 'import sys; print(" ".join(part.capitalize() for part in sys.argv[1].split("-")))' "${SKILL_NAME}")"

mkdir -p "${TARGET_DIR}"
sed \
  -e "s|{{SKILL_NAME}}|${SKILL_NAME}|g" \
  -e "s|{{SKILL_TITLE}}|${TITLE}|g" \
  "${TEMPLATE_FILE}" > "${TARGET_DIR}/SKILL.md"

if [[ "${WITH_DIRS}" == true ]]; then
  mkdir -p "${TARGET_DIR}/scripts" "${TARGET_DIR}/references" "${TARGET_DIR}/assets"
  touch "${TARGET_DIR}/scripts/.gitkeep" "${TARGET_DIR}/references/.gitkeep" "${TARGET_DIR}/assets/.gitkeep"
fi

echo "Created skill: skills/${SKILL_NAME}/SKILL.md"
if [[ "${WITH_DIRS}" == true ]]; then
  echo "Created directories: scripts/, references/, assets/"
fi
echo ""
echo "Next steps:"
echo "  1. Edit skills/${SKILL_NAME}/SKILL.md and update the description and instructions."
echo "  2. Validate with: python3 scripts/validate-skills.py"
echo "  3. List it in README.md under ## Skills when ready."
