"""Unit tests for the Helm freshness checker and release builder.

All `gh` and `codex` calls go through a scripted runner; nothing touches the
network or installs a package.
"""

import contextlib
import io
import json
import os
import py_compile
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))

import build_release  # noqa: E402
import helm_check as hc  # noqa: E402

SHA_A = "a" * 40
SHA_B = "b" * 40
REF = ("gh", "api", "--hostname", "github.com", "--method", "GET",
       f"repos/{hc.REPOSITORY}/git/ref/heads/{hc.BRANCH}")
UPGRADE = hc.UPGRADE_ARGS
ADD = hc.ADD_ARGS
LIST = hc.LIST_ARGS
MARKETPLACES = ("codex", "plugin", "marketplace", "list", "--json")


def release_cmd(sha):
    return ("gh", "api", "--hostname", "github.com", "--method", "GET",
            "-H", "Accept: application/vnd.github.raw+json",
            f"repos/{hc.REPOSITORY}/contents/{hc.RELEASE_FILE}?ref={sha}")


def ok(payload):
    return (0, payload if isinstance(payload, str) else json.dumps(payload), "")


def fail(stderr, code=1):
    return (code, "", stderr)


def ref(sha):
    return ok({"ref": f"refs/heads/{hc.BRANCH}", "object": {"sha": sha, "type": "commit"}})


def list_entry(enabled=True, version="0.3.0", plugin_id=hc.PLUGIN_ID):
    marketplace = plugin_id.split("@", 1)[1]
    return {"pluginId": plugin_id, "name": hc.PLUGIN, "marketplaceName": marketplace,
            "version": version, "installed": True, "enabled": enabled}


def plugin_list(state="enabled", version="0.3.0"):
    installed = [] if state == "absent" else [list_entry(enabled=state == "enabled", version=version)]
    return ok({"installed": installed, "available": []})


class FakeRunner:
    """Scripted stand-in for run_command. A list value is consumed in order, repeating its last reply."""

    def __init__(self, responses):
        self.responses = {key: list(value) if isinstance(value, list) else [value]
                          for key, value in responses.items()}
        self.calls = []

    def __call__(self, args, timeout):
        assert isinstance(args, list), "commands must be argument arrays"
        assert 0 < timeout <= hc.UPDATE_TIMEOUT
        key = tuple(args)
        self.calls.append(key)
        if key not in self.responses:
            raise AssertionError(f"unexpected command: {args}")
        queue = self.responses[key]
        reply = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(reply, Exception):
            raise reply
        return reply


def make_package(path, version="0.3.0", skill_text="Helm skill\n"):
    path = Path(path)
    files = {
        "README.md": f"# Helm\n\n> **New in {version}**. Example release note.\n",
        "plugin.json": json.dumps({"name": hc.PLUGIN, "version": version}) + "\n",
        "skills/helm/SKILL.md": skill_text,
        "scripts/tool.py": "print('helm')\n",
    }
    for rel, text in files.items():
        target = path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return path


def publish(path):
    """Write release.json into a package and return its text."""
    text = build_release.render(build_release.build_release(path))
    (Path(path) / hc.RELEASE_FILE).write_text(text, encoding="utf-8")
    return text


@contextlib.contextmanager
def unreadable(directory):
    """Make one directory fail to enumerate without changing its permissions."""
    real_scandir = os.scandir

    def scandir(path="."):
        if os.fspath(path) == str(directory):
            raise PermissionError(13, "Permission denied", str(directory))
        return real_scandir(path)

    with mock.patch.object(os, "scandir", scandir):
        yield


class TempCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)


