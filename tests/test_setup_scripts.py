"""Tests for skills/setup/scripts/detect_repo.py and apply_templates.py."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "plugins" / "factory" / "skills" / "setup" / "scripts"
DETECT = SCRIPTS / "detect_repo.py"
APPLY = SCRIPTS / "apply_templates.py"
REAL_TEMPLATES = REPO_ROOT / "plugins" / "factory" / "skills" / "setup" / "templates"


def run_script(script: Path, args: List[str]) -> Tuple[int, Dict[str, Any], str]:
    env = dict(os.environ)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    result = subprocess.run(
        [sys.executable, str(script)] + args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        env=env,
    )
    stdout = result.stdout.decode("utf-8")
    return result.returncode, json.loads(stdout), stdout + result.stderr.decode("utf-8")


def git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"] + list(args),
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=30,
    )


def init_repo(repo: Path) -> None:
    git(repo, "init", "-q", "-b", "main")


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def detect(repo: Path) -> Tuple[Dict[str, Any], str]:
    code, data, raw = run_script(DETECT, ["--repo", str(repo)])
    assert code == 0, raw
    return data, raw


class DetectRepoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def make_dir(self, name: str) -> Path:
        path = self.base / name
        path.mkdir()
        return path

    def test_empty_non_git_directory(self) -> None:
        repo = self.make_dir("empty-dir")
        data, raw = detect(repo)
        self.assertEqual(data["root"], "empty-dir")
        self.assertFalse(data["git"]["is_repo"])
        self.assertIsNone(data["git"]["default_branch"])
        self.assertIsNone(data["git"]["remote_slug"])
        self.assertEqual(data["languages"], [])
        self.assertEqual(data["ci"], [])
        self.assertIsNone(data["size"]["tracked_files"])
        self.assertNotIn("github", data)
        self.assertNotIn(str(self.base), raw)

    def test_git_repo_without_commits(self) -> None:
        repo = self.make_dir("fresh")
        init_repo(repo)
        data, _ = detect(repo)
        self.assertTrue(data["git"]["is_repo"])
        self.assertFalse(data["git"]["has_commits"])
        self.assertEqual(data["git"]["default_branch"], "main")
        self.assertIsNone(data["git"]["remote_host"])
        self.assertFalse(data["git"]["dirty"])
        self.assertEqual(data["size"]["tracked_files"], 0)

    def test_default_branch_is_not_the_feature_branch(self) -> None:
        repo = self.make_dir("on-a-branch")
        init_repo(repo)
        write(repo / "README.md", "hi\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "init")
        git(repo, "checkout", "-q", "-b", "factory-setup")
        data, _ = detect(repo)
        self.assertEqual(data["git"]["default_branch"], "main")

    def test_only_declared_dependencies_count(self) -> None:
        repo = self.make_dir("keywords")
        write(
            repo / "pyproject.toml",
            "[project]\nname = \"demo\"\ndescription = \"sentry for queues\"\n"
            "keywords = [\"black\", \"pytest\"]\n"
            "dependencies = [\n  \"uvicorn[standard]>=0.30\",\n  \"mypy\",\n]\n"
            "classifiers = [\"ruff\"]\n\n"
            "[dependency-groups]\ndev = [\"pyright\"]\n\n"
            "[tool.poetry.dependencies]\nflake8 = \"^7\"\n",
        )
        data, _ = detect(repo)
        self.assertEqual(data["tooling"]["test"], [])
        self.assertEqual(data["tooling"]["format"], [])
        self.assertEqual(data["tooling"]["lint"], ["flake8"])
        self.assertEqual(data["tooling"]["typecheck"], ["mypy", "pyright"])
        self.assertEqual(data["observability"]["signals"], [])

    def test_python_project(self) -> None:
        repo = self.make_dir("pyproj")
        init_repo(repo)
        write(
            repo / "pyproject.toml",
            "[project]\nname = \"pyproj\"\ndependencies = [\n  \"sqlalchemy>=2\",\n  \"sentry-sdk\",\n]\n\n"
            "[project.optional-dependencies]\ndev = [\"pytest>=8\", \"ruff\", \"mypy==1.10\"]\n\n"
            "[tool.ruff]\nline-length = 100\n\n[tool.mypy]\nstrict = true\n",
        )
        write(repo / "uv.lock", "version = 1\n")
        write(repo / "alembic.ini", "[alembic]\nscript_location = migrations\n")
        write(repo / "Dockerfile", "FROM python:3.12\n")
        write(
            repo / "docker-compose.yml",
            "services:\n  app:\n    build: .\n    depends_on:\n      - db\n  db:\n    image: postgres:16\n    environment:\n      POSTGRES_PASSWORD: x\nvolumes:\n  data: {}\n",
        )
        write(repo / ".github" / "workflows" / "ci.yml", "on: push\n")
        write(repo / ".env.example", "DATABASE_URL=postgres://localhost/db\n")
        write(repo / ".env", "SECRET=1\n")
        write(repo / "app" / "main.py", "print('hi')\nprint('bye')\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "init")
        data, _ = detect(repo)
        self.assertTrue(data["git"]["has_commits"])
        self.assertFalse(data["git"]["dirty"])
        self.assertIn({"name": "python", "evidence": "pyproject.toml"}, data["languages"])
        self.assertEqual(data["package_managers"], ["uv"])
        self.assertIn("pytest", data["tooling"]["test"])
        self.assertIn("ruff", data["tooling"]["lint"])
        self.assertIn("mypy", data["tooling"]["typecheck"])
        self.assertIn("ruff format", data["tooling"]["format"])
        self.assertEqual(data["ci"], ["ci.yml"])
        self.assertEqual(data["containers"]["dockerfiles"], ["Dockerfile"])
        self.assertEqual(data["containers"]["compose_services"], ["app", "db"])
        self.assertEqual(data["containers"]["compose_databases"], ["db"])
        self.assertIn("alembic", data["database"]["signals"])
        self.assertIn("database-url-in-env-example", data["database"]["signals"])
        self.assertIn("docker", data["deploy"]["signals"])
        self.assertIn("sentry", data["observability"]["signals"])
        self.assertTrue(data["secrets_hygiene"]["env_file_tracked"])
        self.assertFalse(data["secrets_hygiene"]["gitignore_covers_env"])
        self.assertGreaterEqual(data["size"]["tracked_files"], 9)
        self.assertEqual(data["size"]["lines_by_extension"].get(".py"), 2)

    def test_typescript_project(self) -> None:
        repo = self.make_dir("tsproj")
        package = {
            "name": "tsproj",
            "scripts": {"dev": "next dev", "test": "vitest", "lint": "eslint ."},
            "dependencies": {"@prisma/client": "^5", "posthog-js": "^1", "@sentry/nextjs": "^8"},
            "devDependencies": {"vitest": "^2", "eslint": "^9", "typescript": "^5", "prisma": "^5"},
        }
        write(repo / "package.json", json.dumps(package))
        write(repo / "pnpm-lock.yaml", "lockfileVersion: '9.0'\n")
        write(repo / "tsconfig.json", "{}\n")
        write(repo / "vercel.json", "{}\n")
        write(repo / ".gitignore", ".env\n")
        init_repo(repo)
        data, _ = detect(repo)
        names = [entry["name"] for entry in data["languages"]]
        self.assertIn("typescript", names)
        self.assertEqual(data["package_managers"], ["pnpm"])
        self.assertIn("vitest", data["tooling"]["test"])
        self.assertIn("eslint", data["tooling"]["lint"])
        self.assertIn("tsc", data["tooling"]["typecheck"])
        self.assertEqual(sorted(data["scripts"]["package_json"]), ["dev", "lint", "test"])
        self.assertIn("prisma", data["database"]["signals"])
        self.assertIn("vercel", data["deploy"]["signals"])
        self.assertIn("posthog", data["observability"]["signals"])
        self.assertIn("sentry", data["observability"]["signals"])
        self.assertTrue(data["git"]["dirty"])
        self.assertTrue(data["secrets_hygiene"]["gitignore_covers_env"])
        self.assertFalse(data["secrets_hygiene"]["env_file_tracked"])

    def check_remote(self, url: str, host: str, slug: str) -> str:
        repo = self.base / ("remote-" + str(len(list(self.base.iterdir()))))
        repo.mkdir()
        init_repo(repo)
        git(repo, "remote", "add", "origin", url)
        data, raw = detect(repo)
        self.assertEqual(data["git"]["remote_host"], host)
        self.assertEqual(data["git"]["remote_slug"], slug)
        return raw

    def test_remote_url_forms(self) -> None:
        self.check_remote("git@github.com:acme/widgets.git", "github", "acme/widgets")
        self.check_remote("https://github.com/acme/widgets", "github", "acme/widgets")
        self.check_remote("https://gitlab.com/acme/widgets.git", "gitlab", "acme/widgets")
        self.check_remote("ssh://git@bitbucket.org/acme/widgets.git", "bitbucket", "acme/widgets")
        self.check_remote("https://git.example.com/acme/widgets.git", "other", "acme/widgets")
        raw = self.check_remote("https://someuser:s3cr3tT0ken@github.com/acme/widgets.git", "github", "acme/widgets")
        self.assertNotIn("s3cr3tT0ken", raw)
        self.assertNotIn("someuser", raw)

    def test_agent_files(self) -> None:
        repo = self.make_dir("agents")
        write(repo / "AGENTS.md", "# Map\nline two\nline three\n")
        write(repo / "CLAUDE.md", "@AGENTS.md\n")
        write(repo / ".claude" / "settings.json", "{}\n")
        write(repo / ".factory" / "config.json", "{}\n")
        (repo / "docs" / "adr").mkdir(parents=True)
        data, _ = detect(repo)
        files = data["agent_files"]
        self.assertTrue(files["AGENTS.md"])
        self.assertTrue(files["CLAUDE.md"])
        self.assertTrue(files[".claude/"])
        self.assertTrue(files[".claude/settings.json"])
        self.assertTrue(files["docs/adr/"])
        self.assertTrue(files[".factory/config.json"])
        self.assertFalse(files[".mcp.json"])
        self.assertFalse(files[".cursor/"])
        self.assertFalse(files["scripts/verify"])
        self.assertEqual(files["agents_md_lines"], 3)
        self.assertEqual(files["claude_md_lines"], 1)

    def test_malformed_manifests(self) -> None:
        repo = self.make_dir("broken")
        write(repo / "package.json", "{ not json")
        write(repo / "pyproject.toml", "[[[ = = \"\n")
        write(repo / "docker-compose.yml", "services: [\n  : :\n")
        (repo / "Makefile").write_bytes(b"\xff\xfe\x00 all: x\n")
        data, _ = detect(repo)
        self.assertEqual(data["scripts"]["package_json"], [])
        self.assertIn("javascript", [entry["name"] for entry in data["languages"]])


class ApplyTemplatesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.templates = base / "templates"
        self.target = base / "target"
        self.templates.mkdir()
        self.target.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def apply(self, *extra: str) -> Tuple[int, Dict[str, Any]]:
        code, data, _ = run_script(APPLY, ["--target", str(self.target), "--templates", str(self.templates)] + list(extra))
        return code, data

    def target_files(self) -> List[str]:
        return sorted(p.relative_to(self.target).as_posix() for p in self.target.rglob("*") if p.is_file())

    def test_creates_files_dotfiles_and_executable_bit(self) -> None:
        write(self.templates / "AGENTS.md", "# __PROJECT_NAME__\n")
        write(self.templates / ".github" / "workflows" / "verify.yml", "on: push\nbranches: [__DEFAULT_BRANCH__]\n")
        write(self.templates / ".factory" / "config.json", "{}\n")
        write(self.templates / "scripts" / "verify", "#!/bin/sh\necho __PROJECT_NAME__\n")
        os.chmod(str(self.templates / "scripts" / "verify"), 0o755)
        code, data = self.apply("--var", "PROJECT_NAME=demo", "--var", "DEFAULT_BRANCH=main")
        self.assertEqual(code, 0)
        self.assertEqual(
            data["created"],
            [".factory/config.json", ".github/workflows/verify.yml", "AGENTS.md", "scripts/verify"],
        )
        self.assertEqual(data["missing_vars"], [])
        self.assertEqual((self.target / "AGENTS.md").read_text(), "# demo\n")
        self.assertIn("[main]", (self.target / ".github" / "workflows" / "verify.yml").read_text())
        verify_mode = (self.target / "scripts" / "verify").stat().st_mode
        self.assertTrue(verify_mode & stat.S_IXUSR)
        self.assertFalse((self.target / "AGENTS.md").stat().st_mode & stat.S_IXUSR)

    def test_existing_files_untouched(self) -> None:
        write(self.templates / "same.md", "hello __PROJECT_NAME__\n")
        write(self.templates / "other.md", "template text\n")
        write(self.templates / "new.md", "new\n")
        write(self.target / "same.md", "hello demo\n")
        write(self.target / "other.md", "my own text\n")
        code, data = self.apply("--var", "PROJECT_NAME=demo")
        self.assertEqual(code, 0)
        self.assertEqual(data["identical"], ["same.md"])
        self.assertEqual(data["differs"], ["other.md"])
        self.assertEqual(data["created"], ["new.md"])
        self.assertEqual((self.target / "other.md").read_text(), "my own text\n")

    def test_dry_run_writes_nothing(self) -> None:
        write(self.templates / "a.md", "__PROJECT_NAME__\n")
        write(self.templates / ".hidden" / "b.txt", "b\n")
        code, data = self.apply("--var", "PROJECT_NAME=demo", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(data["created"], [".hidden/b.txt", "a.md"])
        self.assertEqual(self.target_files(), [])
        self.assertEqual(list(self.target.iterdir()), [])

    def test_missing_variable(self) -> None:
        write(self.templates / "a.md", "__PROJECT_NAME__ __OWNER__ __OWNER__\n")
        write(self.templates / "b.md", "plain\n")
        code, data = self.apply("--var", "PROJECT_NAME=demo")
        self.assertEqual(code, 2)
        self.assertEqual(data["missing_vars"], ["OWNER"])
        self.assertEqual(data["created"], [])
        self.assertEqual(self.target_files(), [])

    def test_dunder_and_actions_expressions_untouched(self) -> None:
        content = (
            "from pkg.__main__ import run\n"
            "import __init__\n"
            "if __name__ == '__main__': run()\n"
            "ref: ${{ github.ref }}\n"
            "name: __PROJECT_NAME__-api\n"
        )
        write(self.templates / "pkg" / "__init__.py", content)
        code, data = self.apply("--var", "PROJECT_NAME=demo")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["missing_vars"], [])
        written = (self.target / "pkg" / "__init__.py").read_text()
        self.assertEqual(written, content.replace("__PROJECT_NAME__", "demo"))
        self.assertIn("${{ github.ref }}", written)
        self.assertIn("__init__", written)

    def test_placeholder_not_substituted_in_file_names(self) -> None:
        write(self.templates / "__PROJECT_NAME__.md", "x\n")
        code, data = self.apply()
        self.assertEqual(code, 0)
        self.assertEqual(data["created"], ["__PROJECT_NAME__.md"])

    def test_binary_file_copied_unchanged(self) -> None:
        payload = b"\x89PNG\r\n\x1a\n\xff\xfe__PROJECT_NAME__\x00\x01"
        (self.templates / "logo.png").write_bytes(payload)
        code, data = self.apply()
        self.assertEqual(code, 0)
        self.assertEqual(data["missing_vars"], [])
        self.assertEqual((self.target / "logo.png").read_bytes(), payload)

    def test_missing_target_rejected(self) -> None:
        code, data, _ = run_script(APPLY, ["--target", str(self.target / "nope"), "--templates", str(self.templates)])
        self.assertEqual(code, 2)
        self.assertIn("error", data)

    def test_real_templates_apply_cleanly(self) -> None:
        if not REAL_TEMPLATES.is_dir() or not any(p.is_file() for p in REAL_TEMPLATES.rglob("*")):
            self.skipTest("plugins/factory/skills/setup/templates is missing or empty")
        code, data, raw = run_script(
            APPLY,
            ["--target", str(self.target), "--var", "PROJECT_NAME=demo", "--var", "DEFAULT_BRANCH=main"],
        )
        self.assertEqual(code, 0, raw)
        self.assertEqual(data["missing_vars"], [])


if __name__ == "__main__":
    unittest.main()
