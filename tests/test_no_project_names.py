import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_no_project_names as chk  # noqa: E402


class NoProjectNamesTest(unittest.TestCase):
    def test_skills_tree_has_no_project_names(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "check_no_project_names.py")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_word_boundary_and_allow_marker(self) -> None:
        pattern = chk.build_pattern(["demo-app", "zork"])
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a.md").write_text(
                "virtual-demo/app ok\nzorkish dezork ok\nsee apps/demo-app here\n"
                "Zork repo\nzork mention project-name-allow\nsk_zork_123\n",
                encoding="utf-8",
            )
            patch_dir = base / "patches" / "20260101-000000-clean"
            patch_dir.mkdir(parents=True)
            (patch_dir / "change.patch").write_text("-sk_zork_123\n+sk_demo_123\n", encoding="utf-8")
            (patch_dir / "proposal.md").write_text("clean proposal\n", encoding="utf-8")
            hits = chk.scan([base], pattern, set())
        self.assertEqual(len(hits), 3, hits)
        self.assertTrue(any(":3:" in h for h in hits))
        self.assertTrue(any(":4:" in h for h in hits))
        self.assertTrue(any(":6:" in h for h in hits))

    def test_patch_header_blocks_local_paths_without_flagging_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            bad = base / "audit" / "demo" / "patches" / "20261223-120000-leak"
            bad.mkdir(parents=True)
            (bad / "change.patch").write_text(
                "diff --git a/home/alice/repo/.worktrees/x/skills/demo/a.md b/skills/demo/a.md\n"
                "--- /dev/null\n"
                "+++ b/skills/demo/a.md\n"
                "+example /tmp/demo-file.log in body is allowed\n",
                encoding="utf-8",
            )
            good = base / "audit" / "demo" / "patches" / "20261223-120000-clean"
            good.mkdir(parents=True)
            (good / "change.patch").write_text(
                "diff --git a/skills/demo/a.md b/skills/demo/a.md\n"
                "--- a/skills/demo/a.md\n"
                "+++ b/skills/demo/a.md\n"
                "+example /home/placeholder or /tmp/demo in body\n",
                encoding="utf-8",
            )
            hits = chk.scan_patch_headers([base])
        self.assertEqual(len(hits), 1, hits)
        self.assertIn("20261223-120000-leak/change.patch:1:", hits[0])


if __name__ == "__main__":
    unittest.main()
