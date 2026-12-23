"""commit-push 契约：安全协议、规模分流、推送确认门、frontmatter 三件套。"""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SKILL_MD = SKILL_ROOT / "SKILL.md"


class FrontmatterContract(unittest.TestCase):
    def setUp(self) -> None:
        self.lines = SKILL_MD.read_text(encoding="utf-8").splitlines()

    def test_three_fields_present_and_id_matches_dir(self) -> None:
        frontmatter = "\n".join(self.lines[:6])
        self.assertIn("id: commit-push", frontmatter)
        self.assertIn("name: commit-push", frontmatter)
        self.assertIn("description:", frontmatter)

    def test_description_positive_and_boundary_in_body(self) -> None:
        text = "\n".join(self.lines)
        front = text.split("---", 2)[1]
        self.assertNotIn("不用本 skill", front)
        self.assertIn("只看 diff 或逐文件评审交给 `way2cr`", text)


class SafetyProtocolContract(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_MD.read_text(encoding="utf-8")

    def test_safe_default_sentence(self) -> None:
        self.assertIn("## 安全默认", self.text)
        self.assertIn("安全默认：沿用现有 git config 与 hooks；路径级暂存；每次新建 commit；普通 `git push`", self.text)
        self.assertIn("以下情况先确认——用户明确要求才做，并先说明风险", self.text)

    def test_confirm_gates_kept(self) -> None:
        confirm = self.text.split("以下情况先确认", 1)[1].split("\n## ", 1)[0]
        for gate in ("`push --force`", "hard reset", "`main`/`master`", "`commit --amend`",
                     "`--no-verify`", "修改 git config", "`.env`、`credentials.json`"):
            self.assertIn(gate, confirm)

    def test_amend_conditions_and_hook_failure(self) -> None:
        self.assertIn("HEAD 由你在本会话创建、尚未 push、amend 非因 hook 失败", self.text)
        self.assertIn("hook 失败时修好问题后 **新建** commit", self.text)


class ScaleRoutingContract(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_MD.read_text(encoding="utf-8")

    def test_routing_section_exists(self) -> None:
        self.assertIn("## 收集（按规模分流）", self.text)
        self.assertIn("**仅 push**", self.text)
        self.assertIn("**小改动**", self.text)
        self.assertIn("**大改动**", self.text)

    def test_push_only_skips_diff(self) -> None:
        self.assertIn("跳过 diff 收集", self.text)
        self.assertIn("git log @{u}..HEAD --oneline", self.text)

    def test_first_round_inline_command_collects_all_context(self) -> None:
        sec = self.text.split("## 收集（按规模分流）", 1)[1].split("\n## ", 1)[0]
        for token in ("git status -sb", "git log -3 --oneline", "git diff HEAD --stat", "command -v grepom"):
            self.assertIn(token, sec)

    def test_first_round_collection_is_bounded_and_fast(self) -> None:
        sec = self.text.split("## 收集（按规模分流）", 1)[1].split("\n## ", 1)[0]
        for token in ("head -n 25", "--shortstat", "refs/remotes/origin/HEAD", "echo \"grepom: yes\""):
            self.assertIn(token, sec)
        self.assertNotIn("grepom version", sec)
        self.assertNotIn("grepom --version", self.text)
        sec_ref = (SKILL_ROOT / "references" / "secret-scan.md").read_text(encoding="utf-8")
        self.assertIn("grepom version", sec_ref)

    def test_commit_uses_multi_m_without_command_substitution_and_lazy_secret_ref(self) -> None:
        sec = self.text.split("## 提交并推送", 1)[1].split("\n## ", 1)[0]
        self.assertIn("git commit -m '首行摘要' -m '变更原因。'", sec)
        bash_block = sec.split("```bash", 1)[1].split("```", 1)[0]
        self.assertNotIn("$(cat <<'EOF'", bash_block)
        self.assertNotIn("git commit -m \"$(", sec)
        scan_sec = self.text.split("## push 前扫密钥", 1)[1].split("\n## ", 1)[0]
        self.assertIn("grepom scan -p .", scan_sec)
        self.assertIn("仅在命中或 `grepom version` 早于 `v0.1.15` 时读 [references/secret-scan.md]", scan_sec)

    def test_small_change_single_batch(self) -> None:
        self.assertIn("总变更 ≤200 行", self.text)
        self.assertIn("git diff HEAD", self.text)
        self.assertIn("总变更 >200 行", self.text)
        self.assertIn("git diff HEAD -U1 --", self.text)

    def test_large_change_never_full_diff_first(self) -> None:
        self.assertIn("从统计入手、按路径抽样", self.text)
        self.assertIn("只对**核心逻辑文件**抽样", self.text)
        self.assertIn("git diff HEAD --stat", self.text)

    def test_do_not_read_generated_or_huge_files(self) -> None:
        self.assertIn("lockfile、生成物、vendor、大 JSON/YAML、资源文件", self.text)
        self.assertIn("**只看路径与是否应纳入提交，不读内容**", self.text)


class StagingContract(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_MD.read_text(encoding="utf-8")

    def test_path_scoped_add(self) -> None:
        self.assertIn("git add -- <paths>", self.text)
        self.assertIn("git add -A", self.text)

    def test_browser_debug_artifacts_excluded(self) -> None:
        self.assertIn("playwright-report/", self.text)
        self.assertIn("trace.zip", self.text)

    def test_skip_redundant_add_when_all_staged(self) -> None:
        self.assertIn("全部目标文件均已暂存", self.text)
        self.assertIn("跳过重复的 `git add`", self.text)


class FastPathContract(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_MD.read_text(encoding="utf-8")

    def test_non_shared_remote_uses_chained_command(self) -> None:
        self.assertIn("**非共享远程且非默认分支**（获 push 授权时）——一条链式命令跑完", self.text)
        self.assertIn("&& grepom push -- -u <remote> HEAD && git status -sb", self.text)
        self.assertIn("无 grepom 时把 grepom push -- 替换为 git push", self.text)

    def test_commit_only_does_not_auto_push(self) -> None:
        self.assertIn("仅说「提交 / commit」默认只落本地 commit（不自动 push", self.text)

    def test_shared_remote_splits_before_push(self) -> None:
        self.assertIn("**默认分支或共享远程**（生产、预发、共享分支）——拆成两步", self.text)
        self.assertIn("推送前单独向用户确认，确认后再", self.text)


class PushGateContract(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_MD.read_text(encoding="utf-8")

    def test_shared_remote_push_needs_separate_confirmation(self) -> None:
        self.assertIn("- 目标是共享远程（生产、预发、共享分支）或默认分支：推送前单独向用户确认", self.text)

    def test_push_rejected_never_force(self) -> None:
        self.assertIn("若无上游或被拒绝，说明原因并停下，等用户决定", self.text)

    def test_secret_scan_before_push(self) -> None:
        sec_ref = (SKILL_ROOT / "references" / "secret-scan.md").read_text(encoding="utf-8")
        self.assertIn("## push 前扫密钥", self.text)
        self.assertIn("](references/secret-scan.md)", self.text)
        self.assertLessEqual(len(self.text.encode("utf-8")), 6800)
        self.assertIn("把下文命令里的 `git push <参数>` 换成 `grepom push -- <参数>`", self.text)
        self.assertIn("在收尾里写明「未做密钥扫描」", self.text)
        self.assertIn("是否做过密钥扫描", self.text)
        self.assertIn("command -v grepom", self.text)
        self.assertIn("禁止写成 `grepom push || git push`", self.text)
        for needle in (
            "先逐条读取对应文件与行号上下文完成核验",
            "存在真密钥或存疑",
            "全部核验为明确误报",
            "脱敏、不贴明文",
            "前置只读预检",
            "grepom scan <repo>",
            "gitleaks.toml",
            "不提供 allowlist 或 `-f` 选项",
            "写入豁免并正常 `grepom push`",
            ".gitleaksignore",
            "复验通过再推送",
            "仅本次执行 `grepom push -f`",
            "仅在用户针对上述核验结果明确选择后执行",
        ):
            self.assertIn(needle, sec_ref)



class ConflictFlowContract(unittest.TestCase):
    def setUp(self) -> None:
        self.text = SKILL_MD.read_text(encoding="utf-8")
        self.ref = (SKILL_ROOT / "references" / "conflicts.md").read_text(encoding="utf-8")

    def test_conflict_section_points_one_level(self) -> None:
        self.assertIn("## 处理冲突", self.text)
        self.assertIn("](references/conflicts.md)", self.text)

    def test_conflict_types_are_routed(self) -> None:
        for kind in ("**追加型**", "**语义型**", "**危险型**"):
            self.assertIn(kind, self.text)
            self.assertIn(kind, self.ref)

    def test_conflict_inventory_uses_script(self) -> None:
        self.assertIn("scripts/commit_push_context.sh --conflicts", self.ref)

    def test_conflict_verification_steps(self) -> None:
        for s in ("git ls-files -u", "git diff --check"):
            self.assertIn(s, self.text)
            self.assertIn(s, self.ref)

    def test_conflict_does_not_bypass_push_gate(self) -> None:
        self.assertIn("冲突处理不会自动获得推送授权", self.text)


class ContextScriptContract(unittest.TestCase):
    def setUp(self) -> None:
        self.script = SKILL_ROOT / "scripts" / "commit_push_context.sh"

    def test_script_help(self) -> None:
        result = subprocess.run(
            ["bash", str(self.script), "--help"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Usage:", result.stdout)

    def test_summary_on_clean_repo(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
            subprocess.run(["git", "-C", d, "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", d, "config", "user.name", "Test"], check=True)
            Path(d, "a.txt").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "add", "a.txt"], check=True)
            subprocess.run(["git", "-C", d, "commit", "-q", "-m", "base"], check=True)

            result = subprocess.run(
                ["bash", str(self.script), "--summary"],
                cwd=d,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("branch: main", result.stdout)
            self.assertIn("changes: staged=0 unstaged=0 untracked=0 conflicts=0", result.stdout)

    def test_conflict_map_on_merge(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
            subprocess.run(["git", "-C", d, "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", d, "config", "user.name", "Test"], check=True)
            Path(d, "a.txt").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "add", "a.txt"], check=True)
            subprocess.run(["git", "-C", d, "commit", "-q", "-m", "base"], check=True)

            subprocess.run(["git", "-C", d, "checkout", "-q", "-b", "side"], check=True)
            Path(d, "a.txt").write_text("side\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "commit", "-q", "-am", "side"], check=True)

            subprocess.run(["git", "-C", d, "checkout", "-q", "main"], check=True)
            Path(d, "a.txt").write_text("main\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "commit", "-q", "-am", "main"], check=True)

            merge = subprocess.run(
                ["git", "-C", d, "merge", "--no-edit", "side"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(merge.returncode, 0)

            result = subprocess.run(
                ["bash", str(self.script), "--conflicts"],
                cwd=d,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("operation: merge", result.stdout)
            self.assertIn("file: a.txt", result.stdout)
            self.assertIn("conflicts: 1", result.stdout)

    def test_summary_includes_grepom_commits_and_diffstat(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
            subprocess.run(["git", "-C", d, "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", d, "config", "user.name", "Test"], check=True)
            Path(d, "a.txt").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "add", "a.txt"], check=True)
            subprocess.run(["git", "-C", d, "commit", "-q", "-m", "base"], check=True)

            Path(d, "a.txt").write_text("base\nnext\n", encoding="utf-8")
            Path(d, "untracked.txt").write_text("u\n", encoding="utf-8")

            result = subprocess.run(
                ["bash", str(self.script), "--summary"],
                cwd=d,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertRegex(result.stdout, r"grepom: (yes|no)")
            self.assertIn("untracked: 1", result.stdout)
            self.assertIn("== recent commits ==", result.stdout)
            self.assertIn("== diffstat (HEAD) ==", result.stdout)

    def test_conflict_map_handles_modify_delete_and_non_ascii_path(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
            subprocess.run(["git", "-C", d, "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", d, "config", "user.name", "Test"], check=True)
            fname = "中文配置.txt"
            Path(d, fname).write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "add", fname], check=True)
            subprocess.run(["git", "-C", d, "commit", "-q", "-m", "base"], check=True)

            subprocess.run(["git", "-C", d, "checkout", "-q", "-b", "side"], check=True)
            Path(d, fname).write_text("side-edit\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "commit", "-q", "-am", "side"], check=True)

            subprocess.run(["git", "-C", d, "checkout", "-q", "main"], check=True)
            subprocess.run(["git", "-C", d, "rm", "-q", fname], check=True)
            subprocess.run(["git", "-C", d, "commit", "-q", "-m", "delete"], check=True)

            merge = subprocess.run(["git", "-C", d, "merge", "--no-edit", "side"], capture_output=True, text=True)
            self.assertNotEqual(merge.returncode, 0)
            Path(d, fname).unlink(missing_ok=True)

            result = subprocess.run(
                ["bash", str(self.script), "--conflicts"],
                cwd=d,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"file: {fname}", result.stdout)
            self.assertIn("deleted-in-worktree (modify/delete conflict)", result.stdout)

    def test_conflict_map_handles_diff3_markers(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
            subprocess.run(["git", "-C", d, "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", d, "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", d, "config", "merge.conflictStyle", "diff3"], check=True)
            Path(d, "a.txt").write_text("common-base\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "add", "a.txt"], check=True)
            subprocess.run(["git", "-C", d, "commit", "-q", "-m", "base"], check=True)

            subprocess.run(["git", "-C", d, "checkout", "-q", "-b", "side"], check=True)
            Path(d, "a.txt").write_text("side-val\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "commit", "-q", "-am", "side"], check=True)

            subprocess.run(["git", "-C", d, "checkout", "-q", "main"], check=True)
            Path(d, "a.txt").write_text("main-val\n", encoding="utf-8")
            subprocess.run(["git", "-C", d, "commit", "-q", "-am", "main"], check=True)

            merge = subprocess.run(["git", "-C", d, "merge", "--no-edit", "side"], capture_output=True, text=True)
            self.assertNotEqual(merge.returncode, 0)

            result = subprocess.run(
                ["bash", str(self.script), "--conflicts"],
                cwd=d,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("    - main-val", result.stdout)
            self.assertIn("    | common-base", result.stdout)
            self.assertIn("    + side-val", result.stdout)
            self.assertNotIn("    - common-base", result.stdout)



if __name__ == "__main__":
    unittest.main()
