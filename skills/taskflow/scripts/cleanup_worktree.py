#!/usr/bin/env python3
"""Safely remove task worktree(s), prune source repo registrations, and clean empty shells.

Usage: cleanup_worktree.py <workspace> <task-id|parent/subtasks/child|parent/integration> [repo-id] [--delete-branch [--merged-into <ref>]] [--json]
Only Python's standard library and the git CLI are required.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from prepare_worktree import (
    SAFE_ID,
    WorktreeError,
    atomic_json,
    canonical,
    git_out,
    load_registry,
    parse_task_ref,
    registry_path,
    run_git,
    validate_id,
    workspace_lock,
)


def resolve_source_repo(entry: dict | None, target: Path) -> Path | None:
    if entry and entry.get("source_repo"):
        candidate = Path(entry["source_repo"])
        if candidate.is_dir():
            return canonical(candidate)
    if target.is_dir():
        proc = run_git(target, "rev-parse", "--git-common-dir", check=False)
        if proc.returncode == 0 and proc.stdout.strip():
            raw = proc.stdout.strip()
            common = canonical((target / raw) if not os.path.isabs(raw) else Path(raw))
            return common.parent if common.name == ".git" else common
    return None


def is_git_worktree_root(path: Path) -> bool:
    if not path.is_dir():
        return False
    proc = run_git(path, "rev-parse", "--show-toplevel", check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        return False
    return canonical(Path(proc.stdout.strip())) == canonical(path)


def is_branch_merged_into(source_repo: Path, branch: str, ref: str) -> bool:
    ref_ok = run_git(source_repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False)
    if ref_ok.returncode != 0:
        return False
    ancestor_ok = run_git(
        source_repo,
        "merge-base",
        "--is-ancestor",
        f"refs/heads/{branch}",
        ref,
        check=False,
    )
    return ancestor_ok.returncode == 0


def cleanup(
    workspace: Path,
    task_id: str,
    repo_id: str | None = None,
    delete_branch: bool = False,
    merged_into: str | None = None,
) -> dict:
    if merged_into and not delete_branch:
        raise WorktreeError("--merged-into requires --delete-branch", 2)
    worktree_key, task_path = parse_task_ref(task_id)
    if repo_id is not None:
        validate_id(repo_id, "repo-id")
    workspace = canonical(workspace)
    task_dir = workspace / "worktrees" / worktree_key
    reg_path = registry_path(workspace, worktree_key)

    with workspace_lock(workspace):
        if not task_dir.exists():
            return {
                "ok": True,
                "action": "already-clean",
                "task_id": worktree_key,
                "cleaned": [],
                "parent_removed": False,
                "remaining": [],
            }
        if not task_dir.is_dir():
            raise WorktreeError(f"worktree task path is not a directory: {task_dir}", 4)

        has_registry = reg_path.is_file()
        registry = load_registry(reg_path, worktree_key) if has_registry else {"version": 1, "task_id": worktree_key, "repos": {}}
        repos_map: dict[str, dict] = registry.setdefault("repos", {})

        if repo_id is not None:
            targets = [repo_id]
        else:
            discovered = set(repos_map.keys())
            for child in sorted(task_dir.iterdir()):
                if child.name == "registry.json":
                    continue
                if child.is_dir() and SAFE_ID.fullmatch(child.name) and is_git_worktree_root(child):
                    discovered.add(child.name)
            targets = sorted(discovered)

        cleaned: list[dict] = []
        branch_errors: list[dict] = []

        for rid in targets:
            target = task_dir / rid
            entry = repos_map.get(rid)
            source_repo = resolve_source_repo(entry, target)
            branch = entry.get("branch") if entry else None

            worktree_removed = False
            if target.exists():
                if not is_git_worktree_root(target):
                    raise WorktreeError(f"target is not a git worktree root; preserved: {target}", 4)
                if git_out(target, "status", "--porcelain"):
                    raise WorktreeError(f"worktree has uncommitted changes; preserve and inspect it first: {target}", 3)
                if not branch:
                    branch = run_git(target, "branch", "--show-current", check=False).stdout.strip() or None
                if source_repo is None:
                    raise WorktreeError(f"cannot resolve source repository for worktree: {target}", 4)
                run_git(source_repo, "worktree", "remove", str(target))
                worktree_removed = True

            pruned = False
            if source_repo is not None and source_repo.is_dir():
                pruned = run_git(source_repo, "worktree", "prune", check=False).returncode == 0

            branch_deleted = False
            deleted_via_ref: str | None = None
            if delete_branch and branch and source_repo is not None and source_repo.is_dir():
                exists = run_git(source_repo, "show-ref", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0
                if exists:
                    proc = run_git(source_repo, "branch", "-d", branch, check=False)
                    if proc.returncode == 0:
                        branch_deleted = True
                    elif merged_into and is_branch_merged_into(source_repo, branch, merged_into):
                        force_proc = run_git(source_repo, "branch", "-D", branch, check=False)
                        if force_proc.returncode == 0:
                            branch_deleted = True
                            deleted_via_ref = merged_into
                        else:
                            branch_errors.append({
                                "repo_id": rid,
                                "branch": branch,
                                "error": force_proc.stderr.strip() or force_proc.stdout.strip() or f"failed to delete merged branch {branch}",
                            })
                    else:
                        err = proc.stderr.strip() or proc.stdout.strip() or f"branch {branch} is not fully merged"
                        if merged_into:
                            err = f"{err} (and not an ancestor of {merged_into})"
                        branch_errors.append({
                            "repo_id": rid,
                            "branch": branch,
                            "error": err,
                        })

            if rid in repos_map:
                del repos_map[rid]

            item: dict = {
                "repo_id": rid,
                "source_repo": str(source_repo) if source_repo else None,
                "worktree": str(target),
                "worktree_removed": worktree_removed,
                "pruned": pruned,
                "branch": branch,
                "branch_deleted": branch_deleted,
            }
            if deleted_via_ref:
                item["merged_into"] = deleted_via_ref
            cleaned.append(item)

        registry_removed = False
        if has_registry:
            if repos_map:
                registry["updated"] = datetime.now(timezone.utc).isoformat()
                atomic_json(reg_path, registry)
            else:
                reg_path.unlink(missing_ok=True)
                registry_removed = True

        remaining = sorted(child.name for child in task_dir.iterdir())
        parent_removed = False
        if not remaining:
            task_dir.rmdir()
            parent_removed = True

        result: dict = {
            "ok": not branch_errors,
            "action": "cleaned" if (cleaned or registry_removed or parent_removed) else "noop",
            "task_id": worktree_key,
            "cleaned": cleaned,
            "registry_removed": registry_removed,
            "parent_removed": parent_removed,
            "remaining": remaining,
        }
        if task_path != worktree_key:
            result["task_path"] = task_path
        if branch_errors:
            result["error"] = "one or more branches could not be safely deleted with git branch -d"
            result["branch_errors"] = branch_errors
            raise WorktreeError(result["error"], 6, extra=result)
        return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace")
    parser.add_argument("task_id")
    parser.add_argument("repo_id", nargs="?")
    parser.add_argument("--delete-branch", action="store_true")
    parser.add_argument("--merged-into", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.merged_into and not args.delete_branch:
        parser.error("--merged-into requires --delete-branch")
    try:
        result = cleanup(
            Path(args.workspace),
            args.task_id,
            args.repo_id,
            delete_branch=args.delete_branch,
            merged_into=args.merged_into,
        )
    except (WorktreeError, json.JSONDecodeError, OSError) as exc:
        if isinstance(exc, WorktreeError) and exc.extra and "ok" in exc.extra:
            result = exc.extra
        else:
            result = {"ok": False, "error": str(exc)}
            if isinstance(exc, WorktreeError) and exc.extra:
                result.update(exc.extra)
        code = exc.code if isinstance(exc, WorktreeError) else 1
    else:
        code = 0
    if args.json or not result["ok"]:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['action']}: {result['task_id']} (parent_removed={result['parent_removed']})")
    return code


if __name__ == "__main__":
    sys.exit(main())
