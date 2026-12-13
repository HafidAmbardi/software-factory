#!/usr/bin/env python3
"""Report facts about a repository as one JSON object on stdout.

Usage: detect_repo.py [--repo PATH] [--github]

--repo defaults to the current directory. The script never writes to the
repository. Without --github it makes no network call; with --github it calls
only the gh command, each call limited to 15 seconds, and a failed call yields
null for the field it feeds.

Output keys: root, git, github (only with --github and a GitHub remote),
languages, package_managers, tooling, scripts, ci, containers, database,
deploy, observability, agent_files, secrets_hygiene, size. Values that cannot
be read are null or empty lists. No absolute path is ever printed.

Exit status: 0 when the report was produced, 2 when --repo is not a directory
(the JSON then carries an error string).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import urlsplit

COMMAND_TIMEOUT = 15
MAX_WALK_DEPTH = 4
MAX_LINE_COUNT_BYTES = 2_000_000
SKIPPED_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "dist",
    "build",
    "vendor",
    "target",
    ".next",
    ".turbo",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "coverage",
}

LANGUAGE_MANIFESTS = [
    ("package.json", "javascript"),
    ("pyproject.toml", "python"),
    ("requirements.txt", "python"),
    ("go.mod", "go"),
    ("Cargo.toml", "rust"),
    ("pom.xml", "java"),
    ("build.gradle", "java"),
    ("build.gradle.kts", "kotlin"),
    ("Gemfile", "ruby"),
    ("composer.json", "php"),
]

LOCKFILES = [
    ("package-lock.json", "npm"),
    ("pnpm-lock.yaml", "pnpm"),
    ("yarn.lock", "yarn"),
    ("bun.lock", "bun"),
    ("bun.lockb", "bun"),
    ("uv.lock", "uv"),
    ("poetry.lock", "poetry"),
    ("Pipfile.lock", "pipenv"),
]

DEPENDENCY_TOOLING = {
    "pytest": [("test", "pytest")],
    "vitest": [("test", "vitest")],
    "jest": [("test", "jest")],
    "mocha": [("test", "mocha")],
    "@playwright/test": [("test", "playwright")],
    "ruff": [("lint", "ruff"), ("format", "ruff format")],
    "eslint": [("lint", "eslint")],
    "@biomejs/biome": [("lint", "biome"), ("format", "biome")],
    "flake8": [("lint", "flake8")],
    "pylint": [("lint", "pylint")],
    "mypy": [("typecheck", "mypy")],
    "pyright": [("typecheck", "pyright")],
    "typescript": [("typecheck", "tsc")],
    "black": [("format", "black")],
    "prettier": [("format", "prettier")],
}

PYPROJECT_SECTION_TOOLING = {
    "pytest": [("test", "pytest")],
    "ruff": [("lint", "ruff"), ("format", "ruff format")],
    "mypy": [("typecheck", "mypy")],
    "pyright": [("typecheck", "pyright")],
    "black": [("format", "black")],
}

CONFIG_FILE_TOOLING = [
    (re.compile(r"^pytest\.ini$"), [("test", "pytest")]),
    (re.compile(r"^conftest\.py$"), [("test", "pytest")]),
    (re.compile(r"^vitest\.config\.\w+$"), [("test", "vitest")]),
    (re.compile(r"^jest\.config\.\w+$"), [("test", "jest")]),
    (re.compile(r"^\.?ruff\.toml$"), [("lint", "ruff"), ("format", "ruff format")]),
    (re.compile(r"^\.eslintrc(\.\w+)?$"), [("lint", "eslint")]),
    (re.compile(r"^eslint\.config\.\w+$"), [("lint", "eslint")]),
    (re.compile(r"^biome\.jsonc?$"), [("lint", "biome"), ("format", "biome")]),
    (re.compile(r"^\.?mypy\.ini$"), [("typecheck", "mypy")]),
    (re.compile(r"^pyrightconfig\.json$"), [("typecheck", "pyright")]),
    (re.compile(r"^tsconfig\.json$"), [("typecheck", "tsc")]),
    (re.compile(r"^\.prettierrc(\.\w+)?$"), [("format", "prettier")]),
    (re.compile(r"^prettier\.config\.\w+$"), [("format", "prettier")]),
]

QUOTED_NAME = re.compile(r"[\"']\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
QUOTED_STRING = re.compile(r"\"[^\"]*\"|'[^']*'")

COMPOSE_FILES = ["docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"]
DATABASE_IMAGES = ["postgres", "mysql", "mariadb", "mongo", "redis"]
ENV_EXAMPLE_FILES = [".env.example", ".env.sample", ".env.template", ".env.dist"]
ENV_TEMPLATE_SUFFIXES = {"example", "sample", "template", "dist"}

AGENT_FILE_PATHS = [
    "AGENTS.md",
    "CLAUDE.md",
    ".claude/",
    ".claude/settings.json",
    ".mcp.json",
    ".cursor/",
    "CODING_STANDARDS.md",
    "GLOSSARY.md",
    "docs/adr/",
    ".factory/config.json",
    "scripts/verify",
]

CONVENTIONAL_DEFAULT_BRANCHES = ("main", "master")
REMOTE_HOSTS = [("github", "github"), ("gitlab", "gitlab"), ("bitbucket", "bitbucket")]


def run_command(args: List[str], cwd: Optional[Path] = None) -> Optional[subprocess.CompletedProcess]:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GH_PROMPT_DISABLED"] = "1"
    env["LC_ALL"] = "C"
    try:
        return subprocess.run(
            args,
            cwd=str(cwd) if cwd is not None else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            timeout=COMMAND_TIMEOUT,
            env=env,
        )
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def git_output(repo: Path, args: List[str]) -> Optional[str]:
    result = run_command(["git", "-C", str(repo)] + args)
    if result is None or result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace")


def read_text(path: Path) -> Optional[str]:
    try:
        if not path.is_file():
            return None
        return path.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return None


def count_lines(path: Path) -> Optional[int]:
    text = read_text(path)
    if text is None:
        return None
    return len(text.splitlines())


def is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def list_dir(path: Path) -> List[str]:
    try:
        return sorted(os.listdir(str(path)))
    except OSError:
        return []


def walk_files(repo: Path) -> List[str]:
    found: List[str] = []
    base_depth = len(repo.parts)

    def on_error(error: OSError) -> None:
        return None

    for current, dirs, files in os.walk(str(repo), onerror=on_error):
        current_path = Path(current)
        depth = len(current_path.parts) - base_depth
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS and depth < MAX_WALK_DEPTH)
        for name in sorted(files):
            found.append((current_path / name).relative_to(repo).as_posix())
    return found


def load_package_json(repo: Path) -> Optional[Dict[str, Any]]:
    text = read_text(repo / "package.json")
    if text is None:
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def package_json_dependencies(package: Optional[Dict[str, Any]]) -> Set[str]:
    names: Set[str] = set()
    if package is None:
        return names
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        section = package.get(key)
        if isinstance(section, dict):
            names.update(str(name).lower() for name in section)
    return names


def pyproject_sections(text: str) -> List[str]:
    return [match.group(1).strip().lower() for match in re.finditer(r"^\s*\[\[?\s*([^\]]+?)\s*\]\]?", text, re.M)]


def is_dependency_section(section: str) -> bool:
    return "dependencies" in section or "dependency-groups" in section or section.endswith(".dev")


def pyproject_dependencies(text: str) -> Set[str]:
    names: Set[str] = set()
    section = ""
    in_dependency_array = False
    for line in text.splitlines():
        header = re.match(r"^\s*\[\[?\s*([^\]]+?)\s*\]\]?", line)
        if header and not in_dependency_array:
            section = header.group(1).strip().lower()
            continue
        in_section = is_dependency_section(section)
        key = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*=", line)
        if key and not in_dependency_array:
            key_name = key.group(1).lower()
            in_dependency_array = "dependencies" in key_name or key_name == "requires"
            if in_section:
                names.add(normalize_python_name(key.group(1)))
        if in_section or in_dependency_array:
            for match in QUOTED_NAME.finditer(line):
                names.add(normalize_python_name(match.group(1)))
        if in_dependency_array and "]" in QUOTED_STRING.sub("", line):
            in_dependency_array = False
    return names


def requirements_dependencies(repo: Path) -> Set[str]:
    names: Set[str] = set()
    for file_name in list_dir(repo):
        if not re.match(r"^requirements.*\.(txt|in)$", file_name):
            continue
        text = read_text(repo / file_name) or ""
        for line in text.splitlines():
            match = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)", line)
            if match:
                names.add(normalize_python_name(match.group(1)))
    return names


def normalize_python_name(name: str) -> str:
    return re.sub(r"[._]+", "-", name).lower()


def detect_languages(repo: Path, root_files: List[str], package: Optional[Dict[str, Any]], js_deps: Set[str]) -> List[Dict[str, str]]:
    languages: List[Dict[str, str]] = []
    seen: Set[str] = set()

    def add(name: str, evidence: str) -> None:
        if name not in seen:
            seen.add(name)
            languages.append({"name": name, "evidence": evidence})

    for manifest, language in LANGUAGE_MANIFESTS:
        if manifest in root_files and is_file(repo / manifest):
            if manifest == "package.json" and ("tsconfig.json" in root_files or "typescript" in js_deps):
                add("typescript", "tsconfig.json" if "tsconfig.json" in root_files else "package.json")
            add(language, manifest)
    for file_name in root_files:
        if file_name.endswith(".csproj"):
            add("csharp", file_name)
    return languages


def detect_package_managers(root_files: List[str]) -> List[str]:
    managers: List[str] = []
    for lockfile, manager in LOCKFILES:
        if lockfile in root_files and manager not in managers:
            managers.append(manager)
    return managers


def detect_tooling(repo: Path, root_files: List[str], js_deps: Set[str], py_deps: Set[str], py_sections: List[str]) -> Dict[str, List[str]]:
    tooling: Dict[str, List[str]] = {"test": [], "lint": [], "typecheck": [], "format": []}

    def add_all(entries: Iterable[Tuple[str, str]]) -> None:
        for category, tool in entries:
            if tool not in tooling[category]:
                tooling[category].append(tool)

    for dependency in sorted(js_deps | py_deps):
        add_all(DEPENDENCY_TOOLING.get(dependency, []))
    for section in py_sections:
        for tool, entries in PYPROJECT_SECTION_TOOLING.items():
            if section == "tool." + tool or section.startswith("tool." + tool + "."):
                add_all(entries)
    for file_name in root_files:
        for pattern, entries in CONFIG_FILE_TOOLING:
            if pattern.match(file_name):
                add_all(entries)
    setup_cfg = read_text(repo / "setup.cfg") or ""
    if re.search(r"^\s*\[tool:pytest\]", setup_cfg, re.M):
        add_all([("test", "pytest")])
    if re.search(r"^\s*\[mypy\]", setup_cfg, re.M):
        add_all([("typecheck", "mypy")])
    for values in tooling.values():
        values.sort()
    return tooling


def makefile_targets(repo: Path) -> List[str]:
    targets: List[str] = []
    for name in ("Makefile", "makefile", "GNUmakefile"):
        text = read_text(repo / name)
        if text is None:
            continue
        for line in text.splitlines():
            match = re.match(r"^([A-Za-z0-9][A-Za-z0-9_./-]*(?:\s+[A-Za-z0-9][A-Za-z0-9_./-]*)*)\s*:(?![=:])", line)
            if not match:
                continue
            for target in match.group(1).split():
                if "%" not in target and target not in targets:
                    targets.append(target)
        break
    return targets


def detect_scripts(repo: Path, package: Optional[Dict[str, Any]]) -> Dict[str, List[str]]:
    package_scripts: List[str] = []
    if package is not None and isinstance(package.get("scripts"), dict):
        package_scripts = [str(name) for name in package["scripts"]]
    return {"package_json": package_scripts, "makefile": makefile_targets(repo)}


def detect_ci(repo: Path) -> List[str]:
    workflows = repo / ".github" / "workflows"
    return [name for name in list_dir(workflows) if name.endswith((".yml", ".yaml")) and is_file(workflows / name)]


def is_dockerfile(name: str) -> bool:
    return name == "Dockerfile" or name.startswith("Dockerfile.") or name.endswith(".Dockerfile") or name.endswith(".dockerfile")


def parse_compose(text: str) -> List[Tuple[str, Optional[str]]]:
    services: List[Tuple[str, Optional[str]]] = []
    in_services = False
    service_indent: Optional[int] = None
    current: Optional[str] = None
    images: Dict[str, Optional[str]] = {}
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if indent == 0:
            in_services = re.match(r"^services\s*:\s*$", stripped) is not None
            service_indent = None
            current = None
            continue
        if not in_services:
            continue
        if service_indent is None:
            service_indent = indent
        if indent == service_indent:
            match = re.match(r"^[\"']?([A-Za-z0-9._-]+)[\"']?\s*:", stripped)
            current = match.group(1) if match else None
            if current is not None and current not in images:
                images[current] = None
                services.append((current, None))
            continue
        if current is not None and indent > service_indent:
            image = re.match(r"^image\s*:\s*[\"']?([^\"'\s#]+)", stripped)
            if image and images.get(current) is None:
                images[current] = image.group(1)
    return [(name, images.get(name)) for name, _ in services]


def detect_containers(repo: Path, all_files: List[str], root_files: List[str]) -> Dict[str, List[str]]:
    dockerfiles = [path for path in all_files if is_dockerfile(path.rsplit("/", 1)[-1])]
    services: List[str] = []
    databases: List[str] = []
    for compose in COMPOSE_FILES:
        if compose not in root_files:
            continue
        for name, image in parse_compose(read_text(repo / compose) or ""):
            if name not in services:
                services.append(name)
            if image and any(db in image.lower() for db in DATABASE_IMAGES) and name not in databases:
                databases.append(name)
    return {"dockerfiles": dockerfiles, "compose_services": services, "compose_databases": databases}


def detect_database(repo: Path, all_files: List[str], root_files: List[str], js_deps: Set[str], py_deps: Set[str]) -> Dict[str, List[str]]:
    signals: List[str] = []

    def add(signal: str) -> None:
        if signal not in signals:
            signals.append(signal)

    if "prisma" in js_deps or "@prisma/client" in js_deps or any(p.endswith("schema.prisma") for p in all_files):
        add("prisma")
    if "drizzle-orm" in js_deps or "drizzle-kit" in js_deps or any(re.match(r"^drizzle\.config\.\w+$", f) for f in root_files):
        add("drizzle")
    if "alembic.ini" in root_files or "alembic" in py_deps or any(p.endswith("alembic/env.py") for p in all_files):
        add("alembic")
    if any(re.search(r"(^|/)migrations/0001_[^/]*\.py$", p) for p in all_files):
        add("django-migrations")
    if any(p.startswith("db/migrate/") and p.endswith(".rb") for p in all_files):
        add("rails-migrations")
    if is_dir(repo / "supabase") or any(dep.startswith("@supabase/") or dep == "supabase" for dep in js_deps | py_deps):
        add("supabase")
    if any(re.search(r"(^|/)migrations?/[^/]*\.sql$", p) for p in all_files):
        add("sql-migrations-dir")
    for name in ENV_EXAMPLE_FILES:
        text = read_text(repo / name)
        if text is not None and re.search(r"^\s*(export\s+)?DATABASE_URL\s*=", text, re.M):
            add("database-url-in-env-example")
            break
    return {"signals": signals}


def detect_deploy(repo: Path, all_files: List[str], root_files: List[str], dockerfiles: List[str]) -> Dict[str, List[str]]:
    signals: List[str] = []

    def add(signal: str) -> None:
        if signal not in signals:
            signals.append(signal)

    if "vercel.json" in root_files or is_dir(repo / ".vercel"):
        add("vercel")
    if "fly.toml" in root_files:
        add("fly")
    if any(f in root_files for f in ("wrangler.toml", "wrangler.json", "wrangler.jsonc")):
        add("cloudflare-workers")
    if "render.yaml" in root_files:
        add("render")
    if "railway.json" in root_files or "railway.toml" in root_files:
        add("railway")
    if any(p.endswith(".tf") for p in all_files):
        add("terraform")
    if any(re.search(r"(^|/)(Chart\.yaml|kustomization\.ya?ml)$", p) or re.match(r"^(k8s|kubernetes|helm)/", p) for p in all_files):
        add("kubernetes")
    if "Procfile" in root_files:
        add("procfile")
    if dockerfiles:
        add("docker")
    return {"signals": signals}


def detect_observability(js_deps: Set[str], py_deps: Set[str]) -> Dict[str, List[str]]:
    signals: List[str] = []
    deps = js_deps | py_deps
    checks = [
        ("posthog", lambda d: "posthog" in d),
        ("sentry", lambda d: "sentry" in d),
        ("opentelemetry", lambda d: "opentelemetry" in d),
        ("datadog", lambda d: "datadog" in d or d in ("dd-trace", "ddtrace")),
    ]
    for signal, check in checks:
        if any(check(dep) for dep in deps):
            signals.append(signal)
    return {"signals": signals}


def detect_agent_files(repo: Path) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for path in AGENT_FILE_PATHS:
        if path.endswith("/"):
            result[path] = is_dir(repo / path.rstrip("/"))
        else:
            result[path] = is_file(repo / path)
    result["agents_md_lines"] = count_lines(repo / "AGENTS.md")
    result["claude_md_lines"] = count_lines(repo / "CLAUDE.md")
    return result


def tracked_files(repo: Path, is_repo: bool) -> Optional[List[str]]:
    if not is_repo:
        return None
    output = git_output(repo, ["ls-files", "-z"])
    if output is None:
        return None
    return [path for path in output.split("\0") if path]


def is_env_file(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    if name == ".env":
        return True
    if name.startswith(".env."):
        return name[len(".env."):].lower() not in ENV_TEMPLATE_SUFFIXES
    return False


def detect_secrets_hygiene(repo: Path, is_repo: bool, tracked: Optional[List[str]]) -> Dict[str, Optional[bool]]:
    env_tracked: Optional[bool] = None
    covers: Optional[bool] = None
    if tracked is not None:
        env_tracked = any(is_env_file(path) for path in tracked)
    if is_repo:
        result = run_command(["git", "-C", str(repo), "check-ignore", "-q", "--no-index", ".env"])
        if result is not None and result.returncode in (0, 1):
            covers = result.returncode == 0
    return {"env_file_tracked": env_tracked, "gitignore_covers_env": covers}


def detect_size(repo: Path, tracked: Optional[List[str]]) -> Dict[str, Any]:
    if tracked is None:
        return {"tracked_files": None, "lines_by_extension": {}}
    counts: Counter = Counter()
    lines: Dict[str, int] = {}
    for path in tracked:
        name = path.rsplit("/", 1)[-1]
        if "." not in name.lstrip("."):
            continue
        extension = name.rsplit(".", 1)[-1].lower()
        full = repo / path
        try:
            if not full.is_file() or full.stat().st_size > MAX_LINE_COUNT_BYTES:
                continue
            data = full.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8192]:
            continue
        counts[extension] += 1
        lines[extension] = lines.get(extension, 0) + data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
    top = [extension for extension, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:10]]
    return {"tracked_files": len(tracked), "lines_by_extension": {"." + extension: lines[extension] for extension in top}}


def strip_credentials_host(netloc: str) -> str:
    host = netloc.rsplit("@", 1)[-1]
    if host.startswith("["):
        return host.split("]", 1)[0] + "]"
    return host.split(":", 1)[0]


def parse_remote(url: str) -> Tuple[Optional[str], Optional[str]]:
    url = url.strip()
    if not url:
        return None, None
    host: Optional[str] = None
    path: Optional[str] = None
    if "://" in url:
        try:
            parts = urlsplit(url)
            host = strip_credentials_host(parts.netloc)
            path = parts.path
        except ValueError:
            return None, None
    else:
        match = re.match(r"^(?:[^@/]+@)?([^:/]+):(.+)$", url)
        if match:
            host = match.group(1)
            path = match.group(2)
    if not host or path is None:
        return None, None
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[: -len(".git")]
    segments = [segment for segment in path.split("/") if segment]
    slug = "/".join(segments) if len(segments) >= 2 else None
    return host.lower(), slug


def classify_host(host: Optional[str]) -> Optional[str]:
    if host is None:
        return None
    for needle, name in REMOTE_HOSTS:
        if needle in host:
            return name
    return "other"


def remote_url(repo: Path) -> Optional[str]:
    url = git_output(repo, ["remote", "get-url", "origin"])
    if url is not None:
        return url.strip()
    remotes = git_output(repo, ["remote"])
    if not remotes:
        return None
    first = remotes.split()
    if not first:
        return None
    url = git_output(repo, ["remote", "get-url", first[0]])
    return url.strip() if url is not None else None


def default_branch(repo: Path) -> Optional[str]:
    origin_head = git_output(repo, ["symbolic-ref", "-q", "refs/remotes/origin/HEAD"])
    if origin_head:
        ref = origin_head.strip()
        prefix = "refs/remotes/origin/"
        if ref.startswith(prefix) and len(ref) > len(prefix):
            return ref[len(prefix):]
    for name in CONVENTIONAL_DEFAULT_BRANCHES:
        if git_output(repo, ["show-ref", "--verify", "-q", "refs/heads/" + name]) is not None:
            return name
    current = git_output(repo, ["symbolic-ref", "-q", "--short", "HEAD"])
    if current and current.strip():
        return current.strip()
    return None


def detect_git(repo: Path) -> Dict[str, Any]:
    inside = git_output(repo, ["rev-parse", "--is-inside-work-tree"])
    if inside is None or inside.strip() != "true":
        return {
            "is_repo": False,
            "default_branch": None,
            "has_commits": False,
            "remote_host": None,
            "remote_slug": None,
            "dirty": None,
        }
    host: Optional[str] = None
    slug: Optional[str] = None
    url = remote_url(repo)
    if url:
        host, slug = parse_remote(url)
    status = git_output(repo, ["status", "--porcelain"])
    return {
        "is_repo": True,
        "default_branch": default_branch(repo),
        "has_commits": git_output(repo, ["rev-parse", "--verify", "-q", "HEAD"]) is not None,
        "remote_host": classify_host(host),
        "remote_slug": slug,
        "dirty": None if status is None else bool(status.strip()),
    }


def gh_json(args: List[str]) -> Tuple[Optional[Any], Optional[str]]:
    result = run_command(["gh"] + args)
    if result is None:
        return None, None
    stderr = result.stderr.decode("utf-8", errors="replace")
    if result.returncode != 0:
        return None, stderr
    text = result.stdout.decode("utf-8", errors="replace")
    try:
        return json.loads(text), None
    except ValueError:
        return text, None


def detect_github(repo: Path, slug: str, branch: Optional[str]) -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "gh_available": shutil.which("gh") is not None,
        "gh_authenticated": None,
        "rulesets": None,
        "branch_protection": None,
        "labels": None,
        "actions_enabled": None,
    }
    if not info["gh_available"]:
        return info
    auth = run_command(["gh", "auth", "status"])
    if auth is None:
        return info
    info["gh_authenticated"] = auth.returncode == 0
    if not info["gh_authenticated"]:
        return info
    rulesets, _ = gh_json(["api", "repos/" + slug + "/rulesets"])
    if isinstance(rulesets, list):
        info["rulesets"] = len(rulesets)
    if branch:
        protection, error = gh_json(["api", "repos/" + slug + "/branches/" + branch + "/protection"])
        if protection is not None:
            info["branch_protection"] = True
        elif error is not None and "404" in error:
            info["branch_protection"] = False
    labels = run_command(["gh", "api", "--paginate", "repos/" + slug + "/labels", "--jq", ".[].name"])
    if labels is not None and labels.returncode == 0:
        info["labels"] = [line for line in labels.stdout.decode("utf-8", errors="replace").splitlines() if line]
    actions, _ = gh_json(["api", "repos/" + slug + "/actions/permissions"])
    if isinstance(actions, dict) and isinstance(actions.get("enabled"), bool):
        info["actions_enabled"] = actions["enabled"]
    return info


def build_report(repo: Path, use_github: bool) -> Dict[str, Any]:
    git = detect_git(repo)
    root_files = list_dir(repo)
    all_files = walk_files(repo)
    package = load_package_json(repo)
    js_deps = package_json_dependencies(package)
    pyproject_text = read_text(repo / "pyproject.toml") or ""
    py_sections = pyproject_sections(pyproject_text)
    py_deps = pyproject_dependencies(pyproject_text) | requirements_dependencies(repo)
    tracked = tracked_files(repo, git["is_repo"])
    containers = detect_containers(repo, all_files, root_files)
    report: Dict[str, Any] = {"root": repo.name, "git": git}
    if use_github and git["remote_host"] == "github" and git["remote_slug"]:
        report["github"] = detect_github(repo, git["remote_slug"], git["default_branch"])
    report.update(
        {
            "languages": detect_languages(repo, root_files, package, js_deps),
            "package_managers": detect_package_managers(root_files),
            "tooling": detect_tooling(repo, root_files, js_deps, py_deps, py_sections),
            "scripts": detect_scripts(repo, package),
            "ci": detect_ci(repo),
            "containers": containers,
            "database": detect_database(repo, all_files, root_files, js_deps, py_deps),
            "deploy": detect_deploy(repo, all_files, root_files, containers["dockerfiles"]),
            "observability": detect_observability(js_deps, py_deps),
            "agent_files": detect_agent_files(repo),
            "secrets_hygiene": detect_secrets_hygiene(repo, git["is_repo"], tracked),
            "size": detect_size(repo, tracked),
        }
    )
    return report


def parse_args(argv: Optional[List[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Report facts about a repository as JSON.")
    parser.add_argument("--repo", default=".", help="repository directory (default: current directory)")
    parser.add_argument("--github", action="store_true", help="also read GitHub settings through the gh command")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    repo = Path(args.repo).expanduser()
    try:
        repo = repo.resolve()
    except (OSError, RuntimeError):
        pass
    if not is_dir(repo):
        print(json.dumps({"error": "--repo is not a directory"}, indent=2))
        return 2
    print(json.dumps(build_report(repo, args.github), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
