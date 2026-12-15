"""Shared input and config handling for the factory hooks.

Not a hook. `read_payload()` parses the one JSON object on stdin (a non-object
reads as an empty object; malformed JSON raises). `project_root(payload)`
returns `CLAUDE_PROJECT_DIR`, else the input's `cwd`, else None.
`load_config(root)` returns the object in `.factory/config.json` at the
project root, or None when the file is missing or is not an object.
`setting(config, section, key, default)` reads one setting with its default.
`project_and_config(payload)` returns both, or None when either is missing.
`ROUTING_NOTE` is the text of the routing note that two hooks print.
`routing_reminder(config)` says when: `session` (the default), `prompt` or `off`.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, Optional, Tuple

ROUTING_NOTE = (
    "In this repository a new request that will change files starts with the factory:intake skill, "
    "which picks a lane (fast, bug, full or queue). "
    "A question, a read-only request or a reply inside a running task needs none."
)


def read_payload() -> Dict[str, Any]:
    payload = json.loads(sys.stdin.read() or "{}")
    return payload if isinstance(payload, dict) else {}


def project_root(payload: Dict[str, Any]) -> Optional[str]:
    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd")
    return root if isinstance(root, str) and root else None


def load_config(root: str) -> Optional[Dict[str, Any]]:
    path = os.path.join(root, ".factory", "config.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as handle:
        config = json.load(handle)
    return config if isinstance(config, dict) else None


def setting(config: Dict[str, Any], section: str, key: str, default: Any) -> Any:
    block = config.get(section)
    if isinstance(block, dict) and key in block:
        return block[key]
    return default


def routing_reminder(config: Dict[str, Any]) -> Any:
    return setting(config, "routing", "reminder", "session")


def project_and_config(payload: Dict[str, Any]) -> Optional[Tuple[str, Dict[str, Any]]]:
    root = project_root(payload)
    if root is None:
        return None
    config = load_config(root)
    if config is None:
        return None
    return root, config
