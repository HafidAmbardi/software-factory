#!/usr/bin/env python3
"""UserPromptSubmit hook: routing note, then the turn snapshot.

Reads one JSON object on stdin and uses `prompt` and `session_id`. The project
root is `CLAUDE_PROJECT_DIR`, else the input's `cwd`. Without
`.factory/config.json` at the project root it does nothing.

Routing note: when `routing.reminder` is `prompt` and the prompt, after leading
whitespace, does not start with `/`, prints the note (plain text, at most 600
characters) to stdout and flushes it.

Turn snapshot, taken after the note: when `hooks.verify_on_stop` is not false,
the project is inside a git work tree, and the session's state (module
`turn_state` beside this script) has no `turn_start_fingerprint`, stores the
current work-tree fingerprint there. A prompt that arrives while a turn is
still open does not replace the snapshot.

It always exits 0, including on any internal error.
"""
from __future__ import annotations

import sys
from typing import Any, Dict


def wants_routing_note(payload: Dict[str, Any], config: Dict[str, Any]) -> bool:
    import hook_context

    if hook_context.setting(config, "routing", "reminder", "prompt") != "prompt":
        return False
    prompt = payload.get("prompt")
    return not (isinstance(prompt, str) and prompt.lstrip().startswith("/"))


def take_turn_snapshot(root: str, session_id: Any) -> None:
    import turn_state

    top = turn_state.work_tree_top(root)
    if top is None:
        return
    path = turn_state.state_path(root, session_id)
    state = turn_state.load(path) or turn_state.empty_state()
    if state.get("turn_start_fingerprint"):
        return
    state["turn_start_fingerprint"], _ = turn_state.fingerprint(top)
    turn_state.save(path, state)


def main() -> int:
    import hook_context

    payload = hook_context.read_payload()
    found = hook_context.project_and_config(payload)
    if found is None:
        return 0
    root, config = found
    if wants_routing_note(payload, config):
        sys.stdout.write(hook_context.ROUTING_NOTE + "\n")
        sys.stdout.flush()
    if hook_context.setting(config, "hooks", "verify_on_stop", True) is not False:
        take_turn_snapshot(root, payload.get("session_id"))
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
