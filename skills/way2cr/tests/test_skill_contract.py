"""way2cr 文本契约测试：校验 SKILL.md 与 5 个 references 的流程、多引擎、模型记忆与硬闸。"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
BUILTIN = (ROOT / "references" / "builtin-review.md").read_text(encoding="utf-8")
EXTERNAL = (ROOT / "references" / "external-agents.md").read_text(encoding="utf-8")
OCR = (ROOT / "references" / "ocr-mode.md").read_text(encoding="utf-8")
DELEGATE = (ROOT / "references" / "delegate-mode.md").read_text(encoding="utf-8")
MR = (ROOT / "references" / "mr-mode.md").read_text(encoding="utf-8")


class DescriptionAndSizeTest(unittest.TestCase):
    def test_frontmatter_and_alias(self) -> None:
        head = SKILL.split("---", 2)[1]
        self.assertIn("id: way2cr", head)
        self.assertIn("name: way2cr", head)
        self.assertIn("原 way-to-cr / solo-code-review", head)
        self.assertIn("P0~P3", head)
        self.assertNotIn("docs/reviews", head)

    def test_skill_under_8kb_and_direct_links(self) -> None:
        self.assertLessEqual(len(SKILL.encode("utf-8")), 7800)
        for rel in (
            "references/builtin-review.md",
            "references/external-agents.md",
            "references/ocr-mode.md",
            "references/delegate-mode.md",
            "references/mr-mode.md",
        ):
            self.assertIn(rel, SKILL)
            self.assertTrue((ROOT / rel).is_file(), rel)


class FourStepFlowTest(unittest.TestCase):
    def test_four_steps_present(self) -> None:
        self.assertIn("### 1. 思考审查内容与范围（范围确认门）", SKILL)
        self.assertIn("### 2. 选择 Review 方案（方案确认门）", SKILL)
        self.assertIn("### 3. 模型选择与记忆复用 + 执行审查", SKILL)
        self.assertIn("### 4. 分级出报告、可选落盘与可选发布 MR/PR", SKILL)

    def test_confirm_gate_table_and_preview(self) -> None:
        for rec in ("uncommitted", "default-branch", "ask", "nothing"):
            self.assertIn(f"| `{rec}` |", SKILL)
        self.assertIn("必须让用户二选一，禁止默默合并两种 diff", SKILL)
        self.assertIn("reviewctl preview", SKILL)

    def test_four_engines_in_step2(self) -> None:
        self.assertIn("reviewctl probe", SKILL)
        for eng in ("builtin", "claude", "codex", "ocr"):
            self.assertIn(f"| `{eng}` |", SKILL)


class ModelMemoryTest(unittest.TestCase):
    def test_model_selection_and_reuse_rules(self) -> None:
        self.assertIn("仅 `claude`、`codex`、`ocr`（原生 `review`）需要选定模型", SKILL)
        self.assertIn("default_engine", SKILL)
        self.assertIn("persist_default", SKILL)
        self.assertIn("一步确认或直接沿用", SKILL)
        self.assertIn("prefs.json", SKILL)
        self.assertIn("严禁写入 key/token", SKILL)
        self.assertIn("reviewctl prefs set", SKILL)
        self.assertIn("自动复用已记住模型", SKILL)
        self.assertIn("换模型", SKILL)


class BuiltinAndExternalAgentsTest(unittest.TestCase):
    def test_builtin_covers_guidelines_and_checklist(self) -> None:
        self.assertIn("用 `git show <to>:<path>` 读取", BUILTIN)
        self.assertIn("AGENTS.md", BUILTIN)
        self.assertIn("干净会话", BUILTIN)
        self.assertIn("默认隔离视角与证伪立场", BUILTIN)
        self.assertIn("跨文件核验与论据证伪", BUILTIN)
        self.assertIn("运行期", BUILTIN)
        self.assertIn("不可逆状态变更", BUILTIN)
        self.assertIn("前置守卫", BUILTIN)
        self.assertIn("信号丢失", BUILTIN)
        self.assertIn("归因", BUILTIN)
        self.assertIn("[verified]", BUILTIN)
        self.assertIn("No findings.", BUILTIN)
        self.assertIn("七维审查清单", BUILTIN)
        self.assertIn("依赖发布卫生", BUILTIN)
        self.assertIn("pre-release", BUILTIN)
        self.assertIn("save=no", BUILTIN)
        self.assertIn("--format comment|full", BUILTIN)
        self.assertIn("--raw-markdown", BUILTIN)
        self.assertIn('"title":', BUILTIN)
        self.assertIn("prepare-mr --export-dir", BUILTIN)
        self.assertIn('"engine": "builtin"', BUILTIN)

    def test_unmentioned_mr_impact_checks(self) -> None:
        self.assertIn("完成以下三项核验", BUILTIN)
        self.assertIn("**MR 未提及的影响面核验**", BUILTIN)
        self.assertIn("**共享定义的全部使用方**", BUILTIN)
        self.assertIn("超过 10 处时优先核查对外入口、鉴权边界与序列化出参", BUILTIN)
        self.assertIn("**放宽后的异常输入**", BUILTIN)
        self.assertIn("原先报错、现在静默成功的，记为 finding", BUILTIN)

    def test_candidates_are_verified_before_report(self) -> None:
        self.assertIn("逐条复核并分级", SKILL)
        self.assertIn("`missing_evidence` 须为空", SKILL)
        for item in ("论断成立", "触发可达", "非有意设计", "建议相称"):
            self.assertIn(f"| {item} |", BUILTIN)
        for level in ("reproduced", "traced", "unconfirmed"):
            self.assertIn(f"- `{level}`：", BUILTIN)
        self.assertIn('"evidence":', BUILTIN)

    def test_builtin_review_speed_budget(self) -> None:
        self.assertIn("执行效率（速度约束）", BUILTIN)
        self.assertIn("先列证伪清单", BUILTIN)
        self.assertIn("证据并行批量取", BUILTIN)
        self.assertIn("完整函数", BUILTIN)
        self.assertIn("核验范围按优先级收窄", BUILTIN)
        self.assertIn("P0/P1", BUILTIN)
        self.assertIn("慢执行体设超时", BUILTIN)
        self.assertIn("超时", BUILTIN)
        self.assertIn("按风险选引擎", BUILTIN)
        self.assertIn("审查效率：所有引擎遵循 [references/builtin-review.md]", SKILL)
        # Efficiency rules live only in builtin-review.md section 7
        for text in (SKILL, MR):
            self.assertNotIn("证据并行批量取", text)
            self.assertNotIn("论据清单、并行批量", text)

    def test_skill_links_isolated_subagent_and_falsification_gate(self) -> None:
        self.assertIn("默认派只读 subagent", SKILL)
        self.assertIn("证伪视角", SKILL)
        self.assertIn("跨文件与论据核验门禁", SKILL)

    def test_external_agents_claude_and_codex(self) -> None:
        self.assertIn("claude --model <model> -p", EXTERNAL)
        self.assertIn("/code-review", EXTERNAL)
        self.assertIn("codex review --uncommitted", EXTERNAL)
        self.assertIn("codex review --base", EXTERNAL)
        self.assertIn("codex review --commit", EXTERNAL)
        self.assertIn("codex exec --sandbox read-only", EXTERNAL)


class OcrAndDelegateTest(unittest.TestCase):
    def test_ocr_flags_and_failure_options(self) -> None:
        self.assertIn("ocr review --audience agent --format json --repo <git_root_abs> -o /tmp/way2cr-<key>-ocr.json", OCR)
        for flag in ("--effort", "--exclude", "--max-tokens-budget", "--resume", "--provider", "--model"):
            self.assertIn(flag, OCR)
        self.assertIn("`ocr llm test` 失败时停下", OCR)
        self.assertIn("ocr llm providers", OCR)

    def test_delegate_steps_and_schema(self) -> None:
        for cmd in ("ocr delegate preview --format json", "ocr delegate rule --format json"):
            self.assertIn(cmd, DELEGATE)
        for field in ("path", "content", "start_line", "severity", "category"):
            self.assertIn(f"`{field}`", DELEGATE)
        self.assertIn("reviewed 或 skipped（带原因）", DELEGATE)
        self.assertIn("`--provider/--model` 不适用", DELEGATE)


class FetchOnlyAndArtifactTest(unittest.TestCase):
    def test_mr_fetch_only(self) -> None:
        self.assertIn("**只 fetch，不 checkout、不 stash**", MR)
        self.assertIn("prepare-mr", SKILL)
        self.assertIn("prepare-mr", MR)
        self.assertIn("+refs/heads/<target_branch>:refs/remotes/origin/<target_branch>", MR)
        self.assertIn("+merge-requests/<iid>/head:refs/code-review/mr-<iid>", MR)
        self.assertIn("+pull/<iid>/head:refs/code-review/pr-<iid>", MR)
        self.assertIn("--format comment", MR)
        self.assertIn("--default-engine <engine>", MR)
        self.assertNotIn("--set-default-engine <engine>", MR)
        self.assertIn("preexisting_with_unverified_changes", MR)
        self.assertIn("glab mr view <iid> --repo", MR)
        self.assertIn(" -c", MR)
        self.assertIn("gh pr view", MR)
        self.assertIn("title,body", MR)
        self.assertIn("--comments", MR)
        self.assertIn("兜底声明与前提假设", MR)
        self.assertIn("逐条证伪", MR)
        self.assertIn("只读 subagent", MR)
        self.assertIn("不执行 `checkout` / `stash` / `reset`", SKILL)

    def test_test_mr_scope_offline_and_inconclusive(self) -> None:
        for flag in ("--scope all", "--allow-network"):
            self.assertIn(flag, MR)
        self.assertIn("默认离线", MR)
        self.assertIn("| `inconclusive`（2） |", MR)
        self.assertIn("不得报成失败或通过", MR)

    def test_mr_freshness_gate(self) -> None:
        self.assertIn("输出报告前跑 `reviewctl check-mr`", SKILL)
        self.assertIn("--meta-out /tmp/way2cr-<key>-meta.json", SKILL)
        self.assertIn("--meta-out /tmp/way2cr-<key>-meta.json", MR)
        for verdict in ("`fresh`", "`stale`", "`merged` / `closed`"):
            self.assertIn(f"| {verdict} |", MR)
        self.assertIn("--mark-reviewed <head_sha>", MR)
        self.assertIn("`new_notes`", MR)

    def test_review_and_tests_run_once(self) -> None:
        self.assertIn("**一轮审查只做一遍**", BUILTIN)
        self.assertIn("主流程接手完成剩余部分", BUILTIN)
        self.assertIn("从核验清单抽查至少 3 条", BUILTIN)
        self.assertIn("跨仓源码先查工作区内已克隆的仓库", BUILTIN)
        self.assertIn("由主流程在派出 subagent 后放到后台跑一次", MR)

    def test_temp_files_are_scoped_to_one_review(self) -> None:
        self.assertIn("清理时只删本轮 `<key>` 的文件", SKILL)
        docs = [SKILL, *(p.read_text(encoding="utf-8") for p in sorted((ROOT / "references").glob("*.md")))]
        for path in re.findall(r"/tmp/[\w.<>*-]+", "\n".join(docs)):
            self.assertRegex(path, r"^/tmp/way2cr-(<key>-|test-\*)")

    def test_optional_artifacts_and_summary_only(self) -> None:
        self.assertIn("docs/reviews/{YYYY-MM-DD}/{change-name}/", SKILL)
        for name in ("raw.json", "review.md", "summary.md", "plan.md", "INDEX.md"):
            self.assertIn(name, SKILL)
        self.assertIn("reviewctl render", SKILL)
        self.assertIn("仅输出 `reviewctl render` / `write` 返回的 `summary`", SKILL)

    def test_remote_write_and_credentials(self) -> None:
        self.assertIn("MR/PR 评论确认门", SKILL)
        self.assertIn("reviewctl publish --target mr|commit|inline", SKILL)
        self.assertIn("用户确认目标与内容后加 `--yes`", SKILL)
        self.assertIn("GITLAB_TOKEN", SKILL)
        self.assertIn("严禁编造凭据", SKILL)
        self.assertNotIn('GITLAB_TOKEN="$GITLAB_TOKEN" glab', SKILL)
        self.assertNotIn('GITLAB_TOKEN="$GITLAB_TOKEN" glab', MR)
        self.assertIn("`posted[].verified` 全为 `true` 才算发布成功", MR)
        self.assertIn("`unanchored`", MR)
        self.assertIn("prefs set --deny", MR)
        self.assertIn("--output /tmp/way2cr-<key>-comment.md", MR)
        self.assertIn("reviewctl.py", MR)
        self.assertIn("test-mr", MR)
        self.assertIn("--mr-url", MR)
        self.assertIn("origin", MR)


class BoundaryAndEvolutionTest(unittest.TestCase):
    def test_boundaries_and_self_evolution(self) -> None:
        self.assertIn("无 diff 的全仓静态扫描直接用 `ocr scan`", SKILL)
        self.assertIn("默认只审查、不改代码", SKILL)
        self.assertIn("交给 `role-review`", SKILL)
        self.assertIn("evals/cases.yaml", SKILL)
        self.assertIn("skill-upgrader", SKILL)

    def test_optional_post_cr_fix_prompt(self) -> None:
        self.assertIn("修复提示（可选）", SKILL)
        self.assertIn("无 findings 时省略", SKILL)
        self.assertIn("确认修复范围后再改代码", SKILL)
        self.assertIn("way2fix", SKILL)

    def test_external_agents_tool_call_budget(self) -> None:
        ext = (ROOT / "references" / "external-agents.md").read_text(encoding="utf-8")
        self.assertIn("范围与工具调用预算", ext)
        self.assertIn("≤20 次", ext)
        self.assertIn("live_models", ext)
        self.assertIn("--output-format stream-json --verbose", ext)
        self.assertIn("/tmp/way2cr-<key>-claude.ndjson", ext)


if __name__ == "__main__":
    unittest.main()
