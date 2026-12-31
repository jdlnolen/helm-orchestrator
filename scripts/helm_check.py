#!/usr/bin/env python3
"""Helm per-invocation freshness check and scoped updater (standard library only).

`status` (default) is read-only: it reads the upstream `main` commit through the
existing `gh` login, fetches release.json pinned at that commit, compares the
bytes of this plugin package with that inventory, and checks that
helm@jdlnolen-helm-public is installed, enabled and at the latest version. `update`
refreshes only the jdlnolen-helm-public marketplace, installs only helm@jdlnolen-helm-public,
and reverifies the installed package against the same pinned evidence.

Every external call is an argument array with a bounded timeout and no shell. It
starts an absolute tool from a supported host installation, never a project copy.
A tool in any other location is reported as unsupported and is not started.
Programs that the tool starts by name get a search path of verified directories.
Downloaded files are hashed, never executed or imported.

Exit codes: 0 ready/updated, 1 error/failed, 2 outdated, 3 unknown,
4 modified/mismatch, 5 not installed or disabled.
"""

import sys

if __name__ == "__main__" and not sys.flags.isolated:
    raise SystemExit("Run Helm freshness checks with an absolute path to a trusted Python and -I -B.")

import argparse
import fnmatch
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path

sys.dont_write_bytecode = True

PLUGIN = "helm"
MARKETPLACE = "jdlnolen-helm-public"
PLUGIN_ID = f"{PLUGIN}@{MARKETPLACE}"
REPOSITORY = "jdlnolen/helm-orchestrator"
GITHUB_HOST = "github.com"
MARKETPLACE_URL = f"https://{GITHUB_HOST}/{REPOSITORY}"
BRANCH = "main"
RELEASE_FILE = "release.json"
RELEASE_SCHEMA = 1

QUERY_TIMEOUT = 20
UPDATE_TIMEOUT = 180
MAX_RELEASE_BYTES = 1_000_000
MAX_INVENTORY_FILES = 5_000

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_OUTDATED = 2
EXIT_UNKNOWN = 3
EXIT_MODIFIED = 4
EXIT_NOT_READY = 5

UPGRADE_ARGS = ("codex", "plugin", "marketplace", "upgrade", MARKETPLACE, "--json")
ADD_ARGS = ("codex", "plugin", "add", PLUGIN_ID, "--json")
LIST_ARGS = ("codex", "plugin", "list", "--marketplace", MARKETPLACE, "--json")
MARKETPLACES_ARGS = ("codex", "plugin", "marketplace", "list", "--json")

HOST_TOOLS = frozenset({"codex", "gh", "git"})
# Tools that a launched tool can start by name. Only a marketplace refresh requires one.
CHILD_TOOLS = ("git", "gh")
REQUIRED_CHILD_TOOLS = {UPGRADE_ARGS: ("git",)}
SYSTEM_DIRECTORIES = ("/usr/bin", "/bin")
WINDOWS_SYSTEM_DIRECTORIES = ("C:/Windows/System32",)
# Inherited settings that make Git or Node run other programs, or use another repository
# or configuration. DEVELOPER_DIR selects the program behind the macOS /usr/bin/git.
EXECUTION_OVERRIDES = frozenset({
    "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_EXEC_PATH", "GIT_TEMPLATE_DIR", "GIT_SSH",
    "GIT_SSH_COMMAND", "GIT_PROXY_COMMAND", "GIT_ASKPASS", "SSH_ASKPASS", "GIT_EDITOR",
    "GIT_SEQUENCE_EDITOR", "GIT_PAGER", "GIT_EXTERNAL_DIFF", "DEVELOPER_DIR", "NODE_OPTIONS", "NODE_PATH",
})
EXECUTION_OVERRIDE_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")
WINDOWS = os.name == "nt"
PROJECT_MARKERS = (".git", "AGENTS.md", "CLAUDE.md")
# ELF, 64-bit Mach-O and universal Mach-O images. Windows images start with MZ.
NATIVE_MAGIC = (b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf")
CODEX_PACKAGE = ("node_modules", "@openai", "codex")

# Supported host installations: a prefix and the exact tool locations below it.
# `*` stays inside one path component and `{name}` is the tool name. PATH selects
# among these locations. It does not add one.
_BIN = ("bin/{name}", "bin/{name}-[0-9]*")
_NPM = ("lib/node_modules/@openai/codex/bin/codex.js",)
_BREW = ("Cellar/{name}/*/bin/{name}", "Cellar/{name}@*/*/bin/{name}", "Caskroom/{name}/*/{name}*")
SYSTEM_INSTALLS = {
    "/usr": _BIN + _NPM,
    "/usr/local": _BIN + _NPM + _BREW,
    "/opt/homebrew": _BIN + _NPM + _BREW,
    "/home/linuxbrew/.linuxbrew": _BIN + _NPM + _BREW,
    "/opt/local": _BIN + _NPM,
    "/Applications/Codex.app/Contents/Resources": ("codex",),
}
WINDOWS_SYSTEM_INSTALLS = {
    "C:/Program Files": ("Git/cmd/git.exe", "Git/bin/git.exe", "Git/mingw64/bin/git.exe",
                         "GitHub CLI/gh.exe", "nodejs/node.exe"),
}
# These prefixes are relative to the user's home directory.
PROFILE_INSTALLS = {
    ".local": _BIN + _NPM,
    ".npm-global": ("bin/codex",) + _NPM,
    ".nvm/versions/node": ("*/bin/node", "*/bin/codex", "*/lib/node_modules/@openai/codex/bin/codex.js"),
    ".codex/packages/standalone/releases": ("*/codex", "*/bin/codex"),
}
WINDOWS_PROFILE_INSTALLS = {
    "AppData/Roaming/npm": ("node_modules/@openai/codex/bin/codex.js",),
    "AppData/Local": ("Programs/Git/cmd/git.exe", "Programs/Git/bin/git.exe", "Programs/Git/mingw64/bin/git.exe",
                      "Programs/OpenAI/Codex/bin/codex.exe", "Microsoft/WinGet/Links/codex.exe",
                      "Microsoft/WinGet/Packages/OpenAI.Codex_*/codex*.exe"),
    ".codex/packages/standalone/releases": ("*/codex.exe", "*/bin/codex.exe"),
}

# Mirrors .gitignore plus VCS/cache directories; these never belong to a release.
IGNORED_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "work", "outputs"})
IGNORED_FILES = frozenset({".DS_Store", ".env", ".codex-marketplace-install.json"})
IGNORED_SUFFIXES = (".pyc", ".pyo", ".pyd")