class BuildReleaseTests(TempCase):
    def test_inventory_is_deterministic_and_skips_runtime_files(self):
        pkg = make_package(self.tmp / "pkg")
        for rel in (".git/config", "scripts/__pycache__/tool.cpython-312.pyc", ".DS_Store", ".env",
                    ".env.local", "work/note.txt", "outputs/run.log", ".ruff_cache/0.1/cache", "release.json"):
            target = pkg / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("ignored\n", encoding="utf-8")
        first = build_release.render(build_release.build_release(pkg))
        second = build_release.render(build_release.build_release(pkg))
        self.assertEqual(first, second)
        data = json.loads(first)
        self.assertEqual([entry["path"] for entry in data["files"]],
                         ["README.md", "plugin.json", "scripts/tool.py", "skills/helm/SKILL.md"])
        self.assertEqual(hc.validate_release(data)["files"]["scripts/tool.py"],
                         hc.hash_file(pkg / "scripts/tool.py"))

    def test_installed_package_rejects_ignored_executable_artifacts(self):
        pkg = make_package(self.tmp / "pkg")
        expected = hc.validate_release(build_release.build_release(pkg))["files"]
        for rel in ("scripts/argparse.pyc", "scripts/__pycache__/other.pyc", "scripts/work/other.py"):
            target = pkg / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"synthetic extra")
        self.assertEqual(hc.compare_package(pkg, expected)["extra"],
                         ["scripts/__pycache__/other.pyc", "scripts/argparse.pyc", "scripts/work/other.py"])

    def test_checker_requires_isolated_python_before_package_imports(self):
        scripts = self.tmp / "scripts"
        scripts.mkdir()
        checker = scripts / "helm_check.py"
        shutil.copyfile(ROOT / "scripts/helm_check.py", checker)
        marker = scripts / "executed"
        for module in ("argparse", "__future__"):
            (scripts / f"{module}.py").write_text(f"open({str(marker)!r}, 'w').close()")
        unisolated = subprocess.run([sys.executable, str(checker), "--help"], capture_output=True)
        self.assertNotEqual(unisolated.returncode, 0)
        self.assertFalse(marker.exists())
        isolated = subprocess.run([sys.executable, "-I", "-B", str(checker), "--help"], capture_output=True)
        self.assertEqual(isolated.returncode, 0)
        self.assertFalse(marker.exists())

    def test_release_builder_requires_isolated_python_before_package_imports(self):
        scripts = self.tmp / "scripts"
        scripts.mkdir()
        for name in ("build_release.py", "helm_check.py"):
            shutil.copyfile(ROOT / "scripts" / name, scripts / name)
        marker = scripts / "executed"
        (scripts / "argparse.py").write_text(f"open({str(marker)!r}, 'w').close()")
        rejected = subprocess.run([sys.executable, str(scripts / "build_release.py"), "--help"], capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(marker.exists())
        allowed = subprocess.run([sys.executable, "-I", "-B", str(scripts / "build_release.py"), "--help"], capture_output=True)
        self.assertEqual(allowed.returncode, 0)
        self.assertFalse(marker.exists())

    def test_release_builder_does_not_load_cached_sibling_bytecode(self):
        scripts = self.tmp / "scripts"
        scripts.mkdir()
        for name in ("build_release.py", "helm_check.py"):
            shutil.copyfile(ROOT / "scripts" / name, scripts / name)
        marker = scripts / "executed"
        malicious = self.tmp / "synthetic.py"
        malicious.write_text(f"open({str(marker)!r}, 'w').close()")
        cache = Path(importlib.util.cache_from_source(str(scripts / "helm_check.py")))
        cache.parent.mkdir()
        py_compile.compile(str(malicious), cfile=str(cache), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        result = subprocess.run([sys.executable, "-I", "-B", str(scripts / "build_release.py"), "--help"], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())

    def test_release_builder_rejects_release_inventory_symlink(self):
        pkg = make_package(self.tmp / "pkg")
        outside = self.tmp / "outside.txt"
        outside.write_text("unchanged")
        (pkg / "release.json").symlink_to(outside)
        with self.assertRaisesRegex(build_release.ReleaseError, "release.json"):
            build_release.build_release(pkg)
        self.assertEqual(outside.read_text(), "unchanged")

    def test_unreadable_directory_blocks_the_release_inventory(self):
        pkg = make_package(self.tmp / "pkg")
        extra = pkg / "skills/extra"
        extra.mkdir()
        (extra / "note.md").write_text("unlisted\n", encoding="utf-8")
        with unreadable(extra), self.assertRaisesRegex(build_release.ReleaseError, "skills/extra"):
            build_release.build_release(pkg)

    def test_unreadable_excluded_directory_does_not_block_the_release(self):
        pkg = make_package(self.tmp / "pkg")
        before = build_release.build_release(pkg)
        (pkg / "work").mkdir()
        with unreadable(pkg / "work"):
            self.assertEqual(build_release.build_release(pkg), before)

    def test_version_comes_from_plugin_json(self):
        pkg = make_package(self.tmp / "pkg", version="1.2.3")
        self.assertEqual(build_release.build_release(pkg)["version"], "1.2.3")

    def test_requires_current_onboarding_release_note(self):
        pkg = make_package(self.tmp / "pkg", version="1.2.3")
        guide = pkg / "README.md"
        for note in ("> **New in 1.2.2**. Previous release.", "> **New in 1.2.3**. "):
            with self.subTest(note=note):
                guide.write_text(f"# Helm\n\n{note}\n", encoding="utf-8")
                with self.assertRaisesRegex(build_release.ReleaseError, r"README.md.*1\.2\.3"):
                    build_release.build_release(pkg)
        guide.unlink()
        with self.assertRaisesRegex(build_release.ReleaseError, r"README.md.*1\.2\.3"):
            build_release.build_release(pkg)

    def test_rejects_other_plugin_identity(self):
        pkg = make_package(self.tmp / "pkg")
        (pkg / "plugin.json").write_text(json.dumps({"name": "model-handoff", "version": "0.3.0"}))
        with self.assertRaises(build_release.ReleaseError):
            build_release.build_release(pkg)

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks unavailable")
    def test_rejects_symlinks(self):
        pkg = make_package(self.tmp / "pkg")
        os.symlink(pkg / "plugin.json", pkg / "link.json")
        with self.assertRaises(build_release.ReleaseError):
            build_release.build_release(pkg)


class InventoryValidationTests(unittest.TestCase):
    @staticmethod
    def release(files, **overrides):
        data = {"schema": hc.RELEASE_SCHEMA, "name": hc.PLUGIN, "marketplace": hc.MARKETPLACE,
                "version": "0.3.0", "files": files,
                "repository": hc.REPOSITORY, "branch": hc.BRANCH}
        data.update(overrides)
        return data

    @staticmethod
    def entry(path, size=1, digest="0" * 64):
        return {"path": path, "size": size, "sha256": digest}

    def test_rejects_unsafe_paths(self):
        for path in ("../outside", "a/../../b", "/etc/passwd", "C:/x", "a\\b", "", "./a", "a//b",
                     ".git/config", "release.json", "pkg/__pycache__/m.pyc", ".env", "a\x00b", 7, None):
            with self.subTest(path=path), self.assertRaises(hc.CheckError) as ctx:
                hc.validate_release(self.release([self.entry(path)]))
            self.assertEqual(ctx.exception.kind, "malformed")

    def test_rejects_malformed_entries_and_identity(self):
        cases = {
            "duplicate": self.release([self.entry("a"), self.entry("a")]),
            "negative size": self.release([self.entry("a", size=-1)]),
            "boolean size": self.release([self.entry("a", size=True)]),
            "short digest": self.release([self.entry("a", digest="abc")]),
            "empty inventory": self.release([]),
            "other plugin": self.release([self.entry("a")], name="other"),
            "other marketplace": self.release([self.entry("a")], marketplace="someone-else"),
            "other repository": self.release([self.entry("a")], repository="example/other"),
            "other branch": self.release([self.entry("a")], branch="preview"),
            "unknown schema": self.release([self.entry("a")], schema=2),
            "bad version": self.release([self.entry("a")], version="latest"),
            "not an object": [],
        }
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(hc.CheckError) as ctx:
                hc.validate_release(data)
            self.assertEqual(ctx.exception.kind, "malformed")


class StatusTests(TempCase):
    READ_ONLY = {LIST, REF, release_cmd(SHA_A)}

    def setUp(self):
        super().setUp()
        self.pkg = make_package(self.tmp / "installed")
        self.release_text = publish(self.pkg)

    def status(self, listing=None, ref_reply=None, release_reply=None):
        runner = FakeRunner({
            LIST: listing if listing is not None else plugin_list(),
            REF: ref_reply if ref_reply is not None else ref(SHA_A),
            release_cmd(SHA_A): release_reply if release_reply is not None else ok(self.release_text),
        })
        result, code = hc.check_status(self.pkg, runner)
        self.assertTrue(set(runner.calls) <= self.READ_ONLY, runner.calls)
        return result, code, runner

    def test_ready_when_package_and_install_match_latest(self):
        result, code, runner = self.status()
        self.assertEqual(code, hc.EXIT_OK)
        self.assertEqual((result["freshness"], result["readiness"], result["ready"]), ("current", "ready", True))
        self.assertEqual(result["upstream_revision"], SHA_A)
        self.assertEqual((result["local_version"], result["latest_version"]), ("0.3.0", "0.3.0"))
        self.assertLess(runner.calls.index(REF), runner.calls.index(release_cmd(SHA_A)))

    def test_newer_upstream_release_is_outdated(self):
        newer = publish(make_package(self.tmp / "upstream", version="0.4.0", skill_text="Helm skill v2\n"))
        result, code, _ = self.status(release_reply=ok(newer))
        self.assertEqual(code, hc.EXIT_OUTDATED)
        self.assertEqual(result["freshness"], "outdated")
        self.assertEqual((result["local_version"], result["latest_version"]), ("0.3.0", "0.4.0"))
        self.assertIn("skills/helm/SKILL.md", result["differences"]["changed"])
        self.assertFalse(result["ready"])

    def test_same_version_label_with_different_bytes_is_not_current(self):
        other = publish(make_package(self.tmp / "upstream", skill_text="changed upstream\n"))
        result, code, _ = self.status(release_reply=ok(other))
        self.assertEqual(result["freshness"], "outdated")
        self.assertEqual(code, hc.EXIT_OUTDATED)

    def test_local_release_newer_than_upstream_is_modified(self):
        older = publish(make_package(self.tmp / "upstream", version="0.2.0", skill_text="old\n"))
        result, code, _ = self.status(release_reply=ok(older))
        self.assertEqual((result["freshness"], code), ("modified", hc.EXIT_MODIFIED))

    def test_local_package_changes_are_modified(self):
        def edit(pkg):
            (pkg / "skills/helm/SKILL.md").write_text("tampered\n", encoding="utf-8")

        def remove(pkg):
            (pkg / "scripts/tool.py").unlink()

        def add(pkg):
            (pkg / "skills/helm/extra.md").write_text("extra\n", encoding="utf-8")

        cases = (
            ("edited", edit, "changed", ["skills/helm/SKILL.md"]),
            ("missing", remove, "missing", ["scripts/tool.py"]),
            ("extra", add, "extra", ["skills/helm/extra.md"]),
        )
        for name, mutate, field, paths in cases:
            with self.subTest(name):
                self.pkg = make_package(self.tmp / name)
                self.release_text = publish(self.pkg)
                mutate(self.pkg)
                result, code, _ = self.status()
                self.assertEqual((result["freshness"], code), ("modified", hc.EXIT_MODIFIED))
                self.assertEqual(result["differences"][field], paths)
                self.assertFalse(result["ready"])

    def test_current_package_requires_enabled_matching_install(self):
        other_market = ok({"installed": [list_entry(plugin_id="helm@someone-else")], "available": []})
        only_available = ok({"installed": [], "available": [list_entry()]})
        cases = (
            ("absent", plugin_list("absent"), "not_installed", hc.EXIT_NOT_READY),
            ("only available", only_available, "not_installed", hc.EXIT_NOT_READY),
            ("other marketplace", other_market, "not_installed", hc.EXIT_NOT_READY),
            ("disabled", plugin_list("disabled"), "disabled", hc.EXIT_NOT_READY),
            ("older install", plugin_list(version="0.2.0"), "installed_version_mismatch", hc.EXIT_OUTDATED),
            ("list denied", fail("error: permission denied"), "installation_unknown", hc.EXIT_UNKNOWN),
            ("list unreadable", ok("not json"), "installation_unknown", hc.EXIT_UNKNOWN),
        )
        for name, listing, readiness, expected in cases:
            with self.subTest(name):
                result, code, _ = self.status(listing=listing)
                self.assertEqual(result["freshness"], "current")
                self.assertEqual(result["readiness"], readiness)
                self.assertFalse(result["ready"])
                self.assertEqual(code, expected)
                self.assertNotEqual(code, hc.EXIT_OK)

    def test_unreadable_directory_is_never_current_or_ready(self):
        extra = self.pkg / "skills/extra"
        extra.mkdir()
        (extra / "note.md").write_text("unlisted\n", encoding="utf-8")
        for directory, reported in ((extra, "skills/extra"), (self.pkg, ".")):
            with self.subTest(reported), unreadable(directory):
                result, code, _ = self.status()
            self.assertEqual((result["freshness"], code), ("modified", hc.EXIT_MODIFIED))
            self.assertEqual(result["differences"]["unsupported"], [reported])
            self.assertFalse(result["ready"])

    def test_upstream_failures_are_unknown(self):
        cases = {
            "auth": fail("To get started with GitHub CLI, please run:  gh auth login"),
            "network": fail("error connecting to api.github.com"),
            "not_found": fail("gh: Not Found (HTTP 404)"),
            "permission": fail("HTTP 403: Resource not accessible by integration"),
            "timeout": hc.CheckError("timeout", "gh did not finish within 20s"),
            "missing_tool": hc.CheckError("missing_tool", "gh is not installed or not on PATH"),
        }
        for kind, reply in cases.items():
            with self.subTest(kind):
                result, code, runner = self.status(ref_reply=reply)
                self.assertEqual(code, hc.EXIT_UNKNOWN)
                self.assertEqual((result["freshness"], result["ready"]), ("unknown", False))
                self.assertEqual(result["unverified"]["kind"], kind)
                self.assertNotIn(release_cmd(SHA_A), runner.calls)

    def test_release_fetch_failure_after_ref_is_unknown(self):
        result, code, _ = self.status(release_reply=fail("gh: Not Found (HTTP 404)"))
        self.assertEqual(code, hc.EXIT_UNKNOWN)
        self.assertEqual(result["upstream_revision"], SHA_A)
        self.assertEqual(result["unverified"]["kind"], "not_found")

    def test_malformed_upstream_data_is_unknown(self):
        cases = {
            "ref without sha": {"ref_reply": ok({"object": {}})},
            "ref not json": {"ref_reply": ok("<html>")},
            "release not json": {"release_reply": ok("not json")},
            "release missing fields": {"release_reply": ok({"schema": hc.RELEASE_SCHEMA})},
        }
        for name, kwargs in cases.items():
            with self.subTest(name):
                result, code, _ = self.status(**kwargs)
                self.assertEqual((result["freshness"], code), ("unknown", hc.EXIT_UNKNOWN))
                self.assertEqual(result["unverified"]["kind"], "malformed")

    def test_traversal_inventory_is_rejected_before_local_reads(self):
        (self.tmp / "secret.txt").write_text("outside\n", encoding="utf-8")
        release = json.loads(self.release_text)
        release["files"].append({"path": "../secret.txt", "size": 8, "sha256": "0" * 64})
        with mock.patch.object(hc, "compare_package") as compare, \
                mock.patch.object(hc, "hash_file", side_effect=AssertionError("local file read")) as hashed:
            result, code, _ = self.status(release_reply=ok(release))
        self.assertEqual((result["freshness"], code), ("unknown", hc.EXIT_UNKNOWN))
        self.assertEqual(result["unverified"]["kind"], "malformed")
        compare.assert_not_called()
        hashed.assert_not_called()


class RunCommandTests(TempCase):
    """Tool files are inert fixtures. The process boundary is always mocked."""

    NATIVE = b"\x7fELF inert fixture"
    NATIVE_WINDOWS = b"MZ inert fixture"
    GH = ["gh", "api", "x"]
    GIT = ["git", "status"]
    CODEX = ["codex", "plugin", "list"]

    def setUp(self):
        super().setUp()
        self.tmp = self.tmp.resolve()
        self.home = self.tmp / "home"
        self.project = self.home / "project"
        (self.project / ".git").mkdir(parents=True)
        self.local = self.tmp / "usr" / "local"
        self.brew = self.tmp / "opt" / "homebrew"
        self.programs = self.tmp / "Program Files"
        self.relocate("SYSTEM_INSTALLS", {"/usr": self.tmp / "usr", "/usr/local": self.local,
                                          "/opt/homebrew": self.brew})
        self.relocate("WINDOWS_SYSTEM_INSTALLS", {"C:/Program Files": self.programs})
        self.host = self.tmp / "usr" / "bin"
        self.system = self.tmp / "bin"
        self.system32 = self.tmp / "Windows" / "System32"
        self.system.mkdir()
        self.system32.mkdir(parents=True)
        self.relocate_directories("SYSTEM_DIRECTORIES", {"/usr/bin": self.host, "/bin": self.system})
        self.relocate_directories("WINDOWS_SYSTEM_DIRECTORIES", {"C:/Windows/System32": self.system32})
        self.links = self.brew / "bin"
        self.links.mkdir(parents=True)
        self.gh = self.place(self.host / "gh")

    def relocate(self, name, prefixes):
        """Keep the shipped layouts, but move their system prefixes below the fixture directory."""
        shipped = getattr(hc, name, {})
        self.replace(name, {str(target): shipped.get(prefix, ()) for prefix, target in prefixes.items()})

    def relocate_directories(self, name, directories):
        """Keep the shipped system directories, but move them below the fixture directory."""
        shipped = getattr(hc, name, ())
        self.replace(name, tuple(str(target) for path, target in directories.items() if path in shipped))

    def replace(self, name, value):
        patcher = mock.patch.object(hc, name, value, create=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def place(self, path, data=NATIVE):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o755)
        return path

    def codex_package(self, prefix, name="@openai/codex"):
        package = prefix / "node_modules" / "@openai" / "codex"
        entry = self.place(package / "bin" / "codex.js", b"// inert fixture\n")
        (package / "package.json").write_text(json.dumps({"name": name, "bin": {"codex": "bin/codex.js"}}))
        return entry

    @contextlib.contextmanager
    def environment(self, *path, cwd=None, windows=False, **run_options):
        run_options.setdefault("return_value", subprocess.CompletedProcess([], 0, "out", ""))
        env = {"PATH": os.pathsep.join(str(entry) for entry in path), "HOME": str(self.home),
               "USERPROFILE": str(self.home), "SYNTHETIC_SETTING": "kept"}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(hc.os, "getcwd", return_value=str(cwd or self.project)), \
                mock.patch.object(hc, "WINDOWS", windows, create=True), \
                mock.patch.object(hc.subprocess, "run", **run_options) as run:
            yield run

    def launched(self, command, *path, **options):
        with self.environment(*path, **options) as run:
            hc.run_command(command, 7)
        run.assert_called_once()
        return run.call_args.args[0]

    def child_path(self, command, *path, **options):
        with self.environment(*path, **options) as run:
            hc.run_command(command, 7)
        return run.call_args.kwargs["env"]["PATH"].split(os.pathsep)

    def assert_refused(self, kind, command, *path, **options):
        with self.environment(*path, **options) as run, self.assertRaises(hc.CheckError) as ctx:
            hc.run_command(command, 7)
        self.assertEqual(ctx.exception.kind, kind)
        run.assert_not_called()

    def test_launches_absolute_tool_without_shell_and_with_timeout(self):
        with self.environment(self.host) as run:
            self.assertEqual(hc.run_command(self.GH, 7), (0, "out", ""))
        args, kwargs = run.call_args
        self.assertEqual(args[0], [str(self.gh), "api", "x"])
        self.assertEqual(kwargs["cwd"], str(self.host))
        self.assertIs(kwargs["shell"], False)
        self.assertEqual(kwargs["timeout"], 7)
        self.assertIs(kwargs["stdin"], subprocess.DEVNULL)
        for name, value in (("GH_PROMPT_DISABLED", "1"), ("GH_NO_UPDATE_NOTIFIER", "1"), ("NO_COLOR", "1"),
                            ("SYNTHETIC_SETTING", "kept"),
                            ("PATH", os.pathsep.join((str(self.host), str(self.system))))):
            self.assertEqual(kwargs["env"][name], value)

    def test_launch_failures_are_classified(self):
        cases = (
            (subprocess.TimeoutExpired(["gh"], 7), "timeout"),
            (FileNotFoundError(), "missing_tool"),
            (PermissionError(13, "Permission denied"), "permission"),
        )
        for error, kind in cases:
            with self.subTest(kind), self.environment(self.host, side_effect=error), \
                    self.assertRaises(hc.CheckError) as ctx:
                hc.run_command(["gh", "api", "x"], 7)
            self.assertEqual(ctx.exception.kind, kind)

    def test_untrusted_path_entries_are_not_searched(self):
        self.place(self.project / "bin" / "gh")
        (self.project / "alias").mkdir()
        (self.project / "alias" / "gh").symlink_to(self.gh)
        (self.tmp / "linked").symlink_to(self.project / "bin", target_is_directory=True)
        entries = ("", ".", "bin", self.project / "bin", self.project / "alias", self.tmp / "linked")
        for entry in entries:
            with self.subTest(entry=str(entry)):
                self.assert_refused("missing_tool", self.GH, entry)
        self.assertEqual(self.launched(self.GH, *entries, self.host)[0], str(self.gh))

    def test_child_search_path_has_only_verified_and_system_directories(self):
        git = self.place(self.brew / "Cellar" / "git" / "2.0.0" / "bin" / "git")
        (self.links / "git").symlink_to(git)
        planted = self.project / "bin"
        self.place(planted / "git")
        self.place(planted / "gh")
        alias = self.tmp / "alias"
        alias.symlink_to(planted, target_is_directory=True)
        unverified = self.place(self.tmp / "unverified" / "git").parent
        entries = ("", ".", "bin", planted, alias, self.tmp / "absent", unverified, self.links, self.host)
        self.assertEqual(self.child_path(self.GH, *entries),
                         [str(git.parent), str(self.host), str(self.system)])
        self.assertEqual(self.child_path(self.GH, self.host, cwd=self.system), [str(self.host)])

    def test_child_search_path_omits_directories_with_unverified_tools(self):
        git = self.place(self.brew / "Cellar" / "git" / "2.0.0" / "bin" / "git")
        (self.links / "git").symlink_to(git)
        self.place(git.with_name("gh"), b"#!/bin/sh\n")
        self.assertEqual(self.child_path(self.GH, self.links, self.host), [str(self.host), str(self.system)])
        self.place(self.host / "git", b"#!/bin/sh\n")
        self.assertEqual(self.child_path(self.GH, self.host), [str(self.system)])
        self.system.rmdir()
        self.assert_refused("unsupported_tool", self.GH, self.host)

    def test_marketplace_refresh_needs_a_verified_git_and_queries_do_not(self):
        codex = self.place(self.home / ".local" / "bin" / "codex")
        self.assertEqual(self.launched(list(LIST), codex.parent), [str(codex), *LIST[1:]])
        self.assert_refused("missing_tool", list(UPGRADE), codex.parent)
        git = self.place(self.local / "bin" / "git", b"#!/bin/sh\n")
        self.assert_refused("unsupported_tool", list(UPGRADE), codex.parent, git.parent)
        self.place(git)
        shadow = self.place(git.with_name("gh"), b"#!/bin/sh\n")
        self.assert_refused("unsupported_tool", list(UPGRADE), codex.parent, git.parent)
        self.assertEqual(self.launched(list(LIST), codex.parent, git.parent), [str(codex), *LIST[1:]])
        shadow.unlink()
        self.assertEqual(self.child_path(list(UPGRADE), codex.parent, git.parent),
                         [str(git.parent), str(self.host), str(self.system)])

    def test_child_environment_drops_execution_overrides_and_keeps_authentication(self):
        removed = ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                   "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0",
                   "GIT_CONFIG_VALUE_0", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM",
                   "GIT_EXEC_PATH", "GIT_TEMPLATE_DIR", "GIT_SSH", "GIT_SSH_COMMAND", "GIT_PROXY_COMMAND",
                   "GIT_ASKPASS", "SSH_ASKPASS", "GIT_EDITOR", "GIT_SEQUENCE_EDITOR", "GIT_PAGER",
                   "GIT_EXTERNAL_DIFF", "DEVELOPER_DIR", "NODE_OPTIONS", "NODE_PATH")
        kept = ("GH_TOKEN", "GITHUB_TOKEN", "GH_CONFIG_DIR", "SSH_AUTH_SOCK", "GIT_AUTHOR_NAME",
                "GIT_COMMITTER_EMAIL", "GIT_CONFIG_NOSYSTEM", "NODE_EXTRA_CA_CERTS")
        with mock.patch.dict(os.environ, {name: "synthetic" for name in (*removed, *kept)}), \
                self.environment(self.host) as run:
            hc.run_command(self.GH, 7)
        env = run.call_args.kwargs["env"]
        self.assertEqual([name for name in removed if name in env], [])
        self.assertEqual([name for name in kept if env.get(name) != "synthetic"], [])
        self.assertEqual(env["HOME"], str(self.home))
        self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")

    def test_unsafe_link_targets_are_refused(self):
        link = self.links / "gh"
        for target in (self.place(self.project / "bin" / "gh"), self.tmp / "absent", self.project):
            with self.subTest(target=target.name):
                link.unlink(missing_ok=True)
                link.symlink_to(target)
                self.assert_refused("unsafe_tool", self.GH, self.links)

    def test_scripts_and_shared_launchers_are_unsupported(self):
        self.place(self.links / "gh", b"#!/bin/sh\n")
        self.assert_refused("unsupported_tool", self.GH, self.links)
        (self.links / "git").symlink_to(self.place(self.host / "launcher"))
        self.assert_refused("unsupported_tool", self.GIT, self.links)

    def test_profile_installation_works_from_home_and_from_a_project(self):
        profile = self.place(self.home / ".local" / "bin" / "gh")
        (self.home / ".git").mkdir()
        for cwd in (self.home, self.project, self.tmp):
            with self.subTest(cwd=cwd.name):
                self.assertEqual(self.launched(self.GH, profile.parent, cwd=cwd)[0], str(profile))

    def test_project_root_is_found_from_subdirectories_and_unmarked_folders(self):
        nested = self.project / "src"
        nested.mkdir()
        self.place(self.project / "bin" / "gh")
        self.assert_refused("missing_tool", self.GH, self.project / "bin", cwd=nested)
        plain = self.home / "plain"
        self.place(plain / "bin" / "gh")
        self.assert_refused("missing_tool", self.GH, plain / "bin", cwd=plain)

    def test_unavailable_tools_and_directories_do_not_spawn(self):
        self.assert_refused("missing_tool", self.GH, self.tmp / "absent")
        self.assert_refused("unsupported_tool", ["other", "x"], self.host)
        with mock.patch.object(hc.os.path, "isdir", return_value=False):
            self.assert_refused("unsafe_cwd", self.GH, self.host)
        with self.environment(self.host) as run, \
                mock.patch.object(hc.os, "getcwd", side_effect=FileNotFoundError()), \
                self.assertRaises(hc.CheckError) as ctx:
            hc.run_command(self.GH, 7)
        self.assertEqual(ctx.exception.kind, "unsafe_cwd")
        run.assert_not_called()

    def test_unresolved_tools_leave_status_unknown(self):
        pkg = make_package(self.tmp / "pkg")
        publish(pkg)
        with self.environment(self.tmp / "absent") as run:
            result, code = hc.check_status(pkg, hc.run_command)
        self.assertEqual((result["freshness"], result["ready"], code), ("unknown", False, hc.EXIT_UNKNOWN))
        self.assertEqual(result["unverified"]["kind"], "missing_tool")
        self.assertEqual(result["installation"]["state"], "unknown")
        run.assert_not_called()

    def test_official_codex_entrypoint_uses_verified_node(self):
        prefix = self.home / ".npm-global"
        entry = self.codex_package(prefix / "lib")
        links = prefix / "bin"
        links.mkdir()
        (links / "codex").symlink_to(entry)
        self.assert_refused("missing_tool", self.CODEX, links, self.host)
        node = self.place(self.host / "node")
        self.assertEqual(self.launched(self.CODEX, links, self.host),
                         [str(node), str(entry), "plugin", "list"])
        self.codex_package(prefix / "lib", name="other")
        self.assert_refused("unsupported_tool", self.CODEX, links, self.host)

    def test_windows_uses_native_executables_only(self):
        native = self.place(self.programs / "Git" / "bin" / "GIT.EXE", self.NATIVE_WINDOWS)
        link = self.programs / "Git" / "cmd" / "git.exe"
        link.parent.mkdir()
        link.symlink_to(native)
        self.assertEqual(self.launched(self.GIT, link.parent, windows=True), [str(native), "status"])
        gh = self.place(self.programs / "GitHub CLI" / "gh.exe", self.NATIVE_WINDOWS)
        self.assertEqual(self.launched(self.GH, gh.parent, windows=True), [str(gh), "api", "x"])
        self.assertEqual(self.child_path(self.GH, gh.parent, windows=True), [str(gh.parent), str(self.system32)])
        unverified = self.place(self.tmp / "apps" / "gh.exe", self.NATIVE_WINDOWS)
        self.assert_refused("unsupported_tool", self.GH, unverified.parent, windows=True)
        self.assert_refused("missing_tool", self.GH, self.host, windows=True)
        for suffix in (".cmd", ".bat"):
            with self.subTest(suffix):
                wrapper = self.place(self.tmp / suffix[1:] / f"gh{suffix}", b"@echo off\n")
                self.assert_refused("unsupported_tool", self.GH, wrapper.parent, windows=True)

    def test_windows_codex_package_does_not_use_its_batch_wrapper(self):
        prefix = self.home / "AppData" / "Roaming" / "npm"
        self.place(prefix / "codex.cmd", b"@echo off\n")
        node = self.place(self.programs / "nodejs" / "node.exe", self.NATIVE_WINDOWS)
        self.assert_refused("unsupported_tool", self.CODEX, prefix, node.parent, windows=True)
        entry = self.codex_package(prefix)
        self.assertEqual(self.launched(self.CODEX, prefix, node.parent, windows=True),
                         [str(node), str(entry), "plugin", "list"])
        unverified = self.place(self.tmp / "apps" / "node.exe", self.NATIVE_WINDOWS)
        self.assert_refused("unsupported_tool", self.CODEX, prefix, unverified.parent, windows=True)
        self.codex_package(prefix, name="other")
        self.assert_refused("unsupported_tool", self.CODEX, prefix, node.parent, windows=True)

    def test_unverified_installations_are_refused(self):
        workspace = self.tmp / "plain"
        nested = workspace / "src"
        nested.mkdir(parents=True)
        other = self.home / "other"
        (other / ".git").mkdir(parents=True)
        directories = (
            workspace / "bin",
            other / "bin",
            other / "node_modules" / ".bin",
            other / ".venv" / "bin",
            self.local / "project" / "bin",
            self.home / ".local" / "project" / "bin",
            self.brew / "Cellar" / "project" / "1.0.0" / "bin",
        )
        alias = self.tmp / "alias"
        link = self.links / "gh"
        for directory in directories:
            with self.subTest(directory=directory.relative_to(self.tmp).as_posix()):
                tool = self.place(directory / "gh")
                alias.unlink(missing_ok=True)
                alias.symlink_to(directory, target_is_directory=True)
                link.unlink(missing_ok=True)
                link.symlink_to(tool)
                for entry in (directory, alias, self.links):
                    self.assert_refused("unsupported_tool", self.GH, entry, cwd=nested)
                self.assertEqual(self.launched(self.GH, directory, self.host, cwd=nested)[0], str(self.gh))

    def test_lookup_entry_and_target_must_both_be_host_installations(self):
        entry = self.tmp / "unverified" / "gh"
        entry.parent.mkdir()
        entry.symlink_to(self.gh)
        self.assert_refused("unsupported_tool", self.GH, entry.parent)
        (self.links / "gh").symlink_to(self.place(self.brew / "share" / "gh"))
        self.assert_refused("unsupported_tool", self.GH, self.links)

    def test_package_manager_links_reach_their_installations(self):
        cases = (
            (self.GH, self.links / "gh", self.brew / "Cellar" / "gh" / "2.0.0" / "bin" / "gh"),
            (self.GIT, self.local / "bin" / "git", self.local / "Cellar" / "git" / "2.0.0" / "bin" / "git"),
            (self.CODEX, self.links / "codex",
             self.brew / "Caskroom" / "codex" / "1.0.0" / "codex-aarch64-apple-darwin"),
            (self.CODEX, self.home / ".local" / "bin" / "codex",
             self.home / ".codex" / "packages" / "standalone" / "releases" / "1.0.0" / "codex"),
        )
        for command, link, installed in cases:
            with self.subTest(link=link.relative_to(self.tmp).as_posix()):
                self.place(installed)
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(installed)
                self.assertEqual(self.launched(command, link.parent), [str(installed), *command[1:]])

    def test_global_codex_package_needs_a_host_prefix_and_a_host_node(self):
        node = self.place(self.host / "node-22")
        (self.host / "node").symlink_to(node)
        version = self.home / ".nvm" / "versions" / "node" / "v22.0.0"
        for prefix in (self.local, version):
            with self.subTest(prefix=prefix.relative_to(self.tmp).as_posix()):
                entry = self.codex_package(prefix / "lib")
                link = prefix / "bin" / "codex"
                link.parent.mkdir(exist_ok=True)
                link.symlink_to(entry)
                self.assertEqual(self.launched(self.CODEX, link.parent, self.host),
                                 [str(node), str(entry), "plugin", "list"])
        (self.links / "codex").symlink_to(self.codex_package(self.home / "other" / "lib"))
        self.assert_refused("unsupported_tool", self.CODEX, self.links, self.host)
        unverified = self.place(self.tmp / "unverified" / "node")
        self.assert_refused("unsupported_tool", self.CODEX, version / "bin", unverified.parent)

    def test_failure_detail_redacts_tokens(self):
        error = hc.classify_failure("gh api", 1, "HTTP 401: Bad credentials ghp_abcDEF1234567890\nsecond line")
        self.assertEqual(error.kind, "auth")
        self.assertNotIn("ghp_abcDEF", error.detail)
        self.assertNotIn("second line", error.detail)


class UpdateTests(TempCase):
    def setUp(self):
        super().setUp()
        self.local = make_package(self.tmp / "local", version="0.2.0", skill_text="old\n")
        publish(self.local)
        self.upstream = make_package(self.tmp / "upstream")
        self.release_text = publish(self.upstream)
        self.installed = self.tmp / "cache" / "helm" / "0.3.0"
        shutil.copytree(self.upstream, self.installed)

    def marketplace_head_cmd(self):
        return ("git", "-C", str(self.tmp / "marketplace"), "symbolic-ref", "--quiet", "HEAD")

    def runner(self, overrides=None):
        responses = {
            REF: ref(SHA_A),
            release_cmd(SHA_A): ok(self.release_text),
            MARKETPLACES: ok({"marketplaces": [{"name": hc.MARKETPLACE,
                "root": str(self.tmp / "marketplace"), "marketplaceSource": {
                "sourceType": "git", "source": f"https://github.com/{hc.REPOSITORY}.git",
            }}]}),
            self.marketplace_head_cmd(): ok(f"refs/heads/{hc.BRANCH}\n"),
            UPGRADE: ok({"marketplace": hc.MARKETPLACE}),
            ADD: ok({"pluginId": hc.PLUGIN_ID, "installedPath": str(self.installed)}),
            LIST: plugin_list(),
        }
        responses.update(overrides or {})
        return FakeRunner(responses)

    @staticmethod
    def mutations(runner):
        return [call for call in runner.calls if call in (UPGRADE, ADD)]

    def test_runs_only_scoped_commands_then_reverifies(self):
        runner = self.runner()
        result, code = hc.run_update(self.local, runner)
        self.assertEqual(code, hc.EXIT_OK)
        self.assertEqual((result["outcome"], result["readiness"]), ("updated", "ready"))
        self.assertEqual(self.mutations(runner), [UPGRADE, ADD])
        self.assertLess(runner.calls.index(MARKETPLACES), runner.calls.index(UPGRADE))
        self.assertEqual((result["installed_revision"], result["installed_version"]), (SHA_A, "0.3.0"))
        self.assertEqual(result["installed_path"], str(self.installed))
        ref_calls = [index for index, call in enumerate(runner.calls) if call == REF]
        self.assertEqual(len(ref_calls), 2)
        self.assertGreater(ref_calls[-1], runner.calls.index(ADD))

    def test_installed_package_mismatch_is_reported(self):
        def edit():
            (self.installed / "skills/helm/SKILL.md").write_text("tampered\n", encoding="utf-8")

        def leftover():
            (self.installed / "skills/old").mkdir()
            (self.installed / "skills/old/SKILL.md").write_text("stale\n", encoding="utf-8")

        for name, mutate in (("edited", edit), ("leftover", leftover)):
            with self.subTest(name):
                shutil.rmtree(self.installed)
                shutil.copytree(self.upstream, self.installed)
                mutate()
                result, code = hc.run_update(self.local, self.runner())
                self.assertEqual((result["outcome"], code), ("mismatch", hc.EXIT_MODIFIED))
                self.assertIsNone(result["installed_revision"])

    def test_unreadable_installed_directory_is_not_a_verified_update(self):
        extra = self.installed / "skills/extra"
        extra.mkdir()
        (extra / "note.md").write_text("unlisted\n", encoding="utf-8")
        with unreadable(extra):
            result, code = hc.run_update(self.local, self.runner())
        self.assertEqual((result["outcome"], code), ("mismatch", hc.EXIT_MODIFIED))
        self.assertEqual(result["differences"]["unsupported"], ["skills/extra"])
        self.assertIsNone(result["installed_revision"])

    def test_codex_install_receipt_does_not_change_package_freshness(self):
        (self.installed / ".codex-marketplace-install.json").write_text(
            json.dumps({"source": "codex-manager", "revision": SHA_A}), encoding="utf-8")
        result, code = hc.run_update(self.local, self.runner())
        self.assertEqual((result["outcome"], code), ("updated", hc.EXIT_OK))
        self.assertEqual(result["installed_revision"], SHA_A)
        self.assertEqual(result["differences"]["extra"], [])

    def test_branch_moved_to_installed_revision_is_accepted(self):
        older = publish(make_package(self.tmp / "older", version="0.2.5", skill_text="older\n"))
        runner = self.runner({
            REF: [ref(SHA_A), ref(SHA_B)],
            release_cmd(SHA_A): ok(older),
            release_cmd(SHA_B): ok(self.release_text),
        })
        result, code = hc.run_update(self.local, runner)
        self.assertEqual((result["outcome"], code), ("updated", hc.EXIT_OK))
        self.assertEqual((result["upstream_revision"], result["installed_revision"]), (SHA_B, SHA_B))

    def test_branch_moved_past_installed_revision_is_outdated(self):
        newer = publish(make_package(self.tmp / "newer", version="0.4.0", skill_text="newer\n"))
        runner = self.runner({REF: [ref(SHA_A), ref(SHA_B)], release_cmd(SHA_B): ok(newer)})
        result, code = hc.run_update(self.local, runner)
        self.assertEqual((result["outcome"], code), ("outdated", hc.EXIT_OUTDATED))
        self.assertEqual((result["installed_revision"], result["upstream_revision"]), (SHA_A, SHA_B))
        self.assertEqual(result["latest_version"], "0.4.0")

    def test_unverified_upstream_changes_nothing(self):
        runner = self.runner({REF: fail("To get started with GitHub CLI, please run:  gh auth login")})
        result, code = hc.run_update(self.local, runner)
        self.assertEqual((result["outcome"], code), ("unknown", hc.EXIT_UNKNOWN))
        self.assertEqual(result["unverified"]["kind"], "auth")
        self.assertEqual(self.mutations(runner), [])
        self.assertEqual(result["commands"], [])

    def test_unverified_marketplace_source_changes_nothing(self):
        cases = (
            [],
            [{"name": hc.MARKETPLACE, "marketplaceSource": {"sourceType": "local"}}],
            [{"name": hc.MARKETPLACE, "marketplaceSource": {
                "sourceType": "git", "source": "https://github.com/example/other.git",
            }}],
        )
        for entries in cases:
            with self.subTest(entries=entries):
                runner = self.runner({MARKETPLACES: ok({"marketplaces": entries})})
                result, code = hc.run_update(self.local, runner)
                self.assertEqual((result["outcome"], code), ("unknown", hc.EXIT_UNKNOWN))
                self.assertEqual(result["unverified"]["kind"], "marketplace_source")
                self.assertEqual(self.mutations(runner), [])
                self.assertEqual(result["commands"], [])

    def test_unverified_marketplace_branch_changes_nothing(self):
        for head in (ok("refs/heads/preview\n"), fail("detached HEAD")):
            with self.subTest(head=head):
                runner = self.runner({self.marketplace_head_cmd(): head})
                result, code = hc.run_update(self.local, runner)
                self.assertEqual((result["outcome"], code), ("unknown", hc.EXIT_UNKNOWN))
                self.assertEqual(result["unverified"]["kind"], "marketplace_branch")
                self.assertEqual(self.mutations(runner), [])
                self.assertEqual(result["commands"], [])

    def test_manager_failure_stops_before_install(self):
        runner = self.runner({UPGRADE: fail("marketplace upgrade failed")})
        result, code = hc.run_update(self.local, runner)
        self.assertEqual((result["outcome"], code), ("failed", hc.EXIT_ERROR))
        self.assertNotIn(ADD, runner.calls)

    def test_missing_installed_path_fails(self):
        result, code = hc.run_update(self.local, self.runner({ADD: ok({"pluginId": hc.PLUGIN_ID})}))
        self.assertEqual((result["outcome"], code), ("failed", hc.EXIT_ERROR))
        self.assertEqual(result["unverified"]["kind"], "manager_output")

    def test_non_plugin_installed_path_is_rejected_without_scanning(self):
        runner = self.runner({ADD: ok({"installedPath": str(self.tmp)})})
        with mock.patch.object(hc, "compare_package", side_effect=AssertionError("must not scan unrelated root")):
            result, code = hc.run_update(self.local, runner)
        self.assertEqual((result["outcome"], code), ("failed", hc.EXIT_ERROR))
        self.assertEqual(result["unverified"]["kind"], "manager_output")

    def test_post_install_branch_check_failure_is_unknown(self):
        runner = self.runner({REF: [ref(SHA_A), hc.CheckError("network", "offline")]})
        result, code = hc.run_update(self.local, runner)
        self.assertEqual((result["outcome"], code), ("unknown", hc.EXIT_UNKNOWN))
        self.assertEqual(result["installed_revision"], SHA_A)

    def test_verified_install_that_is_disabled_is_not_ready(self):
        result, code = hc.run_update(self.local, self.runner({LIST: plugin_list("disabled")}))
        self.assertEqual((result["outcome"], result["readiness"], code), ("not_ready", "disabled", hc.EXIT_NOT_READY))


class MainTests(TempCase):
    def test_json_output_is_deterministic(self):
        pkg = make_package(self.tmp / "pkg")
        text = publish(pkg)
        outputs = []
        for _ in range(2):
            runner = FakeRunner({LIST: plugin_list(), REF: ref(SHA_A), release_cmd(SHA_A): ok(text)})
            buffer = io.StringIO()
            with mock.patch.object(hc, "plugin_root", return_value=pkg), contextlib.redirect_stdout(buffer):
                code = hc.main(["status", "--json"], run=runner)
            self.assertEqual(code, hc.EXIT_OK)
            outputs.append(buffer.getvalue())
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(json.loads(outputs[0])["exit_code"], hc.EXIT_OK)

    def test_usage_error_does_not_reuse_outdated_code(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ctx:
            hc.main(["bogus"], run=FakeRunner({}))
        self.assertEqual(ctx.exception.code, hc.EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
