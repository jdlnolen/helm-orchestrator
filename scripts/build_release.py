#!/usr/bin/env python3
"""Write or check release.json for the Helm plugin (standard library only).

release.json records the plugin identity, the version from plugin.json, and the
size and SHA-256 of every regular package file, excluding itself and ignored
runtime files. Output is deterministic: sorted paths and keys, no timestamps.
"""

import sys

if __name__ == "__main__" and not sys.flags.isolated:
    raise SystemExit("Run Helm release generation with python3 -I -B.")

import argparse
import json
import os
import stat
import tempfile
import types
from pathlib import Path

sys.dont_write_bytecode = True
# Resolve the single trusted sibling explicitly; do not expose the package directory
# to standard-library imports.
if __name__ == "__main__":
    source_path = Path(__file__).resolve().with_name("helm_check.py")
    # The checkout is authorized source. Load its actual bytes, never a .pyc cache.
    if source_path.is_symlink():
        raise SystemExit("Release helper must be a regular source file.")
    fd = os.open(source_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise SystemExit("Release helper must be a regular source file.")
        source = handle.read()
    hc = types.ModuleType("helm_check")
    hc.__file__ = str(source_path)
    exec(compile(source, str(source_path), "exec"), hc.__dict__)
else:
    import helm_check as hc


class ReleaseError(Exception):
    pass


def build_release(root) -> dict:
    root = Path(root)
    manifest = hc.read_json_file(root / "plugin.json")
    if not isinstance(manifest, dict) or manifest.get("name") != hc.PLUGIN:
        raise ReleaseError(f"plugin.json is missing, unreadable or not named {hc.PLUGIN!r}")
    version = manifest.get("version")
    if not isinstance(version, str) or not hc.VERSION_RE.fullmatch(version):
        raise ReleaseError("plugin.json has no valid version")

    files, unsupported = hc.scan_package(root)
    if unsupported:
        raise ReleaseError(f"package contains non-regular files: {', '.join(unsupported)}")

    guide = files.get("README.md")
    try:
        guide_lines = guide.read_text(encoding="utf-8").splitlines() if guide else []
    except (OSError, UnicodeError) as exc:
        raise ReleaseError(f"README.md is unreadable for release {version}") from exc
    release_note = f"> **New in {version}**. "
    if not any(line.startswith(release_note) and line[len(release_note):].strip()
               for line in guide_lines):
        raise ReleaseError(f"Update the README.md onboarding guide for {version} and add a release note "
                           f"starting with {release_note.strip()!r}")

    entries = []
    for rel in sorted(files):
        problem = hc.path_problem(rel)
        if problem:
            raise ReleaseError(f"{rel}: {problem}")
        size, digest = hc.hash_file(files[rel])
        entries.append({"path": rel, "sha256": digest, "size": size})

    release = {
        "branch": hc.BRANCH,
        "files": entries,
        "marketplace": hc.MARKETPLACE,
        "name": hc.PLUGIN,
        "repository": hc.REPOSITORY,
        "schema": hc.RELEASE_SCHEMA,
        "version": version,
    }
    try:
        hc.validate_release(release)
    except hc.CheckError as exc:
        raise ReleaseError(str(exc)) from None
    return release


def render(release: dict) -> str:
    return json.dumps(release, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write or check the Helm release inventory.")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if release.json is missing or stale instead of writing it")
    args = parser.parse_args(argv)
    root = hc.plugin_root()
    try:
        release = build_release(root)
    except ReleaseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    text = render(release)
    target = root / hc.RELEASE_FILE
    summary = f"{hc.PLUGIN} {release['version']}, {len(release['files'])} files"
    if args.check:
        try:
            current = target.read_text(encoding="utf-8")
        except OSError:
            current = None
        if current != text:
            print(f"{hc.RELEASE_FILE} is missing or stale; run scripts/build_release.py", file=sys.stderr)
            return 1
        print(f"{hc.RELEASE_FILE} is current: {summary}")
        return 0
    # Replace the directory entry atomically. Never open an existing target for writing.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=root, prefix=".release-", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(text)
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(f"wrote {hc.RELEASE_FILE}: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