SHA_RE = re.compile(r"[0-9a-f]{40}")
DIGEST_RE = re.compile(r"[0-9a-f]{64}")
VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:[-+][0-9A-Za-z.-]+)?")
TOKEN_RE = re.compile(r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]+")

# Manager failures are reported as failed; every other check failure is unknown.
FAILED_KINDS = frozenset({"manager_failed", "manager_output"})

_FAILURE_PATTERNS = (
    ("auth", ("auth login", "not logged in", "authentication", "bad credentials", "http 401", "credentials")),
    ("permission", ("http 403", "forbidden", "permission", "not accessible", "operation not permitted", "access denied")),
    ("not_found", ("http 404", "not found")),
    ("network", ("could not resolve", "no such host", "connect", "network", "timed out", "timeout", "tls",
                 "dial tcp", "unreachable", "temporarily unavailable")),
)


class CheckError(Exception):
    """A check that could not be completed; `kind` classifies why."""

    def __init__(self, kind: str, detail: str):
        super().__init__(detail)
        self.kind = kind
        self.detail = detail

    def as_dict(self) -> dict:
        return {"kind": self.kind, "detail": self.detail}


def plugin_root() -> Path:
    return Path(__file__).resolve().parent.parent


def summarize(text: str | None) -> str:
    """First non-empty line, with token-like strings redacted and length bounded."""
    line = next((part.strip() for part in (text or "").splitlines() if part.strip()), "no error output")
    return TOKEN_RE.sub("[redacted]", line)[:200]


def classify_failure(tool: str, returncode: int, stderr: str, default: str = "command_failed") -> CheckError:
    lowered = (stderr or "").lower()
    kind = next((kind for kind, needles in _FAILURE_PATTERNS if any(n in lowered for n in needles)), default)
    return CheckError(kind, f"{tool} exited {returncode}: {summarize(stderr)}")


def project_roots() -> list[Path]:
    """Directories whose files may be project-controlled. HOME is not itself a project."""
    try:
        cwd = Path(os.getcwd()).resolve(strict=True)
        home = Path(os.path.expanduser("~")).resolve()
    except (OSError, RuntimeError):
        raise CheckError("unsafe_cwd", "the current project directory could not be resolved") from None
    roots = [plugin_root()]
    if cwd != home and cwd not in home.parents:
        roots.append(cwd)
    for directory in (cwd, *cwd.parents):
        if directory == home:
            break
        if any(os.path.lexists(directory / marker) for marker in PROJECT_MARKERS):
            roots.append(directory)
    return roots


def _inside(path: Path, roots: list[Path]) -> bool:
    """Compare file identity, so path case and aliases do not hide a project directory."""
    return any(os.path.samefile(parent, root) for parent in (path, *path.parents) for root in roots)


