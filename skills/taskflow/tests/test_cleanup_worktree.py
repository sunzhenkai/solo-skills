from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PREPARE = Path(__file__).resolve().parents[1] / "scripts" / "prepare_worktree.py"
CLEANUP = Path(__file__).resolve().parents[1] / "scripts" / "cleanup_worktree.py"


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=True)
    if proc.returncode:
        raise AssertionError(proc.stderr)
    return proc.stdout.strip()


class CleanupWorktreeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "workspace"
        self.source = self.root / "source"
        self.source.mkdir()
        git(self.source, "init", "-b", "main")
        git(self.source, "config", "user.email", "tests@example.invalid")
        git(self.source, "config", "user.name", "Tests")
        (self.source / "README.md").write_text("base\n", encoding="utf-8")
        git(self.source, "add", "README.md")
        git(self.source, "commit", "-m", "base")
        self.workspace.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def make_second_repo(self) -> Path:
        second = self.root / "second"
        second.mkdir()
        git(second, "init", "-b", "main")
        git(second, "config", "user.email", "tests@example.invalid")
        git(second, "config", "user.name", "Tests")
        (second / "app.txt").write_text("second base\n", encoding="utf-8")
        git(second, "add", "app.txt")
        git(second, "commit", "-m", "base")
        return second

    def run_prepare(self, task: str = "demo-task", repo: str = "app", source: Path | None = None) -> dict:
        proc = subprocess.run(
            [sys.executable, str(PREPARE), str(self.workspace), task, repo, str(source or self.source), "--json"],
            text=True, capture_output=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def run_cleanup(
        self,
        task: str = "demo-task",
        repo: str | None = None,
        delete_branch: bool = False,
        merged_into: str | None = None,
    ) -> subprocess.CompletedProcess:
        cmd = [sys.executable, str(CLEANUP), str(self.workspace), task]
        if repo is not None:
            cmd.append(repo)
        if delete_branch:
            cmd.append("--delete-branch")
        if merged_into is not None:
            cmd.extend(["--merged-into", merged_into])
        cmd.append("--json")
        return subprocess.run(cmd, text=True, capture_output=True)

    def test_cleanup_removes_worktree_registry_and_parent_dir(self) -> None:
        self.run_prepare()
        res = self.run_cleanup()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["registry_removed"])
        self.assertTrue(payload["parent_removed"])
        self.assertFalse((self.workspace / "worktrees" / "demo-task").exists())
        self.assertEqual(len(git(self.source, "worktree", "list", "--porcelain").splitlines()), 3)

        again = self.run_cleanup()
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertEqual(json.loads(again.stdout)["action"], "already-clean")

    def test_multi_repo_cleanup_keeps_parent_until_last_repo_removed(self) -> None:
        second = self.make_second_repo()
        self.run_prepare(repo="backend", source=self.source)
        self.run_prepare(repo="frontend", source=second)

        first = self.run_cleanup(repo="backend")
        self.assertEqual(first.returncode, 0, first.stdout)
        p1 = json.loads(first.stdout)
        self.assertFalse(p1["registry_removed"])
        self.assertFalse(p1["parent_removed"])
        self.assertTrue((self.workspace / "worktrees" / "demo-task" / "frontend").is_dir())
        reg = json.loads((self.workspace / "worktrees" / "demo-task" / "registry.json").read_text(encoding="utf-8"))
        self.assertEqual(list(reg["repos"].keys()), ["frontend"])

        last = self.run_cleanup(repo="frontend")
        self.assertEqual(last.returncode, 0, last.stdout)
        p2 = json.loads(last.stdout)
        self.assertTrue(p2["registry_removed"])
        self.assertTrue(p2["parent_removed"])
        self.assertFalse((self.workspace / "worktrees" / "demo-task").exists())

    def test_dirty_worktree_is_preserved_and_rejected(self) -> None:
        created = self.run_prepare()
        wt = Path(created["worktree"])
        (wt / "README.md").write_text("dirty\n", encoding="utf-8")

        res = self.run_cleanup()
        self.assertEqual(res.returncode, 3, res.stdout)
        self.assertTrue(wt.is_dir())
        self.assertEqual((wt / "README.md").read_text(encoding="utf-8"), "dirty\n")
        self.assertTrue((self.workspace / "worktrees" / "demo-task" / "registry.json").is_file())

    def test_delete_branch_safely_deletes_merged_and_preserves_unmerged(self) -> None:
        created = self.run_prepare(task="merged-task")
        wt = Path(created["worktree"])
        (wt / "feature.txt").write_text("ok\n", encoding="utf-8")
        git(wt, "add", "feature.txt")
        git(wt, "commit", "-m", "feat")
        git(self.source, "merge", "--no-ff", "task/merged-task")

        res = self.run_cleanup(task="merged-task", delete_branch=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["cleaned"][0]["branch_deleted"])
        self.assertFalse((self.workspace / "worktrees" / "merged-task").exists())
        branches = git(self.source, "branch", "--list", "task/merged-task")
        self.assertEqual(branches, "")

        unmerged = self.run_prepare(task="unmerged-task")
        wt2 = Path(unmerged["worktree"])
        (wt2 / "wip.txt").write_text("wip\n", encoding="utf-8")
        git(wt2, "add", "wip.txt")
        git(wt2, "commit", "-m", "wip")

        res2 = self.run_cleanup(task="unmerged-task", delete_branch=True)
        self.assertEqual(res2.returncode, 6, res2.stdout + res2.stderr)
        payload2 = json.loads(res2.stdout)
        self.assertFalse(payload2["ok"])
        self.assertTrue(payload2["parent_removed"])
        self.assertIn("task/unmerged-task", git(self.source, "branch", "--list", "task/unmerged-task"))

    def test_delete_branch_with_merged_into_deletes_remote_merged_and_preserves_unmerged(self) -> None:
        remote = self.root / "remote.git"
        git(self.root, "init", "--bare", str(remote))
        git(self.source, "remote", "add", "origin", str(remote))
        git(self.source, "push", "-u", "origin", "main")

        no_ref_task = self.run_prepare(task="remote-merged-no-ref")
        wt_no_ref = Path(no_ref_task["worktree"])
        (wt_no_ref / "first.txt").write_text("first\n", encoding="utf-8")
        git(wt_no_ref, "add", "first.txt")
        git(wt_no_ref, "commit", "-m", "feat 1")

        created = self.run_prepare(task="remote-merged")
        wt = Path(created["worktree"])
        (wt / "feature.txt").write_text("ok\n", encoding="utf-8")
        git(wt, "add", "feature.txt")
        git(wt, "commit", "-m", "feat 2")

        (self.source / "README.md").write_text("dirty local main\n", encoding="utf-8")

        integrate_wt = self.root / "temp-merge"
        git(self.source, "worktree", "add", "--detach", str(integrate_wt), "origin/main")
        git(integrate_wt, "merge", "--no-ff", "task/remote-merged-no-ref", "-m", "merge first")
        git(integrate_wt, "merge", "--no-ff", "task/remote-merged", "-m", "merge second")
        git(integrate_wt, "push", "origin", "HEAD:refs/heads/main")
        git(self.source, "worktree", "remove", str(integrate_wt))
        git(self.source, "fetch", "origin", "main")

        requires_delete_flag = self.run_cleanup(task="remote-merged", merged_into="origin/main")
        self.assertEqual(requires_delete_flag.returncode, 2)

        fail_without_ref = self.run_cleanup(task="remote-merged-no-ref", delete_branch=True)
        self.assertEqual(fail_without_ref.returncode, 6, fail_without_ref.stdout + fail_without_ref.stderr)
        self.assertIn("task/remote-merged-no-ref", git(self.source, "branch", "--list", "task/remote-merged-no-ref"))

        res = self.run_cleanup(task="remote-merged", delete_branch=True, merged_into="origin/main")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["cleaned"][0]["branch_deleted"])
        self.assertEqual(payload["cleaned"][0]["merged_into"], "origin/main")
        self.assertEqual(git(self.source, "branch", "--list", "task/remote-merged"), "")
        self.assertEqual((self.source / "README.md").read_text(encoding="utf-8"), "dirty local main\n")

        unmerged = self.run_prepare(task="still-unmerged")
        wt2 = Path(unmerged["worktree"])
        (wt2 / "wip.txt").write_text("wip\n", encoding="utf-8")
        git(wt2, "add", "wip.txt")
        git(wt2, "commit", "-m", "wip")

        res2 = self.run_cleanup(task="still-unmerged", delete_branch=True, merged_into="origin/main")
        self.assertEqual(res2.returncode, 6, res2.stdout + res2.stderr)
        self.assertIn("task/still-unmerged", git(self.source, "branch", "--list", "task/still-unmerged"))

    def test_manual_worktree_without_registry_is_cleaned_completely(self) -> None:
        task_dir = self.workspace / "worktrees" / "manual-task"
        wt = task_dir / "app"
        task_dir.mkdir(parents=True)
        git(self.source, "worktree", "add", str(wt), "-b", "task/manual-task", "HEAD")

        res = self.run_cleanup(task="manual-task", delete_branch=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["parent_removed"])
        self.assertFalse(task_dir.exists())

    def test_prunes_stale_registration_and_cleans_orphan_registry_after_rm(self) -> None:
        created = self.run_prepare(task="orphan-task")
        shutil.rmtree(created["worktree"])
        self.assertIn("prunable", git(self.source, "worktree", "list", "--porcelain"))

        res = self.run_cleanup(task="orphan-task")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["cleaned"][0]["pruned"])
        self.assertTrue(payload["registry_removed"])
        self.assertTrue(payload["parent_removed"])
        self.assertNotIn("prunable", git(self.source, "worktree", "list", "--porcelain"))
        self.assertFalse((self.workspace / "worktrees" / "orphan-task").exists())

    def test_unknown_file_in_task_dir_preserves_parent_dir(self) -> None:
        self.run_prepare(task="extra-file-task")
        note = self.workspace / "worktrees" / "extra-file-task" / "KEEP.txt"
        note.write_text("keep\n", encoding="utf-8")

        res = self.run_cleanup(task="extra-file-task")
        self.assertEqual(res.returncode, 0, res.stdout)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["registry_removed"])
        self.assertFalse(payload["parent_removed"])
        self.assertEqual(payload["remaining"], ["KEEP.txt"])
        self.assertTrue(note.is_file())


if __name__ == "__main__":
    unittest.main()
