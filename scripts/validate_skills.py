#!/usr/bin/env python3
"""Validate skills and plugin manifest against Claude Code skill conventions."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ALLOWED_KEYS = {
    "name", "description", "when_to_use", "argument-hint", "disable-model-invocation",
    "user-invocable", "allowed-tools", "model", "effort", "context", "agent", "hooks",
    "paths", "shell", "license", "metadata", "compatibility",
}
RESERVED = ("anthropic", "claude")
errors = []

def err(path, msg):
    errors.append(f"{path.relative_to(ROOT)}: {msg}")

def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    data, key = {}, None
    for line in m.group(1).split("\n"):
        kv = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if kv:
            key = kv.group(1)
            data[key] = kv.group(2).strip().strip("\"'")
        elif key and line.startswith((" ", "\t")):
            data[key] += " " + line.strip()
    return data

readme = (ROOT / "README.md").read_text()
dirs = sorted(p for p in SKILLS.iterdir() if p.is_dir())
if not dirs:
    err(SKILLS, "no skills found")

for d in dirs:
    f = d / "SKILL.md"
    if not f.exists():
        err(d, "missing SKILL.md")
        continue
    text = f.read_text()
    fm = frontmatter(text)
    if fm is None:
        err(f, "missing or malformed YAML frontmatter")
        continue
    for k in fm:
        if k not in ALLOWED_KEYS:
            err(f, f"unknown frontmatter key '{k}'")
    name, desc = fm.get("name", ""), fm.get("description", "")
    if name != d.name:
        err(f, f"name '{name}' must match directory '{d.name}'")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        err(f, "name must be lowercase kebab-case, max 64 chars")
    if any(r in name for r in RESERVED):
        err(f, "name must not contain reserved words (anthropic, claude)")
    if not desc:
        err(f, "description is required")
    elif len(desc) > 1536:
        err(f, f"description is {len(desc)} chars (max 1536 combined with when_to_use)")
    if re.search(r"</?[a-z]+>", desc):
        err(f, "description must not contain XML tags")
    lines = text.count("\n") + 1
    if lines > 500:
        err(f, f"SKILL.md is {lines} lines (keep under 500; move detail to sibling files)")
    for ref in re.findall(r"\[[^\]]*\]\(([^)#]+\.md)\)", text):
        if not ref.startswith("http") and not (d / ref).exists():
            err(f, f"linked file '{ref}' does not exist")
    if f"`{name}`" not in readme:
        err(ROOT / "README.md", f"skill '{name}' is not listed in the README table")

pj = ROOT / ".claude-plugin" / "plugin.json"
try:
    meta = json.loads(pj.read_text())
    for k in ("name", "version", "description"):
        if not meta.get(k):
            err(pj, f"missing '{k}'")
    if meta.get("name") and not re.fullmatch(r"[a-z0-9-]+", meta["name"]):
        err(pj, "plugin name must be kebab-case")
    if meta.get("version") and not re.fullmatch(r"\d+\.\d+\.\d+", meta["version"]):
        err(pj, "version must be semver")
except (OSError, json.JSONDecodeError) as e:
    err(pj, f"invalid plugin.json: {e}")

if errors:
    print("\n".join(f"ERROR {e}" for e in errors))
    sys.exit(1)
print(f"OK: {len(dirs)} skills validated")