def _host_file(path: Path, roots: list[Path]) -> Path:
    """Resolve links to a regular file outside project control."""
    try:
        target = path.resolve(strict=True)
        regular = stat.S_ISREG(os.stat(target).st_mode)
        controlled = _inside(target, roots)
    except (OSError, RuntimeError):
        raise CheckError("unsafe_tool", f"{path.name} could not be resolved safely") from None
    if not regular or controlled:
        raise CheckError("unsafe_tool", f"{path.name} does not resolve to a regular file outside the project")
    return target


def _same_directory(path: Path, root) -> bool:
    try:
        return os.path.samefile(path, root)
    except OSError:
        return False


def _is_host_install(path: Path, name: str) -> bool:
    """Match one supported installation location. A shared parent directory is not sufficient."""
    home = Path(os.path.expanduser("~"))
    system, profile = (
        (WINDOWS_SYSTEM_INSTALLS, WINDOWS_PROFILE_INSTALLS) if WINDOWS else (SYSTEM_INSTALLS, PROFILE_INSTALLS)
    )
    installs = [*system.items(), *((home / prefix, patterns) for prefix, patterns in profile.items())]
    parts = [part.lower() for part in path.parts]
    for prefix, patterns in installs:
        for pattern in patterns:
            wanted = pattern.format(name=name).lower().split("/")
            depth = len(wanted)
            if (len(path.parents) >= depth
                    and all(fnmatch.fnmatchcase(part, want) for part, want in zip(parts[-depth:], wanted))
                    and _same_directory(path.parents[depth - 1], prefix)):
                return True
    return False


def _is_native(target: Path, name: str) -> bool:
    """Accept an executable image under the tool's own name, not a script or shared launcher."""
    if not target.name.lower().startswith(name) or not os.access(target, os.X_OK):
        return False
    if WINDOWS and target.suffix.lower() != ".exe":
        return False
    try:
        with open(target, "rb") as handle:
            return handle.read(4).startswith((b"MZ",) if WINDOWS else NATIVE_MAGIC)
    except OSError:
        return False


def _is_codex_entry(target: Path) -> bool:
    """Match the official npm package layout and manifest; wrapper text is never parsed."""
    package = target.parent.parent
    if package.parts[-3:] != CODEX_PACKAGE or target != package / "bin" / "codex.js":
        return False
    manifest = read_json_file(package / "package.json")
    if not isinstance(manifest, dict) or manifest.get("name") != "@openai/codex":
        return False
    commands = manifest.get("bin")
    return isinstance(commands, dict) and commands.get("codex") == "bin/codex.js"


def _launch_form(directory: Path, name: str, roots: list[Path]) -> list[str] | None:
    """Return a shell-free argv prefix from one canonical directory, or None if the tool is absent.

    The lookup entry and its canonical target must both be supported host installations.
    The launch-form checks come after that and do not establish trust.
    """
    path = directory / (f"{name}.exe" if WINDOWS else name)
    if WINDOWS and name == "codex" and not os.path.lexists(path):
        path = directory.joinpath(*CODEX_PACKAGE, "bin", "codex.js")
    if os.path.lexists(path):
        target = _host_file(path, roots)
        if not (_is_host_install(path, name) and _is_host_install(target, name)):
            raise CheckError("unsupported_tool", f"{name} is not in a supported host installation")
        if _is_native(target, name):
            return [str(target)]
        if name == "codex" and _is_codex_entry(target):
            return [*resolve_tool("node", roots), str(target)]
        raise CheckError("unsupported_tool", f"{name} is not a verified native executable or supported entrypoint")
    if WINDOWS and any(os.path.lexists(directory / f"{name}{suffix}") for suffix in (".cmd", ".bat")):
        raise CheckError("unsupported_tool", f"{name} is available only through an unsupported batch wrapper")
    return None


def resolve_tool(name: str, roots: list[Path]) -> list[str]:
    """Select the first supported host installation on PATH, without cwd or PATHEXT lookup."""
    problem = None
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or not Path(entry).is_absolute():
            continue
        try:
            directory = Path(entry).resolve(strict=True)
            if _inside(directory, roots):
                continue
        except (OSError, RuntimeError):
            continue
        try:
            launch = _launch_form(directory, name, roots)
        except CheckError as exc:
            problem = problem or exc
            continue
        if launch:
            return launch
    raise problem or CheckError("missing_tool", f"{name} was not found in a trusted absolute PATH directory")


def launch_directory(executable: str, roots: list[Path]) -> str:
    """Use the verified tool's own directory, which is outside project discovery."""
    directory = Path(executable).parent
    try:
        usable = os.path.isdir(directory) and not _inside(directory, roots)
    except OSError:
        usable = False
    if not usable:
        raise CheckError("unsafe_cwd", "no trusted working directory is available for the tool")
    return str(directory)


