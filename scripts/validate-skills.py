#!/usr/bin/env python3
"""Validate Agent Skills under skills/ against the agentskills.io specification.

Uses PyYAML when installed, and falls back to a strict stdlib YAML frontmatter
parser so validation works with Python 3.12 alone.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore[import-untyped]
except ImportError:
    yaml = None

NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ALLOWED_TOP_LEVEL_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_COMPATIBILITY_LENGTH = 500
RECOMMENDED_MAX_LINES = 500
KEY_VALUE_PATTERN = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
BLOCK_HEADER_PATTERN = re.compile(r"^([>|])([+-]?\d*|\d*[+-]?)$")


class FrontmatterError(ValueError):
    """Raised when SKILL.md frontmatter cannot be parsed."""


def _strip_inline_comment(value: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(value):
        if escaped:
            escaped = False
            continue
        if in_double and ch == "\\":
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or value[idx - 1].isspace():
                return value[:idx].rstrip()
    return value.rstrip()


def _parse_double_quoted(raw: str) -> str:
    out: list[str] = []
    idx = 1
    while idx < len(raw):
        ch = raw[idx]
        if ch == "\\":
            idx += 1
            if idx >= len(raw):
                raise FrontmatterError("Unterminated escape sequence in double-quoted string.")
            esc = raw[idx]
            mapping = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
            out.append(mapping.get(esc, "\\" + esc))
        elif ch == '"':
            trailing = raw[idx + 1 :].strip()
            if trailing:
                raise FrontmatterError(f"Unexpected trailing characters after quoted string: {trailing!r}")
            return "".join(out)
        else:
            out.append(ch)
        idx += 1
    raise FrontmatterError("Unterminated double-quoted string.")


def _parse_single_quoted(raw: str) -> str:
    out: list[str] = []
    idx = 1
    while idx < len(raw):
        ch = raw[idx]
        if ch == "'":
            if idx + 1 < len(raw) and raw[idx + 1] == "'":
                out.append("'")
                idx += 2
                continue
            trailing = raw[idx + 1 :].strip()
            if trailing:
                raise FrontmatterError(f"Unexpected trailing characters after quoted string: {trailing!r}")
            return "".join(out)
        out.append(ch)
        idx += 1
    raise FrontmatterError("Unterminated single-quoted string.")


def _parse_scalar(raw: str) -> Any:
    cleaned = _strip_inline_comment(raw).strip()
    if not cleaned:
        return None
    if cleaned.startswith('"'):
        return _parse_double_quoted(cleaned)
    if cleaned.startswith("'"):
        return _parse_single_quoted(cleaned)
    if cleaned == "{}":
        return {}
    if cleaned.startswith("[") or cleaned.startswith("{"):
        raise FrontmatterError(f"Unsupported flow collection in frontmatter: {cleaned!r}")

    lower = cleaned.lower()
    if lower in {"null", "~"}:
        return None
    if lower == "true":
        return True
    if lower == "false":
        return False
    if re.fullmatch(r"[+-]?\d+", cleaned):
        return int(cleaned)
    if re.fullmatch(r"[+-]?\d+\.\d+", cleaned):
        return float(cleaned)
    return cleaned


def _parse_block_scalar(lines: list[str], start_idx: int, header: str, parent_indent: int) -> tuple[str, int]:
    match = BLOCK_HEADER_PATTERN.fullmatch(header)
    if not match:
        raise FrontmatterError(f"Invalid block scalar header: {header!r}")

    style = match.group(1)
    indicator = match.group(2)
    chomp = "clip"
    explicit_indent: int | None = None
    for ch in indicator:
        if ch == "-":
            chomp = "strip"
        elif ch == "+":
            chomp = "keep"
        elif ch.isdigit():
            val = int(ch)
            if val == 0:
                raise FrontmatterError(f"Invalid indentation indicator '0' in block scalar header: {header!r}")
            explicit_indent = parent_indent + val

    collected: list[str] = []
    idx = start_idx
    detected_indent = explicit_indent

    while idx < len(lines):
        line = lines[idx]
        if not line.strip():
            collected.append("")
            idx += 1
            continue
        indent = len(line) - len(line.lstrip(" "))
        if detected_indent is None:
            if indent <= parent_indent:
                break
            detected_indent = indent
        elif indent < detected_indent:
            break
        collected.append(line[detected_indent:])
        idx += 1

    # Split trailing empty lines to apply YAML chomping rules.
    trailing_blanks = 0
    while collected and collected[-1] == "":
        collected.pop()
        trailing_blanks += 1

    if not collected:
        return ("\n" * trailing_blanks if chomp == "keep" else ""), idx

    if style == "|":
        text = "\n".join(collected)
    else:
        paragraphs: list[str] = []
        current_para: list[str] = []
        for entry in collected:
            if entry == "":
                if current_para:
                    paragraphs.append(" ".join(current_para))
                    current_para = []
                paragraphs.append("")
            else:
                current_para.append(entry)
        if current_para:
            paragraphs.append(" ".join(current_para))

        out_parts: list[str] = []
        for pos, part in enumerate(paragraphs):
            if part == "":
                out_parts.append("\n")
            else:
                if pos > 0 and paragraphs[pos - 1] != "":
                    out_parts.append("\n")
                out_parts.append(part)
        text = "".join(out_parts)

    if chomp == "strip":
        return text, idx
    if chomp == "keep":
        return text + "\n" * (trailing_blanks + 1), idx
    return text + "\n", idx


def _parse_frontmatter_stdlib(raw_yaml: str) -> dict[str, Any]:
    lines = raw_yaml.splitlines()
    result: dict[str, Any] = {}
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            idx += 1
            continue

        indent = len(line) - len(line.lstrip(" "))
        if indent != 0 or line.startswith("\t"):
            raise FrontmatterError(f"Unexpected indentation on frontmatter line {idx + 1}: {line!r}")

        match = KEY_VALUE_PATTERN.match(stripped)
        if not match:
            raise FrontmatterError(f"Invalid YAML frontmatter line {idx + 1}: {line!r}")

        key = match.group(1)
        rest = match.group(2).strip()
        if key in result:
            raise FrontmatterError(f"Duplicate frontmatter key: {key!r}")

        if rest and not rest.startswith("#"):
            rest_no_comment = _strip_inline_comment(rest).strip()
            if BLOCK_HEADER_PATTERN.fullmatch(rest_no_comment):
                value, idx = _parse_block_scalar(lines, idx + 1, rest_no_comment, parent_indent=0)
                result[key] = value
                continue
            result[key] = _parse_scalar(rest)
            idx += 1
            continue

        # Check for a 1-level nested mapping (for example, metadata:).
        nested: dict[str, Any] = {}
        next_idx = idx + 1
        nested_indent: int | None = None
        saw_child = False

        while next_idx < len(lines):
            child_line = lines[next_idx]
            child_stripped = child_line.strip()
            if not child_stripped or child_stripped.startswith("#"):
                next_idx += 1
                continue
            if child_line.startswith("\t"):
                raise FrontmatterError(f"Tabs are not allowed for indentation on line {next_idx + 1}.")
            child_indent = len(child_line) - len(child_line.lstrip(" "))
            if child_indent == 0:
                break
            saw_child = True
            if nested_indent is None:
                nested_indent = child_indent
            elif child_indent != nested_indent:
                raise FrontmatterError(f"Inconsistent indentation under {key!r} on line {next_idx + 1}.")

            child_match = KEY_VALUE_PATTERN.match(child_stripped)
            if not child_match:
                raise FrontmatterError(f"Expected 'key: value' mapping entry under {key!r} on line {next_idx + 1}.")
            child_key = child_match.group(1)
            child_rest = child_match.group(2).strip()
            if child_key in nested:
                raise FrontmatterError(f"Duplicate nested key {child_key!r} under {key!r}.")

            child_no_comment = _strip_inline_comment(child_rest).strip()
            if BLOCK_HEADER_PATTERN.fullmatch(child_no_comment):
                child_val, next_idx = _parse_block_scalar(lines, next_idx + 1, child_no_comment, parent_indent=child_indent)
                nested[child_key] = child_val
                continue

            nested[child_key] = _parse_scalar(child_rest)
            next_idx += 1

        result[key] = nested if saw_child else None
        idx = next_idx

    return result


def parse_skill_document(content: str) -> tuple[dict[str, Any], str]:
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0] != "---":
        raise FrontmatterError("SKILL.md must start with YAML frontmatter delimited by '---'.")

    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            closing_idx = idx
            break

    if closing_idx is None:
        raise FrontmatterError("Missing closing '---' delimiter for YAML frontmatter.")

    raw_yaml = "\n".join(lines[1:closing_idx])
    body = "\n".join(lines[closing_idx + 1 :])

    if yaml is not None:
        try:
            parsed = yaml.safe_load(raw_yaml)
        except Exception as exc:  # pragma: no cover - PyYAML may be absent
            raise FrontmatterError(f"Invalid YAML frontmatter: {exc}") from exc
        if parsed is None:
            data: dict[str, Any] = {}
        elif isinstance(parsed, dict):
            data = parsed
        else:
            raise FrontmatterError("YAML frontmatter must be a mapping.")
    else:
        data = _parse_frontmatter_stdlib(raw_yaml)

    return data, body


def validate_skill_dir(skill_dir: Path) -> tuple[str | None, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    dir_name = skill_dir.name

    try:
        entries = os.listdir(skill_dir)
    except OSError as exc:
        return None, [f"Cannot read directory: {exc}"], []

    if "SKILL.md" not in entries:
        lower_matches = [entry for entry in entries if entry.lower() == "skill.md"]
        if lower_matches:
            errors.append(f"Found {lower_matches[0]!r}, but filename must be exact uppercase 'SKILL.md'.")
        else:
            errors.append("Missing required 'SKILL.md' file.")
        return None, errors, warnings

    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        errors.append("'SKILL.md' exists but is not a regular file.")
        return None, errors, warnings

    try:
        content = skill_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"Failed to read SKILL.md as UTF-8: {exc}")
        return None, errors, warnings

    line_count = len(content.splitlines())
    if line_count > RECOMMENDED_MAX_LINES:
        warnings.append(
            f"SKILL.md has {line_count} lines (recommended max is {RECOMMENDED_MAX_LINES}); "
            "consider moving detailed docs into references/."
        )

    try:
        frontmatter, body = parse_skill_document(content)
    except FrontmatterError as exc:
        errors.append(str(exc))
        return None, errors, warnings

    if not body.strip():
        errors.append("Markdown body after frontmatter must not be empty.")

    for key in frontmatter:
        if key not in ALLOWED_TOP_LEVEL_KEYS:
            warnings.append(f"Unknown frontmatter field: {key!r}.")

    skill_name: str | None = None
    if "name" not in frontmatter or frontmatter["name"] is None:
        errors.append("Missing required frontmatter field 'name'.")
    elif not isinstance(frontmatter["name"], str):
        errors.append("Frontmatter field 'name' must be a string.")
    else:
        name = frontmatter["name"]
        skill_name = name
        if not (1 <= len(name) <= MAX_NAME_LENGTH):
            errors.append(f"Field 'name' length must be 1..{MAX_NAME_LENGTH} characters (got {len(name)}).")
        if not NAME_PATTERN.fullmatch(name):
            errors.append(
                f"Field 'name' ({name!r}) must contain only lowercase letters, digits, and single hyphens "
                "(no leading, trailing, or consecutive hyphens)."
            )
        if name != dir_name:
            errors.append(f"Field 'name' ({name!r}) must match directory name ({dir_name!r}).")

    if "description" not in frontmatter or frontmatter["description"] is None:
        errors.append("Missing required frontmatter field 'description'.")
    elif not isinstance(frontmatter["description"], str):
        errors.append("Frontmatter field 'description' must be a string.")
    else:
        description = frontmatter["description"].strip()
        if not description:
            errors.append("Frontmatter field 'description' must not be empty.")
        elif len(description) > MAX_DESCRIPTION_LENGTH:
            errors.append(
                f"Field 'description' length must be <= {MAX_DESCRIPTION_LENGTH} characters (got {len(description)})."
            )

    if "license" in frontmatter:
        lic = frontmatter["license"]
        if not isinstance(lic, str) or not lic.strip():
            errors.append("Frontmatter field 'license' must be a non-empty string.")

    if "compatibility" in frontmatter:
        compat = frontmatter["compatibility"]
        if not isinstance(compat, str):
            errors.append("Frontmatter field 'compatibility' must be a string.")
        else:
            compat_stripped = compat.strip()
            if not compat_stripped or len(compat_stripped) > MAX_COMPATIBILITY_LENGTH:
                errors.append(
                    f"Frontmatter field 'compatibility' must be 1..{MAX_COMPATIBILITY_LENGTH} characters "
                    f"(got {len(compat_stripped)})."
                )

    if "metadata" in frontmatter:
        metadata = frontmatter["metadata"]
        if not isinstance(metadata, dict):
            errors.append("Frontmatter field 'metadata' must be a string-to-string mapping.")
        else:
            for meta_key, meta_val in metadata.items():
                if not isinstance(meta_key, str) or not isinstance(meta_val, str):
                    errors.append(
                        f"Metadata entry {meta_key!r}: {meta_val!r} must map a string key to a string value."
                    )

    if "allowed-tools" in frontmatter:
        allowed_tools = frontmatter["allowed-tools"]
        if not isinstance(allowed_tools, str) or not allowed_tools.strip():
            errors.append("Frontmatter field 'allowed-tools' must be a non-empty string.")

    return skill_name, errors, warnings


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validate Agent Skills against the agentskills.io specification.")
    parser.add_argument(
        "--skills-dir",
        type=Path,
        default=repo_root / "skills",
        help="Path to the skills directory (default: <repo>/skills).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as validation failures.",
    )
    args = parser.parse_args()

    skills_dir: Path = args.skills_dir
    if not skills_dir.exists() or not skills_dir.is_dir():
        print(f"ERROR: skills directory does not exist: {skills_dir}", file=sys.stderr)
        return 1

    total_errors = 0
    total_warnings = 0
    skill_dirs: list[Path] = []

    for entry in sorted(skills_dir.iterdir(), key=lambda p: p.name):
        if entry.name.startswith("."):
            continue
        if entry.is_dir():
            skill_dirs.append(entry)
        else:
            print(f"ERROR: skills/{entry.name}: unexpected file directly inside skills/ (expected a subdirectory).")
            total_errors += 1

    if not skill_dirs:
        if total_errors:
            print(f"Validated 0 skill(s): {total_errors} error(s), {total_warnings} warning(s).")
            return 1
        print("No skills found in skills/ (0 skills validated).")
        return 0

    seen_names: dict[str, str] = {}
    for skill_dir in skill_dirs:
        skill_name, errors, warnings = validate_skill_dir(skill_dir)
        if skill_name is not None:
            if skill_name in seen_names:
                errors.append(f"Duplicate skill name {skill_name!r} (already used by skills/{seen_names[skill_name]}/).")
            else:
                seen_names[skill_name] = skill_dir.name

        for err in errors:
            print(f"ERROR: skills/{skill_dir.name}: {err}")
        for warn in warnings:
            print(f"WARN:  skills/{skill_dir.name}: {warn}")

        total_errors += len(errors)
        total_warnings += len(warnings)

    print(f"Validated {len(skill_dirs)} skill(s): {total_errors} error(s), {total_warnings} warning(s).")
    if total_errors > 0 or (args.strict and total_warnings > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
