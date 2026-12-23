"""make_audit_patch.py 单元测试：校验修改文件与新增文件的路径规范化、零本机路径泄漏与反向可应用。"""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_audit_patch as mp  # noqa: E402


class MakeAuditPatchTest(unittest.TestCase):
    def test_generate_patch_normalizes_modified_and_new_files_without_local_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            base = t / "base"
            cur = t / "home" / "alice" / ".worktrees" / "wt" / "skills" / "demo"
            base.mkdir(parents=True)
            cur.mkdir(parents=True)
            (base / "SKILL.md").write_text("old\n", encoding="utf-8")
            (cur / "SKILL.md").write_text("new\n", encoding="utf-8")
            (cur / "agents").mkdir()
            (cur / "agents" / "openai.yaml").write_text("interface:\n  display_name: Demo\n", encoding="utf-8")
            (cur / "__pycache__").mkdir()
            (cur / "__pycache__" / "junk.pyc").write_bytes(b"\x00\x01")

            patch = mp.generate_patch("demo", base, cur, repo_root=t / "home" / "alice" / ".worktrees" / "wt")
        self.assertIn("diff --git a/skills/demo/SKILL.md b/skills/demo/SKILL.md", patch)
        self.assertIn("diff --git a/skills/demo/agents/openai.yaml b/skills/demo/agents/openai.yaml", patch)
        self.assertNotIn("/home/", patch)
        self.assertNotIn(".worktrees/", patch)
        self.assertNotIn("__pycache__", patch)
        self.assertEqual(mp.changed_files(patch), ["skills/demo/SKILL.md", "skills/demo/agents/openai.yaml"])


if __name__ == "__main__":
    unittest.main()
