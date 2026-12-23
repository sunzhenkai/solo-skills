from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_installed_links.py"


class CheckInstalledLinksTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write("alpha/SKILL.md", "[b](../beta/references/x.md#h) [web](https://example.com) `[code](nope.md)`\n```\n[f](nope.md)\n```\n")
        self.write("beta/SKILL.md", "[x](references/x.md)\n")
        self.write("beta/references/x.md", "[up](../SKILL.md)\n")

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_check(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False)

    def test_reachable_links_pass(self) -> None:
        proc = self.run_check(str(self.root))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_missing_cross_skill_target_fails_with_location(self) -> None:
        (self.root / "beta/references/x.md").unlink()
        proc = self.run_check(str(self.root))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("alpha/SKILL.md:1  ../beta/references/x.md", proc.stdout)

    def test_symlinked_skill_resolves_siblings_in_install_dir(self) -> None:
        install = self.root / "install"
        install.mkdir()
        (install / "alpha").symlink_to(self.root / "alpha")
        proc = self.run_check(str(install))
        self.assertEqual(proc.returncode, 1, "beta 未安装，软链的 alpha 应报断链")

    def test_unknown_skill_or_empty_dir_is_usage_error(self) -> None:
        self.assertEqual(self.run_check(str(self.root), "--skill", "gamma").returncode, 2)
        self.assertEqual(self.run_check(str(self.root / "none")).returncode, 2)

    def test_source_tree_is_clean(self) -> None:
        proc = self.run_check(str(ROOT / "skills"))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
