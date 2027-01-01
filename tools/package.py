#!/usr/bin/env python3
"""Keep every agent manifest in step with plugin.json, check the package and build release files.

    python3 tools/package.py sync            write the vendor manifests and version stamps from plugin.json
    python3 tools/package.py check           fail on a stale manifest, a skill outside the limits or a dead link
    python3 tools/package.py build [OUT]     write the release archives and the chat pack (default: dist)

plugin.json at the repository root is the only file to edit for name, version, description,
author and store listing text. Standard library only, Python 3.10 or later.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTEXT_FILE = "GEMINI.md"

# The vendor-neutral manifest (agent-plugins.org 1.0.0) allows these keys and nothing else.
SOURCE_KEYS = {"$schema", "name", "version", "description", "author", "homepage",
               "repository", "license", "keywords", "extensions"}
PLUGIN_NAME_RE = re.compile(r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$")
MAX_DEFAULT_PROMPTS = 3

# Agent Skills limits (agentskills.io specification).
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NAME_MAX = 64
DESCRIPTION_MAX = 1024

# Files that travel with the plugin. Everything else in the repository is tooling.
PLUGIN_PATHS = [
    "plugin.json", ".claude-plugin", ".codex-plugin", ".kimi-plugin", ".cursor-plugin", ".agents",
    "gemini-extension.json", CONTEXT_FILE, "README.md", "assets", "skills",
]
# What a chat product can read: prose and data. Code, fonts and art stay out.
CHAT_SUFFIXES = {".md", ".json"}
# File types the Gemini app accepts inside an uploaded skill, from Google's help page
# "Create and manage skills" (support.google.com/gemini/answer/17094296). Fonts and .mjs are not on it.
GEMINI_APP_ACCEPTS = {
    ".md", ".txt", ".pdf", ".docx", ".csv", ".xlsx", ".pptx", ".json", ".yaml", ".yml", ".toml", ".xml",
    ".py", ".sh", ".js", ".ipynb", ".html", ".css", ".png", ".jpg", ".jpeg", ".gif", ".webp",
}
# Operating-system and interpreter leftovers. Claude and Gemini both refuse an upload that holds them.
JUNK_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}
JUNK_SUFFIXES = {".pyc", ".pyo"}
ZIP_DATE = (1980, 1, 1, 0, 0, 0)


def source() -> dict:
    return json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))


def skills() -> list[Path]:
    return sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))


def frontmatter(skill: Path) -> dict[str, str]:
    """Read the flat `key: value` header. Values are bare or JSON-quoted strings."""
    lines = (skill / "SKILL.md").read_text(encoding="utf-8").split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{skill.name}: SKILL.md must start with ---")
    out: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return out
        key, sep, value = line.partition(":")
        if not sep or not key.strip() or line[0] in " \t":
            raise ValueError(f"{skill.name}: keep the header to flat `key: value` lines, got {line!r}")
        value = value.strip()
        out[key.strip()] = json.loads(value) if value.startswith('"') else value
    raise ValueError(f"{skill.name}: SKILL.md header has no closing ---")


# --- manifests ---------------------------------------------------------------------------

def author(src: dict) -> dict:
    return {key: src["author"][key] for key in ("name", "email", "url") if key in src["author"]}


def listing(src: dict) -> dict:
    return src["extensions"]["com.openai"]["interface"]


def optional(src: dict, *keys: str) -> dict:
    return {key: src[key] for key in keys if key in src}


def claude_plugin(src: dict) -> dict:
    return {
        "$schema": "https://anthropic.com/claude-code/plugin.schema.json",
        "name": src["name"],
        "displayName": listing(src)["displayName"],
        "version": src["version"],
        "description": src["description"],
        "author": author(src),
        **optional(src, "homepage", "repository", "license", "keywords"),
    }


def claude_marketplace(src: dict) -> dict:
    """Also read by Codex, GitHub Copilot CLI and Qwen Code as a marketplace."""
    return {
        "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
        "name": src["name"],
        "description": listing(src)["shortDescription"],
        "owner": author(src),
        "plugins": [{
            "name": src["name"],
            "source": "./",
            "description": src["description"],
            "version": src["version"],
            "category": "education",
            **optional(src, "keywords"),
        }],
    }


def codex_plugin(src: dict) -> dict:
    return {
        "interface": listing(src),
        "name": src["name"],
        "version": src["version"],
        "description": src["description"],
        "author": author(src),
        **optional(src, "homepage", "repository", "license"),
        "keywords": src.get("keywords", []),
        "skills": "./skills",
    }


def codex_marketplace(src: dict) -> dict:
    return {
        "name": src["name"],
        "interface": {"displayName": listing(src)["displayName"]},
        "plugins": [{
            "name": src["name"],
            "source": {"source": "local", "path": "./"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": listing(src)["category"],
        }],
    }


def gemini_extension(src: dict) -> dict:
    return {
        "name": src["name"],
        "version": src["version"],
        "description": src["description"],
        "contextFileName": CONTEXT_FILE,
    }


def kimi_plugin(src: dict) -> dict:
    return {
        "name": src["name"],
        "version": src["version"],
        "description": src["description"],
        **optional(src, "keywords"),
        "author": author(src),
        **optional(src, "homepage", "license"),
        "interface": {key: listing(src)[key] for key in
                      ("displayName", "shortDescription", "longDescription", "developerName")},
        "skills": "./skills",
    }


def cursor_plugin(src: dict) -> dict:
    return {
        "name": src["name"],
        "description": src["description"],
        "version": src["version"],
        "author": author(src),
        **optional(src, "homepage", "repository", "license", "keywords"),
        "logo": listing(src)["logo"].removeprefix("./"),
    }


def cursor_marketplace(src: dict) -> dict:
    return {
        "name": src["name"],
        "owner": {"name": src["author"]["name"]},
        "metadata": {"description": listing(src)["shortDescription"], "version": src["version"]},
        "plugins": [{"name": src["name"], "source": "./", "description": src["description"]}],
    }


MANIFESTS = {
    ".claude-plugin/plugin.json": claude_plugin,
    ".claude-plugin/marketplace.json": claude_marketplace,
    ".codex-plugin/plugin.json": codex_plugin,
    ".agents/plugins/marketplace.json": codex_marketplace,
    "gemini-extension.json": gemini_extension,
    ".kimi-plugin/plugin.json": kimi_plugin,
    ".cursor-plugin/plugin.json": cursor_plugin,
    ".cursor-plugin/marketplace.json": cursor_marketplace,
}


def render(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


VERSION_LINE_RE = re.compile(r'^(\s*"version"\s*:\s*)"[^"]*"', re.MULTILINE)


def stamped() -> list[Path]:
    """Role directories that repeat the plugin version in a top-level "version" string."""
    out = []
    for path in sorted((ROOT / "skills").glob("*/references/roles.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("version"), str):
            out.append(path)
    return out


def sync() -> int:
    src = source()
    for rel, make in MANIFESTS.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        text = render(make(src))
        changed = not path.exists() or path.read_text(encoding="utf-8") != text
        path.write_text(text, encoding="utf-8")
        print(("wrote  " if changed else "same   ") + rel)
    for path in stamped():
        old = path.read_text(encoding="utf-8")
        # Only the first match: the top-level key comes first in these files, and the layout stays as written.
        text = VERSION_LINE_RE.sub(lambda m: m.group(1) + json.dumps(src["version"]), old, count=1)
        path.write_text(text, encoding="utf-8")
        print(("wrote  " if text != old else "same   ") + path.relative_to(ROOT).as_posix())
    return 0


# --- checks ------------------------------------------------------------------------------

LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


def local(target: str) -> bool:
    """True for a link to a file, false for a URL or a jump inside the same page."""
    return not re.match(r"^([a-z][a-z0-9+.-]*:|#)", target)


def problems() -> list[str]:
    src = source()
    found: list[str] = []

    extra = sorted(set(src) - SOURCE_KEYS)
    if extra:
        found.append(f"plugin.json: keys {extra} are outside the agent-plugins schema, move them under extensions")
    if not PLUGIN_NAME_RE.match(src.get("name", "")) or len(src["name"]) > NAME_MAX:
        found.append("plugin.json: name must be lowercase letters, digits, dots and single hyphens, at most 64 characters")
    prompts = listing(src).get("defaultPrompt", [])
    if isinstance(prompts, list) and len(prompts) > MAX_DEFAULT_PROMPTS:
        found.append(f"plugin.json: Codex reads at most {MAX_DEFAULT_PROMPTS} defaultPrompt entries, found {len(prompts)}")
    for key in ("composerIcon", "logo"):
        if key in listing(src) and not (ROOT / listing(src)[key]).is_file():
            found.append(f"plugin.json: {key} points at missing {listing(src)[key]}")

    for rel, make in MANIFESTS.items():
        path = ROOT / rel
        if not path.exists():
            found.append(f"{rel}: missing, run `python3 tools/package.py sync`")
        elif json.loads(path.read_text(encoding="utf-8")) != make(src):
            found.append(f"{rel}: out of step with plugin.json, run `python3 tools/package.py sync`")

    names = set()
    for skill in skills():
        try:
            head = frontmatter(skill)
        except ValueError as error:
            found.append(str(error))
            continue
        name, description = head.get("name", ""), head.get("description", "")
        names.add(name)
        if name != skill.name:
            found.append(f"{skill.name}: name {name!r} must equal its folder name")
        if not NAME_RE.match(name) or len(name) > NAME_MAX:
            found.append(f"{skill.name}: name must be lowercase words joined by single hyphens, at most {NAME_MAX} characters")
        if not description or len(description) > DESCRIPTION_MAX:
            found.append(f"{skill.name}: description needs 1 to {DESCRIPTION_MAX} characters, has {len(description)}")

    # Skills link to each other by relative path, so one dead link breaks the route on every host.
    # Only the skills folder is installed everywhere, so a link that leaves it is dead too.
    for doc in sorted((ROOT / "skills").rglob("*.md")):
        for target in LINK_RE.findall(doc.read_text(encoding="utf-8")):
            if not local(target):
                continue
            path = (doc.parent / target.split("#")[0]).resolve()
            if not path.exists():
                found.append(f"{doc.relative_to(ROOT)}: link to {target} does not resolve")
            elif not path.is_relative_to(ROOT / "skills"):
                found.append(f"{doc.relative_to(ROOT)}: link to {target} leaves the skills folder")

    for roles in sorted((ROOT / "skills").glob("*/references/roles.json")):
        data = json.loads(roles.read_text(encoding="utf-8"))
        rel = roles.relative_to(ROOT)
        if not isinstance(data, dict):
            continue
        if data.get("version") not in (None, src["version"]):
            found.append(f"{rel}: version {data['version']} differs from plugin.json {src['version']}, "
                         "run `python3 tools/package.py sync`")
        for role in data.get("roles", []):
            target = role.get("file")
            if target and not (ROOT / target).exists():
                found.append(f"{rel}: role {role.get('id')} points at missing {target}")

    if not names:
        found.append("skills/: no SKILL.md found")
    return found


def check() -> int:
    found = problems()
    for line in found:
        print("FAIL  " + line)
    if not found:
        print(f"ok    {len(MANIFESTS)} manifests in step, {len(skills())} skills within limits, all links resolve")
    return 1 if found else 0


# --- release files -----------------------------------------------------------------------

def tree(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.name not in JUNK_NAMES and p.suffix not in JUNK_SUFFIXES)


def write_zip(target: Path, entries: list[tuple[str, Path | str]]) -> None:
    """Fixed dates and sorted names, so the same sources always give the same archive.

    An entry is an archive name with either the file to copy or the text to store.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, content in sorted(entries, key=lambda entry: entry[0]):
            info = zipfile.ZipInfo(name, ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, content.read_bytes() if isinstance(content, Path) else content.encode("utf-8"))


