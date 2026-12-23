#!/usr/bin/env python3
"""Validate skills and plugin manifest against Claude Code skill conventions.

Needs PyYAML (pip install pyyaml).
"""
import json, re, sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("ERROR: PyYAML is required. Run: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ALLOWED_KEYS = {
    "name", "description", "when_to_use", "argument-hint", "disable-model-invocation",
    "user-invocable", "allowed-tools", "model", "effort", "context", "agent", "hooks",
    "paths", "shell", "license", "metadata", "compatibility",
}
BOOL_KEYS = ("disable-model-invocation", "user-invocable")
RESERVED = ("anthropic", "claude")
KEBAB = r"[a-z0-9]+(-[a-z0-9]+)*"
errors = []


def err(path, msg):
    errors.append(f"{path.relative_to(ROOT)}: {msg}")


class UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects duplicate mapping keys instead of overwriting."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise yaml.YAMLError(f"duplicate key '{key}'")
            seen.add(key)
        return super().construct_mapping(node, deep)


def frontmatter(text):
    """Parse frontmatter as real YAML, as Claude Code does. Returns (dict, error)."""
    lines = text.lstrip("﻿").splitlines()
    if not lines or lines[0].rstrip() != "---":
        return None, "missing YAML frontmatter (file must start with '---')"
    end = next((i for i, l in enumerate(lines[1:], 1) if l.rstrip() == "---"), None)
    if end is None:
        return None, "frontmatter has no closing '---' line"
    try:
        data = yaml.load("\n".join(lines[1:end]), Loader=UniqueKeyLoader)
    except yaml.YAMLError as e:
        return None, f"frontmatter is not valid YAML: {str(e).splitlines()[0]}"
    if not isinstance(data, dict):
        return None, "frontmatter must be a non-empty YAML mapping"
    return data, None


readme = (ROOT / "README.md").read_text(encoding="utf-8")
dirs = sorted(p for p in SKILLS.iterdir() if p.is_dir() and not p.name.startswith((".", "_")))
if not dirs:
    err(SKILLS, "no skills found")

for d in dirs:
    f = d / "SKILL.md"
    if not f.exists():
        err(d, "missing SKILL.md")
        continue
    text = f.read_text(encoding="utf-8")
    fm, fm_err = frontmatter(text)
    if fm_err:
        err(f, fm_err)
        continue
    for k in fm:
        if k not in ALLOWED_KEYS:
            err(f, f"unknown frontmatter key '{k}'")
    for k in BOOL_KEYS:
        if k in fm and not isinstance(fm[k], bool):
            err(f, f"'{k}' must be true or false")
    name, desc, when = fm.get("name"), fm.get("description"), fm.get("when_to_use", "")
    for k, v in (("name", name), ("description", desc)):
        if not isinstance(v, str) or not v.strip():
            err(f, f"'{k}' is required and must be a non-empty string")
    if not isinstance(when, str):
        err(f, "'when_to_use' must be a string")
        when = ""
    if isinstance(name, str):
        if name != d.name:
            err(f, f"name '{name}' must match directory '{d.name}'")
        if not re.fullmatch(KEBAB, name) or len(name) > 64:
            err(f, "name must be lowercase kebab-case, max 64 chars")
        if any(r in name for r in RESERVED):
            err(f, "name must not contain reserved words (anthropic, claude)")
        if not re.search(rf"^\|\s*`{re.escape(name)}`\s*\|", readme, re.M):
            err(ROOT / "README.md", f"skill '{name}' is not listed in the README skills table")
    if isinstance(desc, str):
        total = len(desc.strip()) + len(when.strip())
        if total > 1536:
            err(f, f"description + when_to_use is {total} chars (max 1536)")
        if re.search(r"</?[A-Za-z][^>]*>", desc + when):
            err(f, "description must not contain XML tags")
    n_lines = len(text.splitlines())
    if n_lines > 500:
        err(f, f"SKILL.md is {n_lines} lines (keep to 500 or fewer; move detail to sibling files)")
    prose = re.sub(r"^(```|~~~).*?^\1[^\n]*$", "", text, flags=re.M | re.S)
    for ref in re.findall(r"\[[^\]]*\]\(([^)\s#]+\.md)(?:#[^)\s]*)?(?:\s+\"[^\"]*\")?\)", prose):
        if not re.match(r"[a-z]+://", ref) and not (d / ref).exists():
            err(f, f"linked file '{ref}' does not exist")

pj = ROOT / ".claude-plugin" / "plugin.json"
try:
    meta = json.loads(pj.read_text(encoding="utf-8"))
    if not isinstance(meta, dict):
        err(pj, "plugin.json must be a JSON object")
    else:
        for k in ("name", "version", "description"):
            if not isinstance(meta.get(k), str) or not meta[k]:
                err(pj, f"missing or non-string '{k}'")
        if isinstance(meta.get("name"), str) and not re.fullmatch(KEBAB, meta["name"]):
            err(pj, "plugin name must be kebab-case")
        if isinstance(meta.get("version"), str) and not re.fullmatch(r"\d+\.\d+\.\d+", meta["version"]):
            err(pj, "version must be semver")
except (OSError, json.JSONDecodeError) as e:
    err(pj, f"invalid plugin.json: {e}")

if errors:
    print("\n".join(f"ERROR {e}" for e in errors))
    sys.exit(1)
print(f"OK: {len(dirs)} skills validated")