def child_search_path(roots: list[Path], required: tuple[str, ...]) -> str:
    """Build PATH for the launched tool from verified tool directories and system directories.

    The inherited PATH only selects a verified tool. A directory that holds an unverified
    file under a child tool's name is left out, so a name lookup cannot select that file.
    """
    candidates = []
    for name in CHILD_TOOLS:
        try:
            candidates.append(Path(resolve_tool(name, roots)[0]).parent)
        except CheckError:
            if name in required:
                raise
    candidates += [Path(entry) for entry in (WINDOWS_SYSTEM_DIRECTORIES if WINDOWS else SYSTEM_DIRECTORIES)]
    kept: list[str] = []
    found: set[str] = set()
    for candidate in candidates:
        try:
            directory = candidate.resolve(strict=True)
            if str(directory) in kept or _inside(directory, roots):
                continue
            tools = [name for name in CHILD_TOOLS if _launch_form(directory, name, roots)]
        except (CheckError, OSError, RuntimeError):
            continue
        kept.append(str(directory))
        found.update(tools)
    # An empty PATH can mean the working directory, so it is not a safe fallback.
    if not kept or not found.issuperset(required):
        raise CheckError("unsupported_tool", "no verified search path is available for the programs the tool starts")
    return os.pathsep.join(kept)


def run_command(args: list[str], timeout: int) -> tuple[int, str, str]:
    """Run a logical tool command from a verified host path; return (returncode, stdout, stderr)."""
    if args[0] not in HOST_TOOLS:
        raise CheckError("unsupported_tool", f"{args[0]} is not a supported host tool")
    roots = project_roots()
    launch = resolve_tool(args[0], roots)
    cwd = launch_directory(launch[0], roots)
    search_path = child_search_path(roots, REQUIRED_CHILD_TOOLS.get(tuple(args), ()))
    env = {key: value for key, value in os.environ.items()
           if key not in EXECUTION_OVERRIDES and not key.startswith(EXECUTION_OVERRIDE_PREFIXES)}
    env.update(PATH=search_path, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1",
               GIT_TERMINAL_PROMPT="0", NO_COLOR="1")
    try:
        proc = subprocess.run(
            [*launch, *args[1:]],
            shell=False,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
            check=False,
        )
    except FileNotFoundError:
        raise CheckError("missing_tool", f"{args[0]} is not installed or not on PATH") from None
    except subprocess.TimeoutExpired:
        raise CheckError("timeout", f"{args[0]} did not finish within {timeout}s") from None
    except OSError as exc:
        raise CheckError("permission", f"{args[0]} could not be started: {exc.strerror}") from None
    return proc.returncode, proc.stdout, proc.stderr


def parse_json(text: str, what: str, kind: str = "malformed"):
    try:
        return json.loads(text)
    except ValueError:
        raise CheckError(kind, f"{what} was not valid JSON") from None


# --- Inventory ---------------------------------------------------------------


def is_ignored(parts) -> bool:
    parts = tuple(parts)
    if parts == (RELEASE_FILE,):
        return True
    if any(part in IGNORED_DIRS for part in parts[:-1]):
        return True
    name = parts[-1]
    return (
        name in IGNORED_FILES
        or name in IGNORED_DIRS
        or name.startswith(".env.")
        or name.endswith(IGNORED_SUFFIXES)
    )


def path_problem(path) -> str | None:
    """Why an inventory path is unsafe to join to a local root, or None if it is safe."""
    if not isinstance(path, str) or not path:
        return "not a non-empty string"
    if len(path) > 512:
        return "too long"
    if any(ord(char) < 32 or char == "\x7f" for char in path):
        return "control character"
    if "\\" in path:
        return "backslash"
    if path.startswith("/") or re.match(r"[A-Za-z]:", path):
        return "absolute path"
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return "empty, '.' or '..' segment"
    if is_ignored(parts):
        return "ignored or self-referential file"
    return None


