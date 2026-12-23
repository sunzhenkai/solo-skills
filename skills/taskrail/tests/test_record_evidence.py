"""record_evidence.py：确定性验证录制、脏树再编辑检测、未跟踪文件与无 worktree 新鲜度边界。"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "record_evidence.py"


class RecordEvidenceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.task_dir = self.root / "task"
        self.task_dir.mkdir()
        self.wt = self.root / "wt"
        self.wt.mkdir()
        self._git("init", "-q")
        self._git("config", "user.email", "test@example.invalid")
        self._git("config", "user.name", "Test")
        (self.wt / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
        (self.wt / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        self._git("add", "app.py", ".gitignore")
        self._git("commit", "-qm", "init")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.wt), *args], check=True, capture_output=True)

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, str(SCRIPT), *args], text=True, capture_output=True)

    def test_run_and_check_clean_and_dirty_reedit_detection(self) -> None:
        # 1) 在脏工作树下录制通过
        (self.wt / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
        rec = self.run_cli(
            "run", str(self.task_dir), "--name", "unit", "--cwd", str(self.wt),
            "--", sys.executable, "-c", "import app; assert app.VALUE == 2; print('PASS 1/1')",
        )
        self.assertEqual(rec.returncode, 0, rec.stdout + rec.stderr)
        payload = json.loads(rec.stdout)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["dirty"])
        fp1 = payload["worktree_fingerprint"]
        self.assertTrue(fp1.startswith("sha256:"))

        # 立刻校验应通过
        chk_ok = self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt))
        self.assertEqual(chk_ok.returncode, 0, chk_ok.stdout)
        self.assertEqual(json.loads(chk_ok.stdout)["freshness"], "verified")

        # 2) CR-14 核心反例：HEAD 不变、仍为 dirty=true，继续修改未提交文件 → 必须判 stale
        (self.wt / "app.py").write_text("VALUE = 3\n", encoding="utf-8")
        chk_stale = self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt))
        self.assertEqual(chk_stale.returncode, 1, chk_stale.stdout)
        stale_data = json.loads(chk_stale.stdout)
        self.assertEqual(stale_data["freshness"], "stale")
        self.assertFalse(stale_data["ok"])

        # 3) 恢复 app.py 后新增未跟踪文件 → 同样必须判 stale
        (self.wt / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
        self.assertEqual(self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt)).returncode, 0)
        (self.wt / "extra.py").write_text("X = 1\n", encoding="utf-8")
        chk_untracked = self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt))
        self.assertEqual(chk_untracked.returncode, 1)
        self.assertEqual(json.loads(chk_untracked.stdout)["freshness"], "stale")

    def test_snapshot_without_worktree_reports_unverified_unless_expected_fp_matches(self) -> None:
        rec = self.run_cli(
            "run", str(self.task_dir), "--name", "smoke", "--cwd", str(self.wt),
            "--", sys.executable, "-c", "print('ok')",
        )
        self.assertEqual(rec.returncode, 0, rec.stdout)
        fp = json.loads(rec.stdout)["worktree_fingerprint"]

        # 无 --worktree 且无 --expected-fingerprint 时绝不降级为完整通过
        no_wt = self.run_cli("check", str(self.task_dir))
        self.assertEqual(no_wt.returncode, 1, no_wt.stdout)
        data = json.loads(no_wt.stdout)
        self.assertTrue(data["checks_passed"])
        self.assertEqual(data["freshness"], "unverified")
        self.assertFalse(data["ok"])

        # 外部模式携带可比对指纹 → 验证通过 / 失配失败
        match = self.run_cli("check", str(self.task_dir), "--expected-fingerprint", fp)
        self.assertEqual(match.returncode, 0, match.stdout)
        self.assertEqual(json.loads(match.stdout)["freshness"], "verified")
        mismatch = self.run_cli("check", str(self.task_dir), "--expected-fingerprint", "sha256:0000000000000000")
        self.assertEqual(mismatch.returncode, 1)
        self.assertEqual(json.loads(mismatch.stdout)["freshness"], "stale")

    def test_failed_command_tampered_log_and_unrelated_json(self) -> None:
        # 不相关的 evidence JSON（如 ui report）不被误扫
        (self.task_dir / "evidence").mkdir()
        (self.task_dir / "evidence" / "other.json").write_text('{"unrelated": true}\n', encoding="utf-8")
        fail = self.run_cli(
            "run", str(self.task_dir), "--name", "red", "--cwd", str(self.wt),
            "--", sys.executable, "-c", "import sys; print('boom'); sys.exit(2)",
        )
        self.assertEqual(fail.returncode, 2)
        chk_fail = self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt), "--name", "red")
        self.assertEqual(chk_fail.returncode, 1)
        self.assertFalse(json.loads(chk_fail.stdout)["checks_passed"])

        # 成功日志被篡改后必须拦截
        ok = self.run_cli(
            "run", str(self.task_dir), "--name", "green", "--cwd", str(self.wt),
            "--", sys.executable, "-c", "print('pass')",
        )
        self.assertEqual(ok.returncode, 0)
        (self.task_dir / "evidence" / "green.log").write_text("forged\n", encoding="utf-8")
        chk_tamper = self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt), "--name", "green")
        self.assertEqual(chk_tamper.returncode, 1)
        self.assertIn("output_sha256 mismatch", chk_tamper.stdout)

    def test_rejects_path_traversal_in_name(self) -> None:
        bad = self.run_cli(
            "run", str(self.task_dir), "--name", "../escape", "--cwd", str(self.wt),
            "--", sys.executable, "-c", "print('x')",
        )
        self.assertEqual(bad.returncode, 2)

    def test_mutated_during_run_blocks_run_and_check(self) -> None:
        rec = self.run_cli(
            "run", str(self.task_dir), "--name", "mutator", "--cwd", str(self.wt),
            "--", sys.executable, "-c", "open('app.py', 'a').write('VALUE = 9\\n')",
        )
        self.assertEqual(rec.returncode, 1, rec.stdout + rec.stderr)
        payload = json.loads(rec.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["mutated_during_run"])
        chk = self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt), "--name", "mutator")
        self.assertEqual(chk.returncode, 1, chk.stdout)
        chk_data = json.loads(chk.stdout)
        self.assertFalse(chk_data["ok"])
        self.assertFalse(chk_data["checks_passed"])
        self.assertIn("mutated_during_run", chk.stdout)

    def test_non_utf8_untracked_filename_does_not_crash(self) -> None:
        import os

        try:
            bad_path = self.wt / os.fsdecode(b"bad\xff.txt")
            bad_path.write_bytes(b"payload")
        except OSError:
            self.skipTest("filesystem rejects non-UTF-8 filenames")
        rec = self.run_cli(
            "run", str(self.task_dir), "--name", "nonutf8", "--cwd", str(self.wt),
            "--", sys.executable, "-c", "print('ok')",
        )
        self.assertEqual(rec.returncode, 0, rec.stdout + rec.stderr)
        chk = self.run_cli("check", str(self.task_dir), "--worktree", str(self.wt), "--name", "nonutf8")
        self.assertEqual(chk.returncode, 0, chk.stdout)
        self.assertEqual(json.loads(chk.stdout)["freshness"], "verified")


if __name__ == "__main__":
    unittest.main()