def fill(template: str, values: dict[str, str]) -> str:
    text = (ROOT / "tools" / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def from_root(doc: Path, text: str) -> str:
    """Rewrite each relative link as a path from the plugin root, which is how chat sections are headed."""
    def swap(match: re.Match) -> str:
        target = match.group(1)
        if not local(target):
            return match.group(0)
        file, sep, anchor = target.partition("#")
        return "](" + (doc.parent / file).resolve().relative_to(ROOT).as_posix() + sep + anchor + ")"
    return LINK_RE.sub(swap, text)


def chat_document(title: str, intro: str, files: list[Path]) -> str:
    parts = [f"# {title}\n", intro.strip() + "\n"]
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        body = path.read_text(encoding="utf-8").strip()
        if path.name == "SKILL.md":
            body = body.split("\n---\n", 1)[-1].strip()
        body = "```json\n" + body + "\n```" if path.suffix == ".json" else from_root(path, body)
        parts.append(f"\n---\n\n<!-- file: {rel} -->\n\n## File: {rel}\n\n{body}\n")
    return "\n".join(parts)


def build(out: Path) -> int:
    found = problems()
    if found:
        print("Fix these before building:")
        for line in found:
            print("FAIL  " + line)
        return 1
    src = source()
    name, version = src["name"], src["version"]
    described = [(s, frontmatter(s)["description"]) for s in skills()]
    made: list[Path] = []

    # 1. The whole plugin, files at the archive root. Claude, ChatGPT and Codex take this upload.
    entries = [(p.relative_to(ROOT).as_posix(), p) for rel in PLUGIN_PATHS for p in tree(ROOT / rel)]
    made.append(out / f"{name}-{version}.zip")
    write_zip(made[-1], entries)

    # 2. One skill for the Gemini app. It takes one skill per upload and a skill reaches only its own
    #    files, so the workflows travel together under a short router and every link stays inside.
    router = fill("gemini-app-skill.md", {
        "name": name,
        "description": json.dumps(src["description"] + " Use when someone asks to learn or be taught a topic, "
                                  "to study a subject in depth, or for a book, course or study guide."),
        "version": version,
        "count": str(len(described)),
        "skills": "\n".join(f"- [`{s.name}`](skills/{s.name}/SKILL.md): {text}" for s, text in described),
    })
    entries = [(f"{name}/SKILL.md", router)]
    entries += [(f"{name}/{p.relative_to(ROOT).as_posix()}", p) for s in skills() for p in tree(s)
                if p.suffix.lower() in GEMINI_APP_ACCEPTS]
    made.append(out / f"{name}-gemini-app-{version}.zip")
    write_zip(made[-1], entries)

    # 3. Plain text for chat products with instructions and knowledge files but no skills.
    chat = out / "chat"
    chat.mkdir(parents=True, exist_ok=True)
    pack = [chat / f"{name}-instructions.md", chat / f"{name}-skills.md", chat / f"{name}-references.md"]
    pack[0].write_text(fill("chat-instructions.md", {
        "version": version,
        "skills": "\n".join(f"- `{s.name}`: {text}" for s, text in described),
    }), encoding="utf-8")
    note = ("Each section below is one file of the plugin, headed `File:` and its path. "
            "A link is written as the path of the section it points to.")
    pack[1].write_text(chat_document(f"Dars Studio {version}: the {len(described)} workflows", note,
                                     [s / "SKILL.md" for s in skills()]), encoding="utf-8")
    pack[2].write_text(chat_document(f"Dars Studio {version}: reference notes", note,
                                     [p for s in skills() for p in tree(s)
                                      if p.name != "SKILL.md" and p.suffix in CHAT_SUFFIXES]), encoding="utf-8")
    made.append(out / f"{name}-chat-{version}.zip")
    write_zip(made[-1], [(path.name, path) for path in pack])
    made += pack

    for path in made:
        print(f"{path.stat().st_size:>10,}  {path.relative_to(out)}")
    return 0


def main(argv: list[str]) -> int:
    command = argv[1] if len(argv) > 1 else ""
    if command == "sync":
        return sync()
    if command == "check":
        return check()
    if command == "build":
        return build(Path(argv[2]) if len(argv) > 2 else ROOT / "dist")
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
