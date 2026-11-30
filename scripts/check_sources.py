#!/usr/bin/env python3
"""Single-clone provenance and common-OCR checks (Python standard library only, no venv needed).

usage: python3 scripts/check_sources.py [--models-only]

1. apps/SOURCES.json: for each app, the squash/import commits exist, the squash commit records the source SHA, and the
   imported tree plus the recorded excluded entries (rights-unconfirmed files: mode, blob id, path) rebuilds exactly the
   source tree id (= `git rev-parse <source_sha>^{tree}` upstream) — offline, without the excluded files themselves.
   None of the excluded blobs (apps and legacy) is present in the current tree.
2. Between the import commit and the recorded integration edit commit (post_import_changes.commit), files under
   apps/<name> changed only where SOURCES.json lists them, and every changed Python file is AST-identical after removing
   docstrings (comment/doc edits only) except the listed test adaptations (test files only, each with its reason).
   Later edits are normal development and only counted.
3. Common OCR: apps/savings-officer and apps/youth are COMMON_OCR_IDENTICAL and each matches its own manifest.
4. Model pins: each app's fetch_own_models.ASSETS, each manifest's models and SOURCES.json models are the same SHA-256.
5. No official script or living doc needs a sibling clone (../26-2-*).
6. Safety scan: each app's tracked files pass the apps' own .github/ci/security.py (credential signatures, sensitive file
   classes, npm sources, workflow capabilities); root workflows pin actions by SHA and use no secrets/write permissions;
   no tracked .env/.db/symlink anywhere (legacy included).
Exit 0 only if everything holds. Prints one line per check.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "apps" / "SOURCES.json").read_text(encoding="utf-8"))
failures: list[str] = []


def git(*args: str) -> str:
    # core.quotepath=false: 한글 경로를 \NNN 이스케이프 없이 그대로 받는다(기본 설정의 git은 따옴표·8진수로 바꿔 목록과 어긋난다).
    return subprocess.run(["git", "-c", "core.quotepath=false", "-C", str(ROOT), *args], check=True, capture_output=True,
                          text=True).stdout.strip()


def check(ok: bool, label: str) -> None:
    print(("OK   " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


def pins(app: Path) -> dict[str, str]:
    source = (app / "engine_v2/tools/fetch_own_models.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ASSETS" for t in node.targets):
            # {name: (url, sha256)} — the URL may be built from a constant; only the literal hash is read.
            out = {}
            for key, value in zip(node.value.keys, node.value.values):
                sha = value.elts[-1] if isinstance(value, ast.Tuple) else None
                out[ast.literal_eval(key)] = sha.value if isinstance(sha, ast.Constant) else None
            return out
    raise SystemExit(f"ASSETS not found in {app}")


def models_check() -> None:
    expected = SOURCES["models"]
    for name in ("savings-officer", "youth"):
        app = ROOT / "apps" / name
        manifest = json.loads((app / "engine_v2/common_ocr_manifest.json").read_text(encoding="utf-8"))["models"]
        check(pins(app) == expected, f"{name}: fetch_own_models.ASSETS == SOURCES.json models")
        check(manifest == expected, f"{name}: common_ocr_manifest models == SOURCES.json models")


def strip_docstrings(tree: ast.AST) -> str:
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
                    and isinstance(first.value.value, str):
                node.body = node.body[1:] or [ast.Pass()]
    return ast.dump(tree)


def rebuilt_source_tree(imported_tree: str, excluded: list[dict]) -> str:
    """Imported tree + the recorded excluded entries (mode, blob id, path) → tree id, without needing the excluded blobs."""
    import os
    import tempfile
    index = tempfile.mktemp(prefix="onit-index-")
    env = {**os.environ, "GIT_INDEX_FILE": index}
    run = lambda *args, **kw: subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True,
                                             env=env, **kw).stdout.strip()
    try:
        run("read-tree", imported_tree)
        if excluded:
            run("update-index", "--add", "--info-only", "--index-info",
                input="".join(f"{e['mode']} {e['blob']}\t{e['path']}\n" for e in excluded))
        return run("write-tree", "--missing-ok")
    finally:
        if os.path.exists(index):
            os.unlink(index)


def provenance_check() -> None:
    excluded_blobs: set[str] = set()
    for name, info in SOURCES["apps"].items():
        prefix = f"apps/{name}"
        commit, squash = info["import_commit"], info["squash_commit"]
        try:
            message = git("log", "-1", "--format=%B", squash)
            imported = git("rev-parse", f"{commit}:{prefix}")
        except subprocess.CalledProcessError:
            check(False, f"{name}: import commits {commit[:12]}/{squash[:12]} present")
            continue
        check(f"git-subtree-split: {info['source_sha']}" in message and f"git-subtree-dir: {prefix}" in message,
              f"{name}: squash commit records source {info['source_sha'][:12]}")
        check(git("rev-parse", f"{squash}^{{tree}}") == info["imported_tree"] == imported,
              f"{name}: imported tree recorded ({info['imported_tree'][:12]})")
        excluded = info.get("excluded", [])
        excluded_blobs |= {e["blob"] for e in excluded}
        check(rebuilt_source_tree(imported, excluded) == info["source_tree"],
              f"{name}: imported tree + {len(excluded)} excluded entries == source tree {info['source_tree'][:12]} (offline proof)")
        post = info.get("post_import_changes", {})
        end = post.get("commit") or commit
        try:
            git("merge-base", "--is-ancestor", end, "HEAD")
        except subprocess.CalledProcessError:
            check(False, f"{name}: post-import commit {end[:12]} is in this history")
            continue
        changed = [line for line in git("diff", "--name-only", commit, end, "--", prefix).splitlines() if line]
        allowed = set(post.get("files", []))
        unexpected = [path for path in changed if path not in allowed]
        check(not unexpected, f"{name}: integration-time edits ({len(changed)} files) are exactly the listed path/doc edits"
              " and synthetic stand-ins" + (f" (unlisted: {unexpected[:5]})" if unexpected else ""))
        adapted = post.get("test_adaptations", {})
        for path in changed:
            if not path.endswith(".py"):
                continue
            if path in adapted:
                check("/tests/" in path, f"{path}: recorded test adaptation — {adapted[path]}")
                continue
            before, after = git("show", f"{commit}:{path}"), git("show", f"{end}:{path}")
            check(strip_docstrings(ast.parse(before)) == strip_docstrings(ast.parse(after)),
                  f"{path}: AST identical to the imported source (comments/docstrings only)")
        later = [line for line in git("diff", "--name-only", end, "HEAD", "--", prefix).splitlines() if line]
        print(f"INFO {name}: {len(later)} files changed after integration (normal development, not part of provenance)")
    excluded_blobs |= {e["blob"] for e in SOURCES.get("legacy_excluded", [])}
    present = {line.split()[2] for line in git("ls-tree", "-r", "HEAD").splitlines() if line}
    leaked = excluded_blobs & present
    check(not leaked, f"none of the {len(excluded_blobs)} excluded rights-unconfirmed blobs is in the current tree"
          + (f" (found {len(leaked)})" if leaked else ""))


def parity_check() -> None:
    officer, youth = ROOT / "apps/savings-officer", ROOT / "apps/youth"
    import os
    tool = [sys.executable, "-s", "-m", "engine_v2.tools.common_ocr_parity"]  # stdlib only; run from the app folder
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    for app in (officer, youth):
        result = subprocess.run([*tool, "--check"], cwd=app, capture_output=True, text=True, env={**env, "PYTHONPATH": str(app)})
        check(result.returncode == 0, f"{app.name}: {(result.stdout.strip() or result.stderr.strip())[-300:]}")
    result = subprocess.run([*tool, "--compare", str(youth)], cwd=officer, capture_output=True, text=True,
                            env={**env, "PYTHONPATH": str(officer)})
    check(result.returncode == 0 and "COMMON_OCR_IDENTICAL" in result.stdout,
          f"savings-officer vs youth: {result.stdout.strip() or result.stderr.strip()}")
    sha = __import__("hashlib").sha256((officer / "engine_v2/common_ocr_manifest.json").read_bytes()).hexdigest()
    check(sha == SOURCES["common_ocr_manifest_sha256"], f"common OCR manifest sha256 == SOURCES.json ({sha[:12]})")


def sibling_check() -> None:
    pattern = re.compile(r"\.\./26-2-(savings-officer|savings-applicant|youth|capstone)\b")
    living = [*ROOT.glob("scripts/*"), ROOT / "README.md", *ROOT.glob("handoff/*.md"), *ROOT.glob("handoff/verification/*"),
              *ROOT.glob(".github/workflows/*"), *ROOT.glob("apps/*/README.md"), *ROOT.glob("apps/*/docs/*.md")]
    hits = [str(path.relative_to(ROOT)) for path in living if path.is_file() and pattern.search(path.read_text(errors="ignore"))]
    check(not hits, "official scripts/docs need no sibling clone (../26-2-*)" + (f" — {hits}" if hits else ""))


def security_check() -> None:
    scanner = ROOT / "apps/savings-officer/.github/ci/security.py"
    for name in SOURCES["apps"]:
        result = subprocess.run([sys.executable, str(scanner), str(ROOT / "apps" / name)], capture_output=True, text=True)
        check(result.returncode == 0, f"{name}: security.py {result.stdout.strip()[:160]}")
    tracked = [line for line in git("ls-files").splitlines() if line]
    bad = [p for p in tracked if (ROOT / p).is_symlink() or Path(p).name == ".env"
           or p.endswith((".db", ".sqlite", ".sqlite3", ".pem", ".key"))]
    check(not bad, "no tracked symlink/.env/database/key file in the whole repository" + (f" — {bad[:5]}" if bad else ""))
    for path in ROOT.glob(".github/workflows/*.y*ml"):
        text = path.read_text(encoding="utf-8")
        actions = re.findall(r"uses:\s*([^\s#]+)", text)
        safe = ("pull_request_target" not in text and "secrets." not in text and not re.search(r"permissions:.*write", text)
                and all(re.fullmatch(r"actions/[A-Za-z0-9_-]+@[a-f0-9]{40}", a) for a in actions))
        check(safe, f"{path.relative_to(ROOT)}: SHA-pinned actions, no secrets, read-only permissions")


if __name__ == "__main__":
    models_check()
    if "--models-only" not in sys.argv:
        provenance_check()
        parity_check()
        sibling_check()
        security_check()
    ok_label, bad_label = ("MODEL_PINS_OK", "MODEL_PINS_FAILED") if "--models-only" in sys.argv else ("SOURCES_OK", "SOURCES_FAILED")
    print(ok_label if not failures else f"{bad_label} ({len(failures)})")
    raise SystemExit(1 if failures else 0)
