"""Shared work-tree fingerprint and per-session turn state for the factory hooks.

Not a hook.

`work_tree_top(root)` returns the git top-level directory when `root` is inside
a git work tree, else None.

`fingerprint(top)` returns `(fingerprint, clean)`. The fingerprint is a sha256,
taken at the git top-level directory, over `git rev-parse --verify -q HEAD`
(empty with no commits), `git status --porcelain=v1 -z`,
`git diff --no-color --no-ext-diff --binary HEAD` (without `HEAD` when there
are no commits) and the path and content hash of every untracked, non-ignored
file; an untracked file larger than 1 MB, and every untracked file once 32 MB
of content have been hashed, contributes its size and modification time instead
of its content. `clean` is true when the status output is empty.
Every git call runs with `GIT_OPTIONAL_LOCKS=0`.

State is one JSON file per project and session, in `CLAUDE_PLUGIN_DATA` if
set, else `<system temp dir>/software-factory-hooks/`, named
`turn-<first 12 hex of sha1(real path of the project root)>-<session id>.json`.
Characters of the session id outside `[A-Za-z0-9_.-]` become `_`; a missing id
becomes `unknown`. Fields: `turn_start_fingerprint`, `passed_fingerprint`,
`released_fingerprint`, `blocked_fingerprint`, `consecutive_blocks`.

`state_path(root, session_id)` returns the file path. `load(path)` returns the
state, or None when the file is missing or unreadable. `save(path, state)`
replaces the file in one step (temporary file, then rename). `empty_state()`
returns a state with every field at its initial value. `close_turn(state)`
clears `turn_start_fingerprint` and `blocked_fingerprint` and resets
`consecutive_blocks`. `prune()` deletes state files in the state directory not
modified for 30 days.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple

STATE_FIELDS = (
    "turn_start_fingerprint",
    "passed_fingerprint",
    "released_fingerprint",
    "blocked_fingerprint",
    "consecutive_blocks",
)
STATE_FILE_PREFIX = "turn-"
TEMPORARY_FILE_PREFIX = ".turn-"
PRUNE_AFTER_SECONDS = 30 * 24 * 60 * 60
LARGE_FILE_BYTES = 1024 * 1024
CONTENT_HASH_BUDGET_BYTES = 32 * 1024 * 1024
GIT_TIMEOUT_SECONDS = 30
READ_CHUNK_BYTES = 1 << 16


def run_git(args: List[str], cwd: str) -> Tuple[int, bytes]:
    # GIT_OPTIONAL_LOCKS=0: without it git status takes index.lock and can make a git command running at the same time fail.
    completed = subprocess.run(
        ["git"] + args,
        cwd=cwd,
        env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    return completed.returncode, completed.stdout


def work_tree_top(root: str) -> Optional[str]:
    status, inside = run_git(["rev-parse", "--is-inside-work-tree"], root)
    if status != 0 or inside.strip() != b"true":
        return None
    status, top = run_git(["rev-parse", "--show-toplevel"], root)
    if status != 0:
        return None
    return top.decode("utf-8", errors="replace").strip() or None


def current_head(top: str) -> str:
    status, head = run_git(["rev-parse", "--verify", "-q", "HEAD"], top)
    return head.decode("ascii", errors="replace").strip() if status == 0 else ""


def untracked_file_digest(path: str, budget: int) -> Tuple[bytes, int]:
    if os.path.islink(path):
        return os.fsencode(os.readlink(path)), 0
    if not os.path.isfile(path):
        return b"", 0
    details = os.stat(path)
    if details.st_size > LARGE_FILE_BYTES or details.st_size > budget:
        return "size={0};mtime={1}".format(details.st_size, details.st_mtime_ns).encode("ascii"), 0
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(READ_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest().encode("ascii"), details.st_size


def untracked_files_digest(top: str) -> bytes:
    _, listing = run_git(["ls-files", "--others", "--exclude-standard", "-z"], top)
    digest = hashlib.sha256()
    budget = CONTENT_HASH_BUDGET_BYTES
    for relative in sorted(name for name in listing.split(b"\0") if name):
        file_digest, spent = untracked_file_digest(os.path.join(top, os.fsdecode(relative)), budget)
        budget -= spent
        digest.update(relative + b"\0")
        digest.update(file_digest)
        digest.update(b"\0")
    return digest.hexdigest().encode("ascii")


def fingerprint(top: str) -> Tuple[str, bool]:
    head = current_head(top)
    _, porcelain = run_git(["status", "--porcelain=v1", "-z"], top)
    diff_args = ["diff", "--no-color", "--no-ext-diff", "--binary"] + (["HEAD"] if head else [])
    _, diff = run_git(diff_args, top)
    digest = hashlib.sha256()
    for part in (head.encode("ascii"), porcelain, diff, untracked_files_digest(top)):
        digest.update(part)
        digest.update(b"\0\0")
    return digest.hexdigest(), not porcelain


def empty_state() -> Dict[str, Any]:
    state: Dict[str, Any] = {field: None for field in STATE_FIELDS}
    state["consecutive_blocks"] = 0
    return state


def close_turn(state: Dict[str, Any]) -> None:
    state["turn_start_fingerprint"] = None
    state["blocked_fingerprint"] = None
    state["consecutive_blocks"] = 0


def state_directory() -> str:
    configured = os.environ.get("CLAUDE_PLUGIN_DATA")
    if configured:
        return configured
    return os.path.join(tempfile.gettempdir(), "software-factory-hooks")


def state_path(root: str, session_id: Any) -> str:
    root_hash = hashlib.sha1(os.path.realpath(root).encode("utf-8")).hexdigest()[:12]
    session = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id) if isinstance(session_id, str) else ""
    name = "{0}{1}-{2}.json".format(STATE_FILE_PREFIX, root_hash, session or "unknown")
    return os.path.join(state_directory(), name)


def load(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, encoding="utf-8") as handle:
            stored = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(stored, dict):
        return None
    state = empty_state()
    state.update({field: stored[field] for field in STATE_FIELDS if field in stored})
    return state


def save(path: str, state: Dict[str, Any]) -> None:
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=TEMPORARY_FILE_PREFIX, suffix=".tmp", dir=directory)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump({field: state.get(field) for field in STATE_FIELDS}, stream)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.remove(temporary)
        raise


def prune() -> None:
    directory = state_directory()
    if not os.path.isdir(directory):
        return
    cutoff = time.time() - PRUNE_AFTER_SECONDS
    for name in os.listdir(directory):
        if not name.startswith((STATE_FILE_PREFIX, TEMPORARY_FILE_PREFIX)):
            continue
        path = os.path.join(directory, name)
        try:
            if os.path.isfile(path) and os.path.getmtime(path) < cutoff:
                os.remove(path)
        except OSError:
            continue
