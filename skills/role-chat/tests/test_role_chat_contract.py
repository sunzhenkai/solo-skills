"""role-chat：frontmatter、角色注册表与 references 一致性。"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES_DIR = ROOT / "references" / "roles"

ROLE_RE = re.compile(r"references/roles/([a-z0-9-]+)\.md")
EXPECTED_ROLES = {
    "finance",
    "dev-engineer",
    "architect",
    "product-manager",
    "english-tutor",
}


def _skill() -> str:
    return (ROOT / "SKILL.md").read_text(encoding="utf-8")


def _frontmatter(skill_md: str) -> str:
    parts = skill_md.split("---", 2)
    if len(parts) < 3:
        return ""
    return parts[1]


class ContractTest(unittest.TestCase):
    def test_frontmatter_name_matches_directory(self) -> None:
        self.assertEqual(ROOT.name, "role-chat")
        text = _skill()
        self.assertIn("name: role-chat", text)
        self.assertIn("id: role-chat", text)

    def test_description_declares_manual_trigger_only(self) -> None:
        fm = _frontmatter(_skill())
        self.assertIn("disable-model-invocation: true", fm)
        self.assertIn("手动点名", fm)
        # 占位符只在正文渲染，写进 frontmatter 会让 sync 的残留校验失败。
        self.assertNotIn("{{slash:", fm)

    def test_roles_is_parameter_after_manual_entry(self) -> None:
        text = _skill()
        fm = _frontmatter(text)
        self.assertIn("手动点名 role-chat 进入后，用 roles= 选择角色", fm)
        self.assertIn("`roles=`、角色短名和多视角要求都是进入后的输入，不单独触发", text)

    def test_gate_sections_present(self) -> None:
        text = _skill()
        self.assertIn("仅手动触发", text)
        self.assertIn("门 2", text)
        self.assertIn("超过 **2 个**", text)
        self.assertIn("默认互斥", text)

    def test_registry_roles_have_reference_files(self) -> None:
        refs = set(ROLE_RE.findall(_skill()))
        self.assertEqual(refs, EXPECTED_ROLES)
        for role_id in refs:
            self.assertTrue((ROLES_DIR / f"{role_id}.md").is_file(), role_id)

    def test_no_orphan_role_files(self) -> None:
        on_disk = {path.stem for path in ROLES_DIR.glob("*.md")}
        self.assertEqual(on_disk, set(ROLE_RE.findall(_skill())))

    def test_example_roles_match_registry(self) -> None:
        for group in re.findall(r"roles=([a-z0-9,-]+)", _skill()):
            for role_id in group.split(","):
                self.assertIn(role_id, EXPECTED_ROLES, f"示例含未注册角色：{role_id}")

    def test_role_files_share_entry_and_exit_sections(self) -> None:
        for path in sorted(ROLES_DIR.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            self.assertIn("## 身份与视角", text, path.name)
            self.assertIn("## 切换信号", text, path.name)

    def test_slash_placeholder_used(self) -> None:
        text = _skill()
        self.assertIn("{{slash:role-chat}}", text)
        self.assertNotIn("/role-chat", text)

    def test_english_tutor_preserves_legacy_rules(self) -> None:
        tutor = (ROLES_DIR / "english-tutor.md").read_text(encoding="utf-8")
        for needle in (
            "CET-4",
            "CET-6",
            "IELTS 5.5",
            "IELTS 6.5",
            "自由",
            "默认 **CET-4**",
            "**Coach:**",
            "✏️",
            "换话题",
            "更难",
            "更简单",
            "结束",
            "最多指出 **2 个问题**",
            "全程用英语对话",
        ):
            self.assertIn(needle, tutor)

    def test_only_installable_and_dev_dirs_present(self) -> None:
        entries = {path.name for path in ROOT.iterdir()}
        # patches/ 与 evals/ 是开发/审计目录（AGENTS.md），不进安装面。
        self.assertEqual(entries - {"patches"}, {"SKILL.md", "references", "tests", "evals"})

    def test_runtime_allowlist_compatibility(self) -> None:
        import os

        # 安装策略归 dotfiles 所有（agents/runtime.yaml）；通过 DOTFILES_ROOT
        # 指向本机检出，缺失时跳过。stdlib-only：不解析 YAML，对原文行断言
        # （结构由 dotfiles 侧保证）。
        candidates = [
            Path(p) / "agents" / "runtime.yaml"
            for p in filter(None, [os.environ.get("DOTFILES_ROOT")])
        ]
        runtime = next((c for c in candidates if c.is_file()), None)
        if runtime is None:
            self.skipTest("DOTFILES_ROOT 未设置或 agents/runtime.yaml 不存在")
        text = runtime.read_text(encoding="utf-8")
        self.assertIn("SKILL.md", text)
        self.assertIn("references", text)

    def test_shared_skill_has_no_private_content(self) -> None:
        blobs = [_skill()]
        blobs += [path.read_text(encoding="utf-8") for path in ROLES_DIR.glob("*.md")]
        for text in blobs:
            for needle in ("/home/", "~/.agents", "dotf ", "sunzhenkai"):
                self.assertNotIn(needle, text)

    def test_roles_keep_strict_readonly_boundary(self) -> None:
        for path in sorted(ROLES_DIR.glob("*.md")):
            self.assertNotIn("除非用户明确要", path.read_text(encoding="utf-8"), path.name)


if __name__ == "__main__":
    unittest.main()
