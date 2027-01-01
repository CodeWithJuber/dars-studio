"""Tests for tools/package.py. Run: python3 -B tools/test_package.py"""
import hashlib
import json
import os
import posixpath
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package  # noqa: E402

ROOT = package.ROOT
NAMES = [skill.name for skill in package.skills()]


class Manifests(unittest.TestCase):
    def test_package_is_clean(self):
        self.assertEqual(package.problems(), [])

    def test_every_manifest_carries_the_source_name_and_version(self):
        src = package.source()
        for rel in package.MANIFESTS:
            data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            entry = data if "version" in data else data["plugins"][0]
            self.assertEqual(entry["name"], src["name"], rel)
            self.assertEqual(entry.get("version", src["version"]), src["version"], rel)

    def test_a_version_bump_without_sync_is_reported(self):
        bumped = {**package.source(), "version": "99.0.0"}
        with mock.patch.object(package, "source", return_value=bumped):
            found = package.problems()
        stale = [line for line in found if "out of step" in line]
        self.assertGreaterEqual(len(stale), 4, found)

    def test_a_key_outside_the_portable_schema_is_reported(self):
        extra = {**package.source(), "skills": "./skills"}
        with mock.patch.object(package, "source", return_value=extra):
            self.assertTrue(any("outside the agent-plugins schema" in line for line in package.problems()))


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(tempfile.mkdtemp(prefix="dars-dist-"))
        with open(os.devnull, "w") as quiet, mock.patch.object(sys, "stdout", quiet):
            cls.code = package.build(cls.out)
        src = package.source()
        cls.plugin_zip = cls.out / f"{src['name']}-{src['version']}.zip"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out, ignore_errors=True)

    def names(self, path):
        with zipfile.ZipFile(path) as archive:
            return archive.namelist()

    def test_build_succeeds(self):
        self.assertEqual(self.code, 0)

    def test_plugin_archive_has_each_manifest_once_at_the_root(self):
        names = self.names(self.plugin_zip)
        for rel in ["plugin.json", *package.MANIFESTS, package.CONTEXT_FILE, "README.md"]:
            self.assertEqual(names.count(rel), 1, rel)
        self.assertEqual(sorted({n.split("/")[1] for n in names if n.startswith("skills/")}), NAMES)
        self.assertFalse([n for n in names if n.startswith(("tools/", ".git", "dist/"))])
        self.assertIn("LICENSE", names)
        self.assertIn("CHANGELOG.md", names)

    def test_no_archive_carries_tests(self):
        for path in self.out.glob("*.zip"):
            self.assertFalse([n for n in self.names(path) if n.endswith(".test.mjs") or "/test_" in n], path.name)

    def test_plugin_archive_readme_links_to_a_file_inside_or_to_the_repository(self):
        with zipfile.ZipFile(self.plugin_zip) as archive:
            names = set(archive.namelist())
            readme = archive.read("README.md").decode("utf-8")
        for target in package.LINK_RE.findall(readme):
            file = target.split("#")[0]
            if package.local(target):
                self.assertTrue(file in names or any(n.startswith(file.rstrip("/") + "/") for n in names), target)

    def test_checksums_match_the_archives(self):
        lines = (self.out / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        self.assertEqual({line.split("  ")[1] for line in lines}, {path.name for path in self.out.glob("*.zip")})
        for line in lines:
            digest, name = line.split("  ")
            self.assertEqual(hashlib.sha256((self.out / name).read_bytes()).hexdigest(), digest, name)

    def test_gemini_app_skill_is_one_folder_with_every_link_inside(self):
        src = package.source()
        path = self.out / f"{src['name']}-gemini-app-{src['version']}.zip"
        names = set(self.names(path))
        self.assertEqual({n.split("/")[0] for n in names}, {src["name"]})
        self.assertFalse([n for n in names if Path(n).suffix not in package.GEMINI_APP_ACCEPTS])
        with zipfile.ZipFile(path) as archive:
            router = archive.read(f"{src['name']}/SKILL.md").decode("utf-8")
            pages = {n: archive.read(n).decode("utf-8") for n in names if n.endswith(".md")}
        head = dict(line.split(": ", 1) for line in router.split("\n---\n")[0].splitlines()[1:])
        self.assertEqual(head["name"], src["name"])
        self.assertLessEqual(len(json.loads(head["description"])), package.DESCRIPTION_MAX)
        self.assertNotIn("{{", router)
        for name in NAMES:
            self.assertIn(f"](skills/{name}/SKILL.md)", router)
        # A link to a file type the app accepts must land on a file in the same upload.
        for page, text in pages.items():
            for target in package.LINK_RE.findall(text):
                file = target.split("#")[0]
                if package.local(target):
                    self.assertIn(posixpath.normpath(posixpath.join(posixpath.dirname(page), file)), names, page)

    def test_chat_pack_holds_every_workflow_and_no_placeholder(self):
        chat = self.out / "chat"
        skills = (chat / "dars-studio-skills.md").read_text(encoding="utf-8")
        for name in NAMES:
            self.assertEqual(skills.count(f"## File: skills/{name}/SKILL.md"), 1, name)
        instructions = (chat / "dars-studio-instructions.md").read_text(encoding="utf-8")
        self.assertNotIn("{{", instructions)
        for name in NAMES:
            self.assertIn(f"`{name}`", instructions)

    def test_chat_pack_links_name_their_sections(self):
        chat = self.out / "chat"
        text = "".join((chat / f"dars-studio-{part}.md").read_text(encoding="utf-8") for part in ("skills", "references"))
        headed = {line[len("## File: "):] for line in text.splitlines() if line.startswith("## File: ")}
        self.assertEqual(len(headed), text.count("\n## File: "), "two sections share a heading")
        linked = {t.split("#")[0] for t in package.LINK_RE.findall(text) if package.local(t)}
        self.assertTrue(linked)
        self.assertEqual(sorted(linked - headed), [])

    def test_a_release_carries_more_than_one_archive(self):
        # Gemini CLI installs a release's only asset as the extension. With several it reads the tagged source.
        src = package.source()
        archives = sorted(path.name for path in self.out.glob("*.zip"))
        self.assertEqual(archives, sorted(f"{src['name']}-{part}{src['version']}.zip" for part in ("", "chat-", "gemini-app-")))
        self.assertEqual(sorted(self.names(self.out / f"{src['name']}-chat-{src['version']}.zip")),
                         sorted(["LICENSE.txt", *(path.name for path in (self.out / "chat").iterdir())]))

    def test_build_is_reproducible(self):
        again = Path(tempfile.mkdtemp(prefix="dars-dist-"))
        try:
            with open(os.devnull, "w") as quiet, mock.patch.object(sys, "stdout", quiet):
                package.build(again)
            digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
            for first in sorted(self.out.glob("*.zip")):
                self.assertEqual(digest(first), digest(again / first.name), first.name)
        finally:
            shutil.rmtree(again, ignore_errors=True)


class Copy(unittest.TestCase):
    """Checks that change files run on a copy of the package."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dars-copy-"))
        self.repo = self.tmp / "repo"
        shutil.copytree(ROOT, self.repo, ignore=shutil.ignore_patterns(".git", "dist", "node_modules", "__pycache__"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_tool(self, *args):
        return subprocess.run([sys.executable, "-B", str(self.repo / "tools" / "package.py"), *args],
                              capture_output=True, text=True, timeout=120)

    def test_sync_carries_a_version_bump_to_every_file(self):
        source = self.repo / "plugin.json"
        data = json.loads(source.read_text(encoding="utf-8"))
        data["version"] = "99.0.0"
        source.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_tool("check").returncode, 1)
        self.assertEqual(self.run_tool("sync").returncode, 0)
        result = self.run_tool("check")
        self.assertEqual(result.returncode, 0, result.stdout)
        roles = json.loads((self.repo / "skills/teach-topic/references/roles.json").read_text(encoding="utf-8"))
        self.assertEqual(roles["version"], "99.0.0")

    def test_a_link_that_leaves_the_skills_folder_is_reported(self):
        page = self.repo / "skills/teach-topic/SKILL.md"
        page.write_text(page.read_text(encoding="utf-8") + "\nSee [the readme](../../README.md).\n", encoding="utf-8")
        result = self.run_tool("check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("leaves the skills folder", result.stdout)

    def test_system_leftovers_stay_out_of_the_archives(self):
        for rel in ("skills/.DS_Store", "skills/teach-topic/Thumbs.db", "skills/write-book/scripts/book.pyc"):
            (self.repo / rel).write_bytes(b"x")
        result = self.run_tool("build", str(self.tmp / "out"))
        self.assertEqual(result.returncode, 0, result.stdout)
        for path in (self.tmp / "out").glob("*.zip"):
            with zipfile.ZipFile(path) as archive:
                self.assertFalse([n for n in archive.namelist() if n.endswith((".DS_Store", "Thumbs.db", ".pyc"))], path.name)


    def fails_with(self, *parts, command="check"):
        """The tool must stop with one clear FAIL line, never a traceback."""
        result = self.run_tool(command, *([str(self.tmp / "out")] if command == "build" else []))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        lines = [line for line in result.stdout.splitlines() if line.startswith("FAIL") and all(p in line for p in parts)]
        self.assertEqual(len(lines), 1, result.stdout)

    def test_a_secret_shaped_file_stops_check_and_build(self):
        for rel in ("skills/teach-topic/.env", "skills/teach-topic/.env.local", "assets/signing.pem",
                    "skills/research-topic/references/credentials.json", "skills/specialist-review/private-ledger.json",
                    "skills/check-learning/checkpoint-amina.json"):
            path = self.repo / rel
            path.write_text("x", encoding="utf-8")
            self.fails_with(rel, "secret or private record")
            self.fails_with(rel, command="build")
            self.assertFalse((self.tmp / "out").exists())
            path.unlink()

    def test_a_token_inside_an_ordinary_file_is_reported(self):
        page = self.repo / "skills/teach-topic/references/notes.md"
        for text in ("key: AKIA" + "A1B2C3D4E5F6G7H8", "-" * 5 + "BEGIN RSA PRIVATE KEY" + "-" * 5):
            page.write_text(text + "\n", encoding="utf-8")
            self.fails_with("references/notes.md", "private key or access token")

    def test_a_symbolic_link_is_reported_and_never_followed(self):
        outside = self.tmp / "outside.md"
        outside.write_text("private", encoding="utf-8")
        link = self.repo / "skills/teach-topic/references/extra.md"
        try:
            link.symlink_to(outside)
        except OSError:
            self.skipTest("symlinks are not available here")
        self.fails_with("references/extra.md", "symbolic link")
        self.fails_with("references/extra.md", command="build")

    def test_a_list_that_misses_a_skill_is_reported(self):
        page = self.repo / "GEMINI.md"
        text = page.read_text(encoding="utf-8")
        page.write_text(text.replace("`research-topic`", "`research-topics`"), encoding="utf-8")
        self.fails_with("GEMINI.md", "does not mention the skill research-topic")
        self.fails_with("GEMINI.md", "mentions research-topics")
        page.write_text(text, encoding="utf-8")
        readme = self.repo / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8").replace("13 [Agent Skills]", "12 [Agent Skills]"), encoding="utf-8")
        self.fails_with("README.md", "says 12 skills")

    def test_a_broken_display_name_file_is_reported(self):
        page = self.repo / "skills/teach-topic/agents/openai.yaml"
        page.write_text("interface:\n  display_name:\n", encoding="utf-8")
        self.fails_with("teach-topic/agents/openai.yaml", "interface block")

    def test_sync_copies_a_changed_description_to_the_role_list(self):
        page = self.repo / "skills/teach-topic/SKILL.md"
        lines = page.read_text(encoding="utf-8").splitlines()
        lines = ['description: "A new description."' if line.startswith("description:") else line for line in lines]
        page.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.fails_with("references/roles.json", "out of step")
        self.assertEqual(self.run_tool("sync").returncode, 0)
        roles = json.loads((self.repo / package.ROLES).read_text(encoding="utf-8"))
        self.assertEqual(roles["roles"][0]["description"], "A new description.")

    def test_windows_line_endings_are_read(self):
        page = self.repo / "skills/teach-topic/SKILL.md"
        page.write_bytes(page.read_bytes().replace(b"\n", b"\r\n"))
        result = self.run_tool("check")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_a_malformed_source_is_one_fail_line_and_sync_writes_nothing(self):
        manifest = self.repo / ".claude-plugin/plugin.json"
        before = manifest.read_bytes()
        source = self.repo / "plugin.json"
        good = json.loads(source.read_text(encoding="utf-8"))
        for broken in ("{", json.dumps({**good, "author": None}), json.dumps({k: v for k, v in good.items() if k != "extensions"})):
            source.write_text(broken, encoding="utf-8")
            for command in ("check", "sync"):
                self.fails_with("plugin.json", command=command)
            self.assertEqual(manifest.read_bytes(), before)

    def test_a_version_that_is_not_semantic_is_reported(self):
        source = self.repo / "plugin.json"
        data = json.loads(source.read_text(encoding="utf-8"))
        source.write_text(json.dumps({**data, "version": "1.2"}), encoding="utf-8")
        self.fails_with("plugin.json", "not a semantic version")

    def test_build_removes_an_older_version_and_keeps_other_files(self):
        out = self.tmp / "out"
        out.mkdir()
        (out / "dars-studio-0.1.0.zip").write_bytes(b"old")
        (out / "notes.txt").write_text("mine", encoding="utf-8")
        result = self.run_tool("build", str(out))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse((out / "dars-studio-0.1.0.zip").exists())
        self.assertEqual((out / "notes.txt").read_text(encoding="utf-8"), "mine")


class Helpers(unittest.TestCase):
    """Installers link skill folders into agent directories, so helpers must run through a symlink."""

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_node_helper_runs_through_a_symlinked_skills_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / "skills"
            try:
                link.symlink_to(ROOT / "skills", target_is_directory=True)
            except OSError:
                self.skipTest("symlinks are not available here")
            result = subprocess.run(
                ["node", str(link / "research-topic" / "scripts" / "plan.mjs"), "Why do logarithms count doublings?"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "planned")


if __name__ == "__main__":
    unittest.main()