def validate_release(data, label: str = RELEASE_FILE) -> dict:
    """Validate a release inventory before any local file is read on its behalf."""

    def bad(reason: str) -> CheckError:
        return CheckError("malformed", f"{label}: {reason}")

    if not isinstance(data, dict):
        raise bad("not a JSON object")
    if data.get("schema") != RELEASE_SCHEMA:
        raise bad("unsupported schema")
    if data.get("name") != PLUGIN or data.get("marketplace") != MARKETPLACE:
        raise bad(f"plugin identity is not {PLUGIN_ID}")
    if data.get("repository") != REPOSITORY or data.get("branch") != BRANCH:
        raise bad(f"release source is not {REPOSITORY} on {BRANCH}")
    version = data.get("version")
    if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
        raise bad("invalid version")
    entries = data.get("files")
    if not isinstance(entries, list) or not entries or len(entries) > MAX_INVENTORY_FILES:
        raise bad("files must be a non-empty list")
    files: dict[str, tuple[int, str]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise bad("file entry is not an object")
        path, size, digest = entry.get("path"), entry.get("size"), entry.get("sha256")
        problem = path_problem(path)
        if problem:
            raise bad(f"rejected path {repr(path)[:80]}: {problem}")
        if path in files:
            raise bad(f"duplicate path {path!r}")
        if type(size) is not int or size < 0:
            raise bad(f"invalid size for {path!r}")
        if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest):
            raise bad(f"invalid sha256 for {path!r}")
        files[path] = (size, digest)
    return {"name": PLUGIN, "version": version, "files": files}


