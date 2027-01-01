#!/usr/bin/env python3
"""Keep every agent manifest in step with plugin.json, check the package and build release files.

    python3 tools/package.py sync            write the vendor manifests and version stamps from plugin.json
    python3 tools/package.py check           fail on a stale manifest, a skill outside the limits or a dead link
    python3 tools/package.py build [OUT]     write the release archives and the chat pack (default: dist)

plugin.json at the repository root is the only file to edit for name, version, description,
author and store listing text. Standard library only, Python 3.10 or later.
"""
from __future__ import annotations

import hashlib
import json
import os
import posixpath
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTEXT_FILE = "GEMINI.md"

# The vendor-neutral manifest (agent-plugins.org 1.0.0) allows these keys and nothing else.
SOURCE_KEYS = {"$schema", "name", "version", "description", "author", "homepage",
               "repository", "license", "keywords", "extensions"}
PLUGIN_NAME_RE = re.compile(r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$")
MAX_DEFAULT_PROMPTS = 3
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$")

LISTING_KEYS = ("displayName", "shortDescription", "longDescription", "developerName", "category", "logo")

# Agent Skills limits (agentskills.io specification).
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NAME_MAX = 64
DESCRIPTION_MAX = 1024

# Files that travel with the plugin. Everything else in the repository is tooling.
PLUGIN_PATHS = [
    "plugin.json", ".claude-plugin", ".codex-plugin", ".kimi-plugin", ".cursor-plugin", ".agents",
    "gemini-extension.json", CONTEXT_FILE, "README.md", "CHANGELOG.md", "LICENSE", "assets", "skills",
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
# Names that usually hold a secret or a learner's private record. One of these stops the build.
PRIVATE_NAME_RE = re.compile(
    r"^(\.env(\..*)?|\.npmrc|\.netrc|\.pypirc|id_(rsa|dsa|ecdsa|ed25519)(\..*)?|.*\.(pem|key|p12|pfx|jks|keystore)"
    r"|.*(credential|secret|password|private[-_.]?(key|ledger)|service[-_.]?account).*"
    r"|checkpoint.*\.json)$", re.IGNORECASE)
PRIVATE_TEXT_RE = re.compile(
    rb"-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{36,}\b"
    rb"|\bgithub_pat_[A-Za-z0-9_]{50,}|\bsk-[A-Za-z0-9_-]{32,}|\bAIza[0-9A-Za-z_-]{35}\b|\bxox[abprs]-[A-Za-z0-9-]{20,}")
ZIP_DATE = (1980, 1, 1, 0, 0, 0)


class PackageError(Exception):
    """A problem in the package files, shown as one FAIL line."""


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PackageError(f"{name_of(path)}: missing") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise PackageError(f"{name_of(path)}: not valid JSON, {error}") from None


def name_of(path: Path) -> str:
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def write_text(path: Path, text: str) -> None:
    """Replace a file in one step, so an interrupted run never leaves half a manifest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        os.chmod(temp, 0o644)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def source() -> dict:
    src = read_json(ROOT / "plugin.json")
    try:
        for value in (src["name"], src["version"], src["description"], src["author"]["name"],
                      *(listing(src)[key] for key in LISTING_KEYS)):
            if not isinstance(value, str) or not value.strip():
                raise TypeError
    except (KeyError, TypeError, AttributeError):
        raise PackageError("plugin.json: needs name, version, description, author.name and the com.openai listing with "
                           + ", ".join(LISTING_KEYS)) from None
    return src


def skills() -> list[Path]:
    return sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))


def frontmatter(skill: Path) -> dict[str, str]:
    """Read the flat `key: value` header. Values are bare or JSON-quoted strings."""
    lines = (skill / "SKILL.md").read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{skill.name}: SKILL.md must start with ---")
    out: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return out
        key, sep, value = line.partition(":")
        if not sep or not key.strip() or line[0] in " \t" or key.strip() in out:
            raise ValueError(f"{skill.name}: keep the header to flat `key: value` lines, got {line!r}")
        value = value.strip()
        try:
            out[key.strip()] = json.loads(value) if value.startswith('"') else value
        except json.JSONDecodeError:
            raise ValueError(f"{skill.name}: {key.strip()} has a broken quoted string") from None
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


ROLES = "skills/teach-topic/references/roles.json"


def expected_roles(src: dict) -> dict:
    """The role list repeats the plugin version and each skill's own description."""
    roles = read_json(ROOT / ROLES)
    described = {skill.name: frontmatter(skill).get("description", "") for skill in skills()}
    return {**roles, "version": src["version"], "roles": [
        {**role, "description": described.get(role["id"], role["description"])} for role in roles["roles"]]}


def generated(src: dict) -> dict[str, dict]:
    return {**{rel: make(src) for rel, make in MANIFESTS.items()}, ROLES: expected_roles(src)}


def sync() -> int:
    # Everything is computed before the first write, so a bad source changes nothing.
    texts = {rel: render(data) for rel, data in generated(source()).items()}
    for rel, text in texts.items():
        path = ROOT / rel
        changed = not path.exists() or path.read_text(encoding="utf-8") != text
        if changed:
            write_text(path, text)
        print(("wrote  " if changed else "same   ") + rel)
    return 0


# --- checks ------------------------------------------------------------------------------

LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


def local(target: str) -> bool:
    """True for a link to a file, false for a URL or a jump inside the same page."""
    return not re.match(r"^([a-z][a-z0-9+.-]*:|#)", target)


def problems() -> list[str]:
    src = source()
    found: list[str] = []

    if not SEMVER_RE.match(src["version"]):
        found.append(f"plugin.json: version {src['version']!r} is not a semantic version such as 1.2.3")
    if "license" not in src or not (ROOT / "LICENSE").is_file():
        found.append("plugin.json: needs a license id and a LICENSE file beside it")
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

    for rel, data in generated(src).items():
        path = ROOT / rel
        if not path.exists():
            found.append(f"{rel}: missing, run `python3 tools/package.py sync`")
        elif read_json(path) != data:
            found.append(f"{rel}: out of step with plugin.json or a skill, run `python3 tools/package.py sync`")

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

    found += inventory(names)
    found += unsafe_files()
    if not names:
        found.append("skills/: no SKILL.md found")
    return found


OPENAI_YAML_RE = re.compile(
    r"\Ainterface:\n  display_name: (?P<name>\S[^\n]*)\n  short_description: (?P<text>\S[^\n]*)\n\Z")


def inventory(names: set[str]) -> list[str]:
    """Every hand-written list of skills must name exactly the skills that exist."""
    found: list[str] = []

    def compare(where: str, listed: set[str]) -> None:
        for name in sorted(names - listed):
            found.append(f"{where}: does not mention the skill {name}")
        for name in sorted(listed - names):
            found.append(f"{where}: mentions {name}, which is not a skill")

    roles = read_json(ROOT / ROLES)
    compare(ROLES, {role["id"] for role in roles["roles"]})
    for role in roles["roles"]:
        if role["file"] != f"skills/{role['id']}/SKILL.md":
            found.append(f"{ROLES}: role {role['id']} points at {role['file']}")
    if not (ROOT / roles.get("specialistDirectory", "")).is_file():
        found.append(f"{ROLES}: specialistDirectory points at a missing file")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    compare("README.md skill table", set(re.findall(r"^\| \[([a-z0-9-]+)\]\(skills/", readme, re.MULTILINE)))
    context = (ROOT / CONTEXT_FILE).read_text(encoding="utf-8")
    compare(CONTEXT_FILE, {word for word in re.findall(r"`([a-z]+(?:-[a-z]+)+)`", context)})
    for where, text in (("README.md", readme), (CONTEXT_FILE, context)):
        for count in re.findall(r"\b(\d+) (?:\[Agent Skills\]|skills\b|workflows\b)", text):
            if int(count) != len(names):
                found.append(f"{where}: says {count} skills, there are {len(names)}")

    for name in sorted(names):
        path = ROOT / "skills" / name / "agents" / "openai.yaml"
        rel = name_of(path)
        if not path.is_file():
            found.append(f"{rel}: missing, Codex shows its display name")
        elif not OPENAI_YAML_RE.match(path.read_text(encoding="utf-8").replace("\r\n", "\n")):
            found.append(f"{rel}: must be an interface block with display_name and short_description")
    return found


def unsafe_files() -> list[str]:
    """Stop a secret, a learner's record or a link out of the package from being published."""
    found: list[str] = []
    for rel in PLUGIN_PATHS:
        top = ROOT / rel
        for path in [top, *(sorted(top.rglob("*")) if top.is_dir() and not top.is_symlink() else [])]:
            if path.is_symlink():
                found.append(f"{name_of(path)}: is a symbolic link, the archives take real files only")
            elif path.is_file() and path.name not in JUNK_NAMES:
                if PRIVATE_NAME_RE.match(path.name):
                    found.append(f"{name_of(path)}: looks like a secret or private record, move it out of the package")
                elif PRIVATE_TEXT_RE.search(path.read_bytes()):
                    found.append(f"{name_of(path)}: contains text shaped like a private key or access token")
    return found


def check() -> int:
    found = problems()
    for line in found:
        print("FAIL  " + line)
    if not found:
        print(f"ok    {len(MANIFESTS)} manifests in step, {len(skills())} skills within limits, all links resolve")
    return 1 if found else 0


# --- release files -----------------------------------------------------------------------

def is_test(path: Path) -> bool:
    return path.name.endswith(".test.mjs") or (path.name.startswith("test_") and path.suffix == ".py")


def tree(path: Path) -> list[Path]:
    """The files to publish. Tests stay in the repository."""
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.name not in JUNK_NAMES and p.suffix not in JUNK_SUFFIXES and not is_test(p))


def write_zip(target: Path, entries: list[tuple[str, Path | str]]) -> None:
    """Fixed dates and sorted names, so the same sources always give the same archive.

    An entry is an archive name with either the file to copy or the text to store.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, content in sorted(entries, key=lambda entry: entry[0]):
            info = zipfile.ZipInfo(name, ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            runs = isinstance(content, Path) and content.stat().st_mode & 0o100
            info.external_attr = (0o755 if runs else 0o644) << 16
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


NAMED_LINK_RE = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")


def without_dead_links(text: str, folder: str, held: set[str]) -> str:
    """Keep the words of a link whose file is not in this pack, and say the file is not here."""
    def swap(match: re.Match) -> str:
        label, target = match.groups()
        if not local(target) or posixpath.normpath(posixpath.join(folder, target.split("#")[0])) in held:
            return match.group(0)
        return f"{label} (`{target.split('/')[-1].split('#')[0]}`, not in this pack)"
    return NAMED_LINK_RE.sub(swap, text)


def repository_links(text: str, src: dict, held: set[str]) -> str:
    """In the plugin archive, point the README at the repository for files that stay there."""
    def swap(match: re.Match) -> str:
        target = match.group(1)
        if not local(target) or posixpath.normpath(target.split("#")[0]) in held:
            return match.group(0)
        kind = "raw" if target.lower().endswith((".png", ".jpg", ".svg")) else "blob"
        return f"]({src['repository']}/{kind}/HEAD/{target})"
    return LINK_RE.sub(swap, text)


def chat_document(title: str, intro: str, files: list[Path], held: set[str]) -> str:
    parts = [f"# {title}\n", intro.strip() + "\n"]
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        body = path.read_text(encoding="utf-8").strip()
        if path.name == "SKILL.md":
            body = body.split("\n---\n", 1)[-1].strip()
        body = "```json\n" + body + "\n```" if path.suffix == ".json" else without_dead_links(from_root(path, body), "", held)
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
    # An archive from an earlier version must not ride along with a release.
    for old in [*out.glob(f"{name}-*.zip"), *(out / "chat").glob(f"{name}-*.md"), out / "SHA256SUMS"]:
        old.unlink(missing_ok=True)

    # 1. The whole plugin, files at the archive root. Claude, ChatGPT and Codex take this upload.
    entries = [(p.relative_to(ROOT).as_posix(), p) for rel in PLUGIN_PATHS for p in tree(ROOT / rel)]
    held = {rel for rel, _ in entries} | {"skills", "assets"}
    entries = [(rel, repository_links(p.read_text(encoding="utf-8"), src, held) if rel == "README.md" else p)
               for rel, p in entries]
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
    files = [p for s in skills() for p in tree(s)
             if p.suffix.lower() in GEMINI_APP_ACCEPTS]
    held = {p.relative_to(ROOT).as_posix() for p in files}
    entries = [(f"{name}/SKILL.md", router), (f"{name}/LICENSE.txt", ROOT / "LICENSE")]
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        text = p.suffix == ".md" and without_dead_links(p.read_text(encoding="utf-8"), posixpath.dirname(rel), held)
        entries.append((f"{name}/{rel}", text or p))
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
    first = [s / "SKILL.md" for s in skills()]
    rest = [p for s in skills() for p in tree(s) if p.name != "SKILL.md" and p.suffix in CHAT_SUFFIXES]
    held = {p.relative_to(ROOT).as_posix() for p in first + rest}
    pack[1].write_text(chat_document(f"Dars Studio {version}: the {len(described)} workflows", note,
                                     first, held), encoding="utf-8")
    pack[2].write_text(chat_document(f"Dars Studio {version}: reference notes", note,
                                     rest, held), encoding="utf-8")
    made.append(out / f"{name}-chat-{version}.zip")
    write_zip(made[-1], [("LICENSE.txt", ROOT / "LICENSE"), *((path.name, path) for path in pack)])

    # 4. Checksums, so a download can be compared with the release.
    sums = out / "SHA256SUMS"
    sums.write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(made)),
                    encoding="utf-8")
    made += [sums, *pack]

    for path in made:
        print(f"{path.stat().st_size:>10,}  {path.relative_to(out)}")
    return 0


def main(argv: list[str]) -> int:
    command = argv[1] if len(argv) > 1 else ""
    try:
        if command == "sync" and len(argv) == 2:
            return sync()
        if command == "check" and len(argv) == 2:
            return check()
        if command == "build" and len(argv) <= 3:
            return build(Path(argv[2]) if len(argv) > 2 else ROOT / "dist")
    except (PackageError, ValueError) as error:
        print(f"FAIL  {error}")
        return 1
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