def hash_file(path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def scan_package(root, *, installed=False) -> tuple[dict[str, Path], list[str]]:
    """Map package-relative paths to regular files; list non-regular and unreadable entries.

    A directory that cannot be enumerated is unsupported. It is not evidence that no
    extra files exist.
    """
    root = Path(root)
    files: dict[str, Path] = {}
    unsupported: list[str] = []

    def record_error(exc: OSError) -> None:
        try:
            unsupported.append(Path(exc.filename).relative_to(root).as_posix())
        except (TypeError, ValueError):
            unsupported.append(".")

    for current, dirnames, filenames in os.walk(root, onerror=record_error):
        rel_dir = Path(current).relative_to(root).parts
        kept = []
        for name in sorted(dirnames):
            full = os.path.join(current, name)
            if os.path.islink(full):
                unsupported.append("/".join(rel_dir + (name,)))
                continue
            if (not installed and name in IGNORED_DIRS) or (installed and not rel_dir and name == ".git"):
                continue
            kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            parts = rel_dir + (name,)
            full = os.path.join(current, name)
            try:
                regular = stat.S_ISREG(os.lstat(full).st_mode)
            except OSError:
                regular = False
            if not regular:
                unsupported.append("/".join(parts))
                continue
            if installed:
                if parts in ((RELEASE_FILE,), (".codex-marketplace-install.json",)):
                    continue
            elif is_ignored(parts):
                continue
            files["/".join(parts)] = Path(full)
    return files, sorted(unsupported)


def compare_package(root, expected: dict[str, tuple[int, str]]) -> dict[str, list[str]]:
    """Compare package bytes with a validated inventory."""
    root = Path(root)
    real_root = os.path.realpath(root)
    present, unsupported = scan_package(root, installed=True)
    missing, changed = [], []
    for rel, recorded in sorted(expected.items()):
        target = root.joinpath(*rel.split("/"))
        try:
            mode = os.lstat(target).st_mode
        except OSError:
            missing.append(rel)
            continue
        if not stat.S_ISREG(mode) or not os.path.realpath(target).startswith(real_root + os.sep):
            changed.append(rel)
            continue
        try:
            if hash_file(target) != recorded:
                changed.append(rel)
        except OSError:
            changed.append(rel)
    extra = sorted(set(present) - set(expected))
    return {"changed": changed, "extra": extra, "missing": missing, "unsupported": unsupported}


def is_clean(differences: dict[str, list[str]]) -> bool:
    return not any(differences.values())


def parse_version(value):
    match = VERSION_RE.fullmatch(value) if isinstance(value, str) else None
    return tuple(int(group) for group in match.groups()[:3]) if match else None


def read_json_file(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def local_identity(root) -> tuple[str | None, dict | None]:
    """Return the local plugin.json version and the local release inventory, if valid."""
    root = Path(root)
    manifest = read_json_file(root / "plugin.json")
    version = None
    if isinstance(manifest, dict) and manifest.get("name") == PLUGIN and isinstance(manifest.get("version"), str):
        version = manifest["version"]
    try:
        release = validate_release(read_json_file(root / RELEASE_FILE), f"local {RELEASE_FILE}")
    except CheckError:
        release = None
    return version, release


def assess_package(root, release: dict, local_release: dict | None):
    """Classify a package as current, outdated (an intact other release) or modified."""
    differences = compare_package(root, release["files"])
    if is_clean(differences):
        return "current", differences, None
    if local_release is not None and is_clean(compare_package(root, local_release["files"])):
        local, latest = parse_version(local_release["version"]), parse_version(release["version"])
        if local is not None and latest is not None and local > latest:
            return "modified", differences, "local release is newer than upstream"
        return "outdated", differences, None
    return "modified", differences, None


# --- Upstream ----------------------------------------------------------------


def fetch_head_sha(run) -> str:
    args = ["gh", "api", "--hostname", GITHUB_HOST, "--method", "GET",
            f"repos/{REPOSITORY}/git/ref/heads/{BRANCH}"]
    code, out, err = run(args, QUERY_TIMEOUT)
    if code != 0:
        raise classify_failure("gh api", code, err)
    data = parse_json(out, "branch reference")
    target = data.get("object") if isinstance(data, dict) else None
    sha = target.get("sha") if isinstance(target, dict) else None
    if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
        raise CheckError("malformed", f"{BRANCH} reference did not include a commit SHA")
    return sha


def fetch_release(run, sha: str) -> dict:
    if not SHA_RE.fullmatch(sha):
        raise CheckError("malformed", "refusing to fetch release.json at a non-SHA revision")
    args = [
        "gh", "api", "--hostname", GITHUB_HOST, "--method", "GET",
        "-H", "Accept: application/vnd.github.raw+json",
        f"repos/{REPOSITORY}/contents/{RELEASE_FILE}?ref={sha}",
    ]
    code, out, err = run(args, QUERY_TIMEOUT)
    if code != 0:
        raise classify_failure("gh api", code, err)
    if len(out.encode("utf-8")) > MAX_RELEASE_BYTES:
        raise CheckError("malformed", f"upstream {RELEASE_FILE} exceeds {MAX_RELEASE_BYTES} bytes")
    return validate_release(parse_json(out, f"upstream {RELEASE_FILE}"), f"upstream {RELEASE_FILE}")


# --- Installation ------------------------------------------------------------


def verify_marketplace_source(run) -> None:
    code, out, err = run(list(MARKETPLACES_ARGS), QUERY_TIMEOUT)
    if code != 0:
        raise classify_failure("codex plugin marketplace list", code, err)
    data = parse_json(out, "codex plugin marketplace list output")
    entries = data.get("marketplaces") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise CheckError("malformed", "codex marketplace output has no marketplaces list")

    registered = [
        entry for entry in entries
        if isinstance(entry, dict) and entry.get("name") == MARKETPLACE
    ]
    entry = registered[0] if len(registered) == 1 else {}
    source = entry.get("marketplaceSource")
    if (not isinstance(source, dict)
            or source.get("sourceType") != "git"
            or source.get("source") not in (MARKETPLACE_URL, f"{MARKETPLACE_URL}.git")):
        raise CheckError("marketplace_source", f"Register {MARKETPLACE} from {MARKETPLACE_URL} before updating.")

    root = entry.get("root")
    if not isinstance(root, str) or not os.path.isabs(root):
        raise CheckError("marketplace_branch", "The marketplace snapshot path is unavailable.")
    code, head, _ = run(["git", "-C", root, "symbolic-ref", "--quiet", "HEAD"], QUERY_TIMEOUT)
    if code != 0 or head.strip() != f"refs/heads/{BRANCH}":
        raise CheckError("marketplace_branch", f"Register {MARKETPLACE} with --ref {BRANCH} before updating.")


def parse_plugin_list(data) -> dict:
    """Read `codex plugin list --json` output: {"installed": [...], "available": [...]}."""
    installed = data.get("installed") if isinstance(data, dict) else None
    if not isinstance(installed, list):
        return {"state": "unknown", "kind": "malformed", "detail": "codex plugin list output has no installed list"}
    for entry in installed:
        if not isinstance(entry, dict) or entry.get("installed") is False:
            continue
        if entry.get("pluginId") != PLUGIN_ID and not (
            entry.get("name") == PLUGIN and entry.get("marketplaceName") == MARKETPLACE
        ):
            continue
        enabled = entry.get("enabled")
        if not isinstance(enabled, bool):
            return {"state": "unknown", "kind": "malformed", "detail": f"{PLUGIN_ID} entry has no enabled flag"}
        result = {"state": "enabled" if enabled else "disabled"}
        if isinstance(entry.get("version"), str):
            result["version"] = entry["version"]
        return result
    return {"state": "absent"}


def check_installation(run) -> dict:
    """Read-only installed/enabled lookup through the Codex plugin manager."""
    try:
        code, out, err = run(list(LIST_ARGS), QUERY_TIMEOUT)
        if code != 0:
            raise classify_failure("codex plugin list", code, err)
        return parse_plugin_list(parse_json(out, "codex plugin list output"))
    except CheckError as exc:
        return {"state": "unknown", **exc.as_dict()}


def installation_gate(installation: dict, latest_version: str | None) -> tuple[str, int]:
    """Readiness of the installed plugin, given a package already verified as current."""
    state = installation.get("state")
    if state == "enabled" and installation.get("version") == latest_version:
        return "ready", EXIT_OK
    if state == "enabled":
        return "installed_version_mismatch", EXIT_OUTDATED
    if state == "disabled":
        return "disabled", EXIT_NOT_READY
    if state == "absent":
        return "not_installed", EXIT_NOT_READY
    return "installation_unknown", EXIT_UNKNOWN


# --- Actions -----------------------------------------------------------------


def check_status(root, run=run_command) -> tuple[dict, int]:
    root = Path(root)
    local_version, local_release = local_identity(root)
    result = {
        "action": "status",
        "plugin": PLUGIN_ID,
        "repository": REPOSITORY,
        "branch": BRANCH,
        "plugin_root": str(root),
        "installation": check_installation(run),
        "local_version": local_version,
        "latest_version": None,
        "upstream_revision": None,
        "freshness": "unknown",
        "readiness": "unknown",
        "ready": False,
    }
    try:
        sha = fetch_head_sha(run)
        result["upstream_revision"] = sha
        release = fetch_release(run, sha)
    except CheckError as exc:
        result["unverified"] = exc.as_dict()
        return result, EXIT_UNKNOWN
    result["latest_version"] = release["version"]
    freshness, differences, note = assess_package(root, release, local_release)
    result["freshness"] = freshness
    result["differences"] = differences
    if note:
        result["detail"] = note
    if freshness != "current":
        result["readiness"] = freshness
        return result, EXIT_OUTDATED if freshness == "outdated" else EXIT_MODIFIED
    readiness, code = installation_gate(result["installation"], release["version"])
    result["readiness"] = readiness
    result["ready"] = code == EXIT_OK
    return result, code


def _find_key(node, keys):
    """Breadth-first search for the first string value under any of `keys`."""
    queue = [node]
    while queue:
        current = queue.pop(0)
        if isinstance(current, dict):
            for key in keys:
                if isinstance(current.get(key), str):
                    return current[key]
            queue.extend(current.values())
        elif isinstance(current, list):
            queue.extend(current)
    return None


def installed_path_from(output: str) -> Path:
    data = parse_json(output, "codex plugin add output", kind="manager_output")
    path = _find_key(data, ("installedPath", "installed_path"))
    if not isinstance(path, str) or not os.path.isabs(path) or not os.path.isdir(path):
        raise CheckError("manager_output", "codex plugin add did not report an existing absolute installedPath")
    manifest = read_json_file(Path(path) / "plugin.json")
    if not isinstance(manifest, dict) or manifest.get("name") != PLUGIN or not parse_version(manifest.get("version")):
        raise CheckError("manager_output", "codex plugin add installedPath is not a valid Helm package")
    return Path(path)


def _run_manager(run, args) -> str:
    code, out, err = run(list(args), UPDATE_TIMEOUT)
    if code != 0:
        raise classify_failure(" ".join(args[:-2]), code, err, default="manager_failed")
    return out


def _finish(result: dict, outcome: str, code: int, detail: str | None) -> tuple[dict, int]:
    result["outcome"] = outcome
    if detail:
        result["detail"] = detail
    return result, code


def _stop(result: dict, exc: CheckError, detail: str) -> tuple[dict, int]:
    result["unverified"] = exc.as_dict()
    if exc.kind in FAILED_KINDS:
        return _finish(result, "failed", EXIT_ERROR, detail)
    return _finish(result, "unknown", EXIT_UNKNOWN, detail)


def _update(root, run) -> tuple[dict, int]:
    result = {
        "action": "update",
        "plugin": PLUGIN_ID,
        "repository": REPOSITORY,
        "branch": BRANCH,
        "local_version": local_identity(root)[0],
        "latest_version": None,
        "upstream_revision": None,
        "installed_revision": None,
        "installed_path": None,
        "installed_version": None,
        "commands": [],
        "outcome": "unknown",
    }
    try:
        sha = fetch_head_sha(run)
        result["upstream_revision"] = sha
        release = fetch_release(run, sha)
        result["latest_version"] = release["version"]
    except CheckError as exc:
        return _stop(result, exc, "Upstream release could not be verified; nothing was changed.")

    try:
        verify_marketplace_source(run)
    except CheckError as exc:
        return _stop(result, exc, "Marketplace source could not be verified. The update made no changes.")

    try:
        output = ""
        for args in (UPGRADE_ARGS, ADD_ARGS):
            result["commands"].append(" ".join(args))
            output = _run_manager(run, args)
        installed = installed_path_from(output)
    except CheckError as exc:
        return _stop(result, exc, "The plugin manager did not complete a verifiable install; run `$helm status package`.")

    result["installed_path"] = str(installed)
    result["installed_version"] = local_identity(installed)[0]
    differences = compare_package(installed, release["files"])
    result["differences"] = differences

    # Reconfirm the branch: a push during refresh may have changed what was installed.
    try:
        latest = fetch_head_sha(run)
        moved = fetch_release(run, latest) if latest != sha else None
    except CheckError as exc:
        if is_clean(differences):
            result["installed_revision"] = sha
        return _stop(result, exc, "Could not reconfirm the upstream branch after refresh; the install is not verified as latest.")

    if moved is None:
        if is_clean(differences):
            result["installed_revision"] = sha
            return _finish(result, "updated", EXIT_OK, None)
        return _finish(result, "mismatch", EXIT_MODIFIED, "Installed package does not match the pinned upstream release.")

    result["upstream_revision"] = latest
    result["latest_version"] = moved["version"]
    moved_differences = compare_package(installed, moved["files"])
    result["differences"] = moved_differences
    if is_clean(moved_differences):
        result["installed_revision"] = latest
        return _finish(result, "updated", EXIT_OK, "Branch moved during refresh; installed package matches the newer revision.")
    if is_clean(differences):
        result["installed_revision"] = sha
        return _finish(result, "outdated", EXIT_OUTDATED,
                       "Branch moved during refresh; installed package matches the earlier revision. Send `$helm update` again.")
    return _finish(result, "mismatch", EXIT_MODIFIED, "Installed package matches neither upstream revision seen during refresh.")


def run_update(root, run=run_command) -> tuple[dict, int]:
    result, code = _update(Path(root), run)
    result["installation"] = check_installation(run)
    if code == EXIT_OK:
        readiness, code = installation_gate(result["installation"], result["latest_version"])
        result["readiness"] = readiness
        if code != EXIT_OK:
            result["outcome"] = "not_ready"
    return result, code


# --- CLI ---------------------------------------------------------------------

_STATUS_HINTS = {
    "outdated": f"A newer Helm release is available. Send `$helm update` to refresh {PLUGIN_ID}.",
    "modified": "The local package differs from the pinned upstream release; it is not treated as current.",
    "unknown": "Freshness is unverified; Helm is not claiming to be current.",
    "not_installed": f"{PLUGIN_ID} is not installed; status does not install it.",
    "disabled": f"{PLUGIN_ID} is installed but disabled.",
    "installed_version_mismatch": f"The installed {PLUGIN_ID} version differs from the latest release. Send `$helm update`.",
    "installation_unknown": "Installation status is unverified; Helm is not claiming to be ready.",
}


def render_text(result: dict) -> str:
    state = result.get("readiness") if result.get("action") == "status" else result.get("outcome")
    lines = [f"Helm {result.get('action', 'check')}: {state or 'error'}"]
    for key in ("freshness", "local_version", "installed_version", "latest_version", "upstream_revision",
                "installed_revision", "plugin_root", "installed_path", "detail", "error"):
        if result.get(key):
            lines.append(f"  {key.replace('_', ' ')}: {result[key]}")
    installation = result.get("installation")
    if installation:
        extras = [installation[key] for key in ("version", "detail") if installation.get(key)]
        lines.append(f"  installation: {installation.get('state')}" + (f" ({'; '.join(extras)})" if extras else ""))
    for name, paths in sorted((result.get("differences") or {}).items()):
        if paths:
            lines.append(f"  {name}: {', '.join(paths)}")
    problem = result.get("unverified")
    if problem:
        lines.append(f"  unverified ({problem['kind']}): {problem['detail']}")
    if result.get("action") == "status" and state in _STATUS_HINTS:
        lines.append(_STATUS_HINTS[state])
    return "\n".join(lines)


class _Parser(argparse.ArgumentParser):
    def error(self, message):  # keep exit code 2 reserved for "outdated"
        self.print_usage(sys.stderr)
        self.exit(EXIT_ERROR, f"{self.prog}: error: {message}\n")


def main(argv=None, run=run_command) -> int:
    parser = _Parser(description=f"Check Helm freshness or update {PLUGIN_ID}.")
    parser.add_argument("action", nargs="?", default="status", choices=("status", "update"))
    parser.add_argument("--json", action="store_true", help="print deterministic JSON")
    args = parser.parse_args(argv)
    root = plugin_root()
    if not (root / "plugin.json").is_file():
        result, code = {"action": args.action, "plugin": PLUGIN_ID, "error": f"plugin.json not found under {root}"}, EXIT_ERROR
    else:
        try:
            result, code = (check_status if args.action == "status" else run_update)(root, run)
        except Exception as exc:  # report, never fall through to an implied "ready"
            result, code = {"action": args.action, "plugin": PLUGIN_ID, "error": f"{type(exc).__name__}: {exc}"}, EXIT_ERROR
    result["exit_code"] = code
    print(json.dumps(result, indent=2, sort_keys=True) if args.json else render_text(result))
    return code


if __name__ == "__main__":
    sys.exit(main())
