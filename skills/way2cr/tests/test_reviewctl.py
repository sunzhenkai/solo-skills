from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "reviewctl.py"


def load_reviewctl():
    spec = importlib.util.spec_from_file_location("reviewctl", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["reviewctl"] = mod
    spec.loader.exec_module(mod)
    return mod


rc = load_reviewctl()


class ReviewctlTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "repos").mkdir()

    def _git(self, repo: Path, *args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)
        return proc.stdout.strip()

    def _init_repo(self, rel: str) -> Path:
        repo = self.tmp / "repos" / rel
        repo.mkdir(parents=True)
        self._git(repo, "init")
        self._git(repo, "config", "user.email", "test@example.invalid")
        self._git(repo, "config", "user.name", "tester")
        (repo / "README").write_text("init\n", encoding="utf-8")
        self._git(repo, "add", ".")
        self._git(repo, "commit", "-m", "init")
        self._git(repo, "branch", "-M", "main")
        return repo

    def test_resolve_by_basename_and_ambiguous(self) -> None:
        self._init_repo("group/service")
        hit = rc.resolve_repo(self.tmp, "service")
        self.assertEqual(hit["basename"], "service")
        self.assertTrue(hit["git_root"].endswith("service"))

        self._init_repo("other/service")
        amb = rc.resolve_repo(self.tmp, "service")
        self.assertTrue(amb.get("ambiguous"))
        self.assertEqual(len(amb["candidates"]), 2)

    def test_inspect_recommends_uncommitted_vs_default_branch(self) -> None:
        repo = self._init_repo("svc")
        (repo / "dirty.txt").write_text("x\n", encoding="utf-8")
        payload = rc.inspect_repo(self.tmp, "svc")
        self.assertEqual(payload["recommendation"], "uncommitted")
        self.assertTrue(payload["needs_confirm"])

        self._git(repo, "add", "dirty.txt")
        self._git(repo, "commit", "-m", "dirty")
        self._git(repo, "checkout", "-b", "feat-x")
        (repo / "feat.txt").write_text("y\n", encoding="utf-8")
        self._git(repo, "add", "feat.txt")
        self._git(repo, "commit", "-m", "feat")
        payload = rc.inspect_repo(self.tmp, "svc")
        self.assertEqual(payload["recommendation"], "default-branch")
        self.assertEqual(payload["ahead_of_default"], 1)

        (repo / "wip.txt").write_text("z\n", encoding="utf-8")
        payload = rc.inspect_repo(self.tmp, "svc")
        self.assertEqual(payload["recommendation"], "ask")

    def test_preview_modes_exclusions_and_guidelines(self) -> None:
        repo = self._init_repo("app")
        (repo / "AGENTS.md").write_text("- Check error handling\n", encoding="utf-8")
        (repo / "src.py").write_text("print(1)\n", encoding="utf-8")
        (repo / "package-lock.json").write_text("{}\n", encoding="utf-8")
        self._git(repo, "add", ".")
        self._git(repo, "commit", "-m", "base files")

        # uncommitted: tracked change + untracked + lockfile + custom exclude
        (repo / "src.py").write_text("print(1)\nprint(2)\n", encoding="utf-8")
        (repo / "new.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
        (repo / "bundle.min.js").write_text("var a=1;", encoding="utf-8")
        (repo / "skip.tmp").write_text("ignored", encoding="utf-8")
        prev = rc.preview_changes(self.tmp, "app", mode="uncommitted", exclude="*.tmp")
        self.assertEqual(prev["guidelines"], ["AGENTS.md"])
        rev_paths = {f["path"] for f in prev["reviewable_files"]}
        exc_map = {f["path"]: f["reason"] for f in prev["excluded_files"]}
        self.assertEqual(rev_paths, {"src.py", "new.py"})
        self.assertEqual(exc_map["bundle.min.js"], "generated")
        self.assertIn("excluded", exc_map["skip.tmp"])

        # commit mode
        self._git(repo, "add", "src.py", "new.py")
        self._git(repo, "commit", "-m", "feat commit")
        sha = self._git(repo, "rev-parse", "--short", "HEAD")
        cprev = rc.preview_changes(self.tmp, "app", mode="commit", commit=sha)
        self.assertEqual(cprev["commit"], sha)
        self.assertEqual({f["path"] for f in cprev["reviewable_files"]}, {"src.py", "new.py"})

        # default-branch / range mode
        self._git(repo, "checkout", "-b", "feat-branch")
        (repo / "branch.py").write_text("x = 42\n", encoding="utf-8")
        self._git(repo, "add", "branch.py")
        self._git(repo, "commit", "-m", "branch work")
        bprev = rc.preview_changes(self.tmp, "app", mode="default-branch")
        self.assertEqual(bprev["from"], "main")
        self.assertEqual(bprev["to"], "HEAD")
        self.assertEqual({f["path"] for f in bprev["reviewable_files"]}, {"branch.py"})

    def test_prefs_get_set_clear_and_reject_sensitive(self) -> None:
        prefs_path = self.tmp / "cfg" / "prefs.json"
        initial = rc.load_prefs(prefs_path)
        self.assertEqual(initial["engines"]["claude"]["model"], "")

        rc.set_prefs(prefs_path, engine="claude", model="sonnet", mode="plugin", set_default_engine=True, persist_default="save=yes")
        rc.set_prefs(prefs_path, engine="codex", model="o3")
        loaded = rc.load_prefs(prefs_path)
        self.assertEqual(loaded["default_engine"], "claude")
        self.assertTrue(loaded["persist_default"])
        self.assertEqual(loaded["engines"]["claude"]["model"], "sonnet")
        self.assertEqual(loaded["engines"]["claude"]["mode"], "plugin")
        self.assertEqual(loaded["engines"]["codex"]["model"], "o3")

        rc.set_prefs(prefs_path, default_engine="builtin", persist_default="no")
        loaded2 = rc.load_prefs(prefs_path)
        self.assertEqual(loaded2["default_engine"], "builtin")
        self.assertFalse(loaded2["persist_default"])

        rc.clear_prefs(prefs_path, engine="claude")
        after_clear = rc.load_prefs(prefs_path)
        self.assertEqual(after_clear["engines"]["claude"]["model"], "")
        self.assertEqual(after_clear["default_engine"], "builtin")
        self.assertEqual(after_clear["engines"]["codex"]["model"], "o3")

        with self.assertRaises(rc.ReviewError):
            rc._assert_safe_value("api_key", "secret-123")

    def test_default_probe_is_fast_and_skips_subprocesses(self) -> None:
        prefs_path = self.tmp / "prefs.json"
        rc.set_prefs(prefs_path, engine="codex", model="gpt-5.2", set_default_engine=True, persist_default="yes")

        with mock.patch("shutil.which", side_effect=lambda name: f"/usr/bin/{name}"), mock.patch.object(
            rc, "_run_probe_cmd", side_effect=AssertionError("default probe must not spawn subprocesses")
        ):
            probed = rc.probe_engines(prefs_path)

        self.assertEqual(probed["default_engine"], "codex")
        self.assertTrue(probed["persist_default"])
        for eng in ("claude", "codex", "ocr"):
            self.assertTrue(probed["engines"][eng]["available"])
            self.assertFalse(probed["engines"][eng]["models_probed"])
            self.assertEqual(probed["engines"][eng]["models"], [])
        self.assertEqual(probed["engines"]["codex"]["saved_model"], "gpt-5.2")
        self.assertEqual(probed["engines"]["ocr"]["providers"], [])

    def test_parse_ocr_providers_filters_headers_and_hints(self) -> None:
        sample = """
\x1b[1mBuilt-in providers:\x1b[0m
NAME          API KEY              DEFAULT MODEL
------------  -------------------  --------------------
openai        OPENAI_API_KEY       gpt-4o
anthropic     ANTHROPIC_API_KEY    claude-sonnet-4-5
- google      GEMINI_API_KEY       gemini-2.5-pro
* deepseek    DEEPSEEK_API_KEY     deepseek-chat

Use `ocr llm test --provider <name>` to verify credentials.
"""
        providers = rc._parse_ocr_providers(sample)
        self.assertEqual(providers, ["openai", "anthropic", "google", "deepseek"])
        for bad in ("Built-in", "NAME", "Use", "------------"):
            self.assertNotIn(bad, providers)

    def test_probe_reads_configs_without_leaking_secrets(self) -> None:
        prefs_path = self.tmp / "prefs.json"
        rc.set_prefs(prefs_path, engine="codex", model="gpt-5.2")

        claude_cfg = self.tmp / "claude_settings.json"
        claude_cfg.write_text(
            json.dumps(
                {
                    "model": "claude-sonnet-4-6",
                    "enabledPlugins": ["code-review@anthropic"],
                    "env": {"ANTHROPIC_API_KEY": "sk-ant-do-not-leak"},
                }
            ),
            encoding="utf-8",
        )
        codex_cfg = self.tmp / "codex_config.toml"
        codex_cfg.write_text(
            'model = "o3"\nmodel_provider = "openai"\n\n[profiles.fast]\nmodel = "gpt-5.1-codex"\n',
            encoding="utf-8",
        )

        with mock.patch("shutil.which", return_value=None):
            probed_claude = rc.probe_engines(prefs_path, engine="claude", claude_settings=claude_cfg)
            probed_codex = rc.probe_engines(prefs_path, engine="codex", codex_config=codex_cfg)

        raw_dump = json.dumps({"claude": probed_claude, "codex": probed_codex})
        self.assertNotIn("sk-ant-do-not-leak", raw_dump)
        self.assertTrue(probed_claude["engines"]["claude"]["models_probed"])
        self.assertTrue(probed_claude["engines"]["claude"]["has_code_review_plugin"])
        self.assertIn("claude-sonnet-4-6", probed_claude["engines"]["claude"]["models"])
        self.assertTrue(probed_codex["engines"]["codex"]["models_probed"])
        self.assertEqual(probed_codex["engines"]["codex"]["saved_model"], "gpt-5.2")
        self.assertTrue(probed_codex["engines"]["codex"]["has_saved_model"])
        self.assertIn("o3", probed_codex["engines"]["codex"]["models"])
        self.assertIn("gpt-5.1-codex", probed_codex["engines"]["codex"]["models"])

    def test_parse_mr_urls(self) -> None:
        gl = rc.parse_mr_url("https://gitlab.example.invalid/group/service/-/merge_requests/88")
        self.assertEqual(gl["kind"], "gitlab")
        self.assertEqual(gl["project"], "group/service")
        self.assertEqual(gl["iid"], 88)
        self.assertEqual(gl["repo_hint"], "service")

        gh = rc.parse_mr_url("https://github.example.invalid/example-org/example-repo/pull/12")
        self.assertEqual(gh["kind"], "github")
        self.assertEqual(gh["project"], "example-org/example-repo")
        self.assertEqual(gh["iid"], 12)

    def test_change_name_and_priority(self) -> None:
        self.assertEqual(
            rc.change_name(repo_basename="service", mode="mr", mr_iid=88, title="Fix timeout"),
            "service-mr-88-fix-timeout",
        )
        self.assertEqual(
            rc.change_name(repo_basename="service", mode="commit", commit="abc1234def"),
            "service-commit-abc1234def",
        )
        self.assertEqual(rc.classify_priority("SQL injection in query builder"), "P0")
        self.assertEqual(rc.classify_priority("nil deref on empty payload"), "P1")
        self.assertEqual(rc.classify_priority("missing test for retry path"), "P2")
        self.assertEqual(rc.classify_priority("rename helper for clarity"), "P3")

    def test_severity_mapping_beats_heuristic(self) -> None:
        comments = rc.normalize_comments(
            {
                "comments": [
                    {"path": "a.go", "content": "rename helper for clarity", "severity": "critical"},
                    {"path": "b.go", "content": "SQL injection in query builder", "severity": "low"},
                    {"path": "c.go", "content": "rename helper for clarity"},
                    {"path": "d.go", "content": "whatever", "priority": "P1", "severity": "low"},
                ]
            }
        )
        by_path = {c["path"]: c["priority"] for c in comments}
        self.assertEqual(by_path["a.go"], "P0")
        self.assertEqual(by_path["b.go"], "P3")
        self.assertEqual(by_path["c.go"], "P3")
        self.assertEqual(by_path["d.go"], "P1")
        self.assertEqual([c["priority"] for c in comments], ["P0", "P1", "P3", "P3"])

    def test_write_review_commit_mode(self) -> None:
        ocr = {
            "engine": "ocr-delegate",
            "status": "complete",
            "session_id": "delegate-20261016-120000",
            "summary": {"files_reviewed": 1, "comments": 1},
            "comments": [
                {"path": "a.go", "content": "SQL injection", "severity": "critical", "start_line": 1, "end_line": 2},
            ],
            "warnings": ["b.go: skipped, binary file"],
        }
        meta = {"repo": "group/service", "mode": "commit", "date": "2026-10-16", "branch": "main", "commit": "abc1234", "default_branch": "main"}
        result = rc.write_review(self.tmp, ocr, meta)
        self.assertEqual(result["change_name"], "service-commit-abc1234")
        review = (self.tmp / result["review"]).read_text(encoding="utf-8")
        self.assertIn("commit: abc1234", review)
        self.assertIn("- Commit：`abc1234`", review)
        self.assertIn("delegate-20261016-120000", review)
        self.assertIn("### P0", review)
        self.assertIn("b.go: skipped, binary file", review)
        self.assertNotIn("- LLM：", review)
        self.assertTrue((self.tmp / result["raw"]).exists())

    def test_write_review_with_plan_and_render_without_disk(self) -> None:
        res = {
            "engine": "codex",
            "status": "complete",
            "session_id": "codex-20261127",
            "llm": {"provider": "codex", "model": "o3"},
            "summary": {"files_reviewed": 2, "comments": 1},
            "comments": [
                {"path": "main.py", "content": "race condition in cache", "priority": "P1", "start_line": 12, "end_line": 18}
            ],
        }
        meta = {
            "repo": "group/service",
            "mode": "uncommitted",
            "date": "2026-11-27",
            "branch": "main",
            "default_branch": "main",
            "guidelines": ["AGENTS.md"],
        }
        rendered = rc.render_result(res, meta, fmt="summary")
        self.assertIn("`codex / o3`", rendered["output"])
        self.assertNotIn("完整文档", rendered["output"])
        self.assertFalse((self.tmp / "docs").exists())

        written = rc.write_review(self.tmp, res, meta, plan_text="# Review Plan\n\n- Focus on concurrency")
        self.assertIn("plan", written)
        self.assertTrue((self.tmp / written["plan"]).is_file())
        review = (self.tmp / written["review"]).read_text(encoding="utf-8")
        self.assertIn("- 引擎：`codex`", review)
        self.assertIn("- LLM：`codex` / `o3`", review)
        self.assertIn("`AGENTS.md`", review)
        index_text = (self.tmp / "docs/reviews/INDEX.md").read_text(encoding="utf-8")
        self.assertIn("| codex |", index_text)

    def test_write_review_records_llm_backend(self) -> None:
        ocr = {
            "status": "complete",
            "session_id": "s1",
            "llm": {"provider": "anthropic", "model": "claude-opus-4-6"},
            "summary": {"files_reviewed": 1, "comments": 0},
            "comments": [],
        }
        meta = {"repo": "group/service", "mode": "default-branch", "date": "2026-10-16", "branch": "feat", "from": "origin/main", "to": "HEAD", "default_branch": "main"}
        result = rc.write_review(self.tmp, ocr, meta)
        review = (self.tmp / result["review"]).read_text(encoding="utf-8")
        self.assertIn("- LLM：`anthropic` / `claude-opus-4-6`", review)

    def test_write_review_sorted_summary(self) -> None:
        ocr = {
            "status": "success",
            "session_id": "abc",
            "summary": {"files_reviewed": 2, "comments": 2, "elapsed": "1s"},
            "comments": [
                {"path": "b.go", "content": "rename helper for clarity", "start_line": 3, "end_line": 3},
                {
                    "path": "a.go",
                    "content": "SQL injection in query builder",
                    "start_line": 10,
                    "end_line": 12,
                    "existing_code": "db.Exec(q)",
                    "suggestion_code": "db.Exec(q, args)",
                    "thinking": "user input concatenated",
                },
            ],
        }
        meta = {
            "repo": "group/service",
            "mode": "default-branch",
            "date": "2026-08-13",
            "change_name": "service-feat-x",
            "branch": "feat-x",
            "from": "origin/main",
            "to": "HEAD",
        }
        result = rc.write_review(self.tmp, ocr, meta)
        review = (self.tmp / result["review"]).read_text(encoding="utf-8")
        self.assertIn("### P0", review)
        self.assertIn("### P3", review)
        self.assertLess(review.index("### P0"), review.index("### P3"))
        summary = result["summary"]
        self.assertIn("P0=1", summary)
        self.assertIn("[P0] SQL injection", summary)
        self.assertTrue(summary.index("### P0") < summary.index("### P3"))
        self.assertTrue((self.tmp / "docs/reviews/INDEX.md").exists())
        printed = rc.render_summary(meta, [], result["review"])
        self.assertIn("No findings.", printed)

    def test_render_pure_markdown_output_and_raw_flag(self) -> None:
        meta_path = self.tmp / "meta.json"
        meta_path.write_text(
            json.dumps(
                {
                    "repo": "group/service",
                    "mode": "mr",
                    "date": "2026-12-02",
                    "branch": "feat",
                    "from": "origin/main",
                    "to": "refs/code-review/mr-10",
                    "mr_url": "https://gitlab.example.invalid/group/service/-/merge_requests/10",
                }
            ),
            encoding="utf-8",
        )
        res_with_findings = {
            "engine": "builtin",
            "status": "complete",
            "session_id": "builtin-1",
            "llm": {"provider": "session", "model": "current-session"},
            "comments": [
                {"path": "pkg/a.go", "start_line": 10, "end_line": 12, "priority": "P1", "content": "nil check missing"}
            ],
        }
        res_no_findings = {
            "engine": "builtin",
            "status": "complete",
            "session_id": "builtin-2",
            "llm": {"provider": "session", "model": "current-session"},
            "comments": [],
        }

        for idx, (res_data, expected_marker) in enumerate(
            ((res_with_findings, "Findings"), (res_no_findings, "No findings.")), 1
        ):
            res_path = self.tmp / f"res-{idx}.json"
            comment_path = self.tmp / f"comment-{idx}.md"
            res_path.write_text(json.dumps(res_data), encoding="utf-8")

            proc_out = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "render",
                    "--result-json",
                    str(res_path),
                    "--meta-json",
                    str(meta_path),
                    "--format",
                    "full",
                    "--output",
                    str(comment_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(proc_out.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["output_file"], str(comment_path))
            comment_text = comment_path.read_text(encoding="utf-8")
            self.assertFalse(comment_text.lstrip().startswith("{"))
            self.assertIn(expected_marker, comment_text)

            proc_raw = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "render",
                    "--result-json",
                    str(res_path),
                    "--meta-json",
                    str(meta_path),
                    "--format",
                    "full",
                    "--raw-markdown",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertFalse(proc_raw.stdout.lstrip().startswith("{"))
            self.assertIn(expected_marker, proc_raw.stdout)

        # default render remains JSON
        proc_default = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "render",
                "--result-json",
                str(self.tmp / "res-1.json"),
                "--meta-json",
                str(meta_path),
                "--format",
                "summary",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        default_payload = json.loads(proc_default.stdout)
        self.assertTrue(default_payload["ok"])
        self.assertIn("output", default_payload)

    def test_resolve_repo_prefers_codes_main_and_checks_origin(self) -> None:
        ws = self.tmp / "ws"
        main_repo = ws / "codes" / "service"
        main_repo.mkdir(parents=True)
        self._git(main_repo, "init")
        self._git(main_repo, "config", "user.email", "test@example.invalid")
        self._git(main_repo, "config", "user.name", "tester")
        (main_repo / "README").write_text("init\n", encoding="utf-8")
        self._git(main_repo, "add", ".")
        self._git(main_repo, "commit", "-m", "init")
        self._git(main_repo, "branch", "-M", "main")
        self._git(main_repo, "remote", "add", "origin", "git@gitlab.example.invalid:group/service.git")

        wt1 = ws / "worktrees" / "t1" / "service"
        wt2 = ws / "worktrees" / "t2" / "service"
        wt1.parent.mkdir(parents=True)
        wt2.parent.mkdir(parents=True)
        self._git(main_repo, "worktree", "add", "-b", "wt-1", str(wt1))
        self._git(main_repo, "worktree", "add", "-b", "wt-2", str(wt2))

        resolved = rc.resolve_repo(
            ws,
            "service",
            mr_url="https://gitlab.example.invalid/group/service/-/merge_requests/12",
        )
        self.assertEqual(resolved["git_root"], "codes/service")
        self.assertEqual(resolved["git_root_abs"], str(main_repo.resolve()))

        with self.assertRaises(rc.ReviewError):
            rc.resolve_repo(
                ws,
                "service",
                mr_url="https://gitlab.example.invalid/other-group/service/-/merge_requests/12",
            )

        # Two main repos outside codes/ remain ambiguous
        other_main = ws / "sandbox" / "other-service"
        other_main.mkdir(parents=True)
        self._git(other_main, "init")
        self._git(other_main, "config", "user.email", "test@example.invalid")
        self._git(other_main, "config", "user.name", "tester")
        (other_main / "README").write_text("x\n", encoding="utf-8")
        self._git(other_main, "add", ".")
        self._git(other_main, "commit", "-m", "init")
        other_wt = ws / "alt" / "other-service"
        other_wt.parent.mkdir(parents=True)
        self._git(other_main, "init")
        other_main2 = ws / "mirror" / "other-service"
        other_main2.mkdir(parents=True)
        self._git(other_main2, "init")
        amb = rc.resolve_repo(ws, "other-service")
        self.assertTrue(amb.get("ambiguous"))
        self.assertEqual(len(amb["candidates"]), 2)

    def test_test_mr_exports_reuses_gosum_and_compares_baseline(self) -> None:
        ws = self.tmp / "gows"
        repo = ws / "codes" / "gosvc"
        repo.mkdir(parents=True)
        self._git(repo, "init")
        self._git(repo, "config", "user.email", "test@example.invalid")
        self._git(repo, "config", "user.name", "tester")
        self._git(repo, "remote", "add", "origin", "https://gitlab.example.invalid/group/gosvc.git")

        (repo / ".gitignore").write_text("go.sum\n", encoding="utf-8")
        (repo / "go.mod").write_text("module example.invalid/gosvc\n\ngo 1.21\n", encoding="utf-8")
        (repo / "okpkg").mkdir()
        (repo / "okpkg" / "ok_test.go").write_text(
            'package okpkg\nimport "testing"\nfunc TestOK(t *testing.T) {}\n',
            encoding="utf-8",
        )
        (repo / "prebad").mkdir()
        (repo / "prebad" / "bad_test.go").write_text(
            'package prebad\nimport "testing"\nfunc TestPreBad(t *testing.T) { t.Fatal("preexisting") }\n',
            encoding="utf-8",
        )
        self._git(repo, "add", ".")
        self._git(repo, "commit", "-m", "base")
        self._git(repo, "branch", "-M", "main")
        base_sha = self._git(repo, "rev-parse", "HEAD")

        # Local untracked go.sum (gitignored)
        (repo / "go.sum").write_text("// local go.sum\n", encoding="utf-8")

        # MR ref 1: preexisting failure + new failure
        self._git(repo, "checkout", "-b", "mr-new-fail")
        (repo / "newbad").mkdir()
        (repo / "newbad" / "new_test.go").write_text(
            'package newbad\nimport "testing"\nfunc TestNewBad(t *testing.T) { t.Fatal("new failure") }\n',
            encoding="utf-8",
        )
        self._git(repo, "add", "newbad")
        self._git(repo, "commit", "-m", "add newbad")
        mr_new_fail_sha = self._git(repo, "rev-parse", "HEAD")

        # MR ref 2: only preexisting failure
        self._git(repo, "checkout", "main")
        self._git(repo, "checkout", "-b", "mr-pre-only")
        (repo / "okpkg" / "extra_test.go").write_text(
            'package okpkg\nimport "testing"\nfunc TestExtraOK(t *testing.T) {}\n',
            encoding="utf-8",
        )
        self._git(repo, "add", "okpkg")
        self._git(repo, "commit", "-m", "add extra ok")
        mr_pre_only_sha = self._git(repo, "rev-parse", "HEAD")

        # Switch back to main and verify test_mr never mutates repo HEAD/status
        self._git(repo, "checkout", "main")
        log_dir = self.tmp / "test-logs"

        res1 = rc.test_mr(
            ws,
            "gosvc",
            ref=mr_new_fail_sha,
            base_ref=base_sha,
            log_dir=str(log_dir),
            mr_url="https://gitlab.example.invalid/group/gosvc/-/merge_requests/99",
        )
        self.assertEqual(res1["status"], "new_failures")
        self.assertEqual(res1["target"]["reused_files"], ["go.sum"])
        self.assertTrue(Path(res1["target"]["log_file"]).is_file())
        self.assertEqual(res1["comparison"]["new_failures"], ["example.invalid/gosvc/newbad"])
        self.assertEqual(res1["comparison"]["preexisting_failures"], ["example.invalid/gosvc/prebad"])
        self.assertEqual(res1["comparison"]["new_failed_tests"], ["TestNewBad"])
        self.assertEqual(res1["comparison"]["preexisting_failed_tests"], ["TestPreBad"])
        self.assertEqual(self._git(repo, "rev-parse", "HEAD"), base_sha)
        self.assertEqual(self._git(repo, "status", "--porcelain"), "")

        res2 = rc.test_mr(
            ws,
            "gosvc",
            ref=mr_pre_only_sha,
            base_ref=base_sha,
            log_dir=str(log_dir),
        )
        self.assertEqual(res2["status"], "preexisting_only")
        self.assertEqual(res2["comparison"]["new_failures"], [])
        self.assertEqual(res2["comparison"]["preexisting_failures"], ["example.invalid/gosvc/prebad"])

        text_out = rc.render_test_mr_text(res1)
        self.assertIn("新增失败包：example.invalid/gosvc/newbad", text_out)
        self.assertIn("预存失败包：example.invalid/gosvc/prebad", text_out)
        self.assertIn(res1["target"]["log_file"], text_out)


    def test_render_omits_empty_arrow_and_keeps_verified_warnings_in_summary(self) -> None:
        meta_uncommitted = {"repo": "group/svc", "mode": "uncommitted", "change_name": "chg", "engine": "builtin"}
        res_empty = {
            "engine": "builtin",
            "status": "complete",
            "comments": [],
            "warnings": ["[verified] auth.go:10：已核验非空守卫", "plain warning"],
        }
        summary = rc.render_result(res_empty, meta_uncommitted, "summary")["output"]
        full = rc.render_result(res_empty, meta_uncommitted, "full")["output"]
        self.assertNotIn("→ ``", summary)
        self.assertNotIn("→ ``", full)
        self.assertIn("No findings.", summary)
        self.assertIn("[verified] auth.go:10：已核验非空守卫", summary)
        self.assertNotIn("plain warning", summary)

    def test_missing_or_invalid_json_returns_structured_error_not_traceback(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "render",
                "--result-json",
                str(self.tmp / "missing-result.json"),
                "--meta-json",
                str(self.tmp / "missing-meta.json"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertNotIn("Traceback", proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertFalse(payload["ok"])
        self.assertIn("failed to read JSON", payload["error"])

    def test_render_comment_format_and_title_dedup(self) -> None:
        meta = {
            "repo": "group/service",
            "mode": "range",
            "change_name": "service-mr-12",
            "branch": "feat-x",
            "default_branch": "main",
            "from": "origin/main",
            "to": "refs/code-review/mr-12",
            "mr_url": "https://gitlab.example.invalid/group/service/-/merge_requests/12",
        }
        res = {
            "engine": "builtin",
            "status": "complete",
            "session_id": "builtin-20261218",
            "llm": {"provider": "session", "model": "current-session"},
            "summary": {"files_reviewed": 3, "comments": 2},
            "comments": [
                {
                    "path": "pkg/a.go",
                    "start_line": 10,
                    "end_line": 15,
                    "priority": "P1",
                    "title": "显式标题不重复",
                    "content": "详细说明与触发路径",
                },
                {
                    "path": "pkg/b.go",
                    "start_line": 20,
                    "end_line": 25,
                    "priority": "P2",
                    "content": "多行首行标题\n\n这里是具体原因与影响。",
                },
            ],
        }
        summary_out = rc.render_result(res, meta, fmt="summary")["output"]
        full_out = rc.render_result(res, meta, fmt="full")["output"]
        comment_out = rc.render_result(res, meta, fmt="comment")["output"]

        self.assertIn("[P1] 显式标题不重复 — `pkg/a.go:10-15`", summary_out)
        self.assertIn("[P2] 多行首行标题 — `pkg/b.go:20-25`", summary_out)

        self.assertTrue(full_out.startswith("---\n"))
        self.assertFalse(comment_out.startswith("---\n"))
        self.assertTrue(comment_out.startswith("# Code Review · service-mr-12\n"))
        self.assertNotIn("elapsed=?", full_out)
        self.assertNotIn("elapsed=?", comment_out)
        self.assertEqual(comment_out.count("多行首行标题"), 1)
        self.assertIn("这里是具体原因与影响。", comment_out)
        self.assertEqual(comment_out.count("显式标题不重复"), 1)
        self.assertIn("详细说明与触发路径", comment_out)

        res_path = self.tmp / "comment-res.json"
        meta_path = self.tmp / "comment-meta.json"
        out_path = self.tmp / "comment-out.md"
        res_path.write_text(json.dumps(res), encoding="utf-8")
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "render",
                "--result-json",
                str(res_path),
                "--meta-json",
                str(meta_path),
                "--format",
                "comment",
                "--output",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertTrue(json.loads(proc.stdout)["ok"])
        written_comment = out_path.read_text(encoding="utf-8")
        self.assertFalse(written_comment.startswith("---\n"))
        self.assertEqual(written_comment.count("多行首行标题"), 1)

        gl_raw = "Title\nBody\n--------------------------------------------\nDiscussions\n--------------------------------------------\nThread A\n"
        self.assertEqual(rc._extract_gitlab_discussions(gl_raw), "Thread A")

    def test_prepare_mr_updates_remote_tracking_ref_and_exports_snapshot(self) -> None:
        ws = self.tmp / "prepws"
        bare = self.tmp / "origin.git"
        bare.mkdir(parents=True)
        self._git(bare, "init", "--bare")

        seed = self.tmp / "seed"
        seed.mkdir(parents=True)
        self._git(seed, "init")
        self._git(seed, "config", "user.email", "test@example.invalid")
        self._git(seed, "config", "user.name", "tester")
        (seed / "keep.txt").write_text("v1\n", encoding="utf-8")
        (seed / "obsolete.txt").write_text("old\n", encoding="utf-8")
        self._git(seed, "add", ".")
        self._git(seed, "commit", "-m", "v1")
        self._git(seed, "branch", "-M", "main")
        self._git(seed, "remote", "add", "origin", str(bare))
        self._git(seed, "push", "origin", "main")

        # Clone into ws/codes/svc while origin/main is at v1
        local = ws / "codes" / "svc"
        local.parent.mkdir(parents=True)
        self._git(ws, "clone", str(bare), str(local))
        self._git(local, "config", "user.email", "test@example.invalid")
        self._git(local, "config", "user.name", "tester")
        stale_main_sha = self._git(local, "rev-parse", "origin/main")

        # Advance remote main to v2 so local origin/main becomes stale
        (seed / "base_v2.txt").write_text("base v2\n", encoding="utf-8")
        self._git(seed, "add", "base_v2.txt")
        self._git(seed, "commit", "-m", "v2 on main")
        self._git(seed, "push", "origin", "main")
        fresh_main_sha = self._git(seed, "rev-parse", "HEAD")
        self.assertNotEqual(stale_main_sha, fresh_main_sha)

        # Create MR branch on top of v2 and push to refs/merge-requests/43/head
        self._git(seed, "checkout", "-b", "feat/mr-43")
        (seed / "keep.txt").write_text("v1\nmr change\n", encoding="utf-8")
        (seed / "added.go").write_text("package svc\n", encoding="utf-8")
        (seed / "obsolete.txt").unlink()
        self._git(seed, "add", "-A")
        self._git(seed, "commit", "-m", "mr 43 work")
        mr_head_sha = self._git(seed, "rev-parse", "HEAD")
        self._git(seed, "push", "origin", "HEAD:refs/merge-requests/43/head")

        # Keep local repo origin pointing at bare, verify origin check via mocked _origin_url
        mr_url = "https://gitlab.example.invalid/group/svc/-/merge_requests/43/diffs"
        fake_meta = {
            "title": "Demo MR 43",
            "state": "opened",
            "author": "alice",
            "source_branch": "feat/mr-43",
            "target_branch": "main",
            "web_url": "https://gitlab.example.invalid/group/svc/-/merge_requests/43",
            "description": "Summary text",
            "discussions": "Thread 1",
            "base_sha": fresh_main_sha,
            "head_sha": mr_head_sha,
        }
        export_dir = self.tmp / "mr-snapshot"
        prefs_path = self.tmp / "prefs.json"

        with mock.patch.object(rc, "_origin_url", return_value="git@gitlab.example.invalid:group/svc.git"), mock.patch.object(
            rc, "_fetch_mr_metadata", return_value=fake_meta
        ), mock.patch("shutil.which", return_value=None):
            prep = rc.prepare_mr(ws, mr_url, export_dir=str(export_dir), prefs_path=prefs_path)

        # Local origin/main MUST be updated from stale v1 to fresh v2, so base_v2.txt is NOT in diff
        self.assertEqual(prep["refs"]["from_sha"], fresh_main_sha)
        self.assertEqual(prep["refs"]["to_sha"], mr_head_sha)
        self.assertEqual(prep["refs"]["merge_base"], fresh_main_sha)
        self.assertEqual(self._git(local, "rev-parse", "origin/main"), fresh_main_sha)
        self.assertEqual(self._git(local, "rev-parse", "HEAD"), stale_main_sha)
        self.assertEqual(self._git(local, "status", "--porcelain"), "")

        rev_paths = {f["path"] for f in prep["preview"]["reviewable_files"]}
        self.assertEqual(rev_paths, {"keep.txt", "added.go", "obsolete.txt"})
        self.assertNotIn("base_v2.txt", rev_paths)

        snap = prep["snapshot"]
        self.assertTrue(Path(snap["diff_patch"]).is_file())
        self.assertIn("mr change", Path(snap["diff_patch"]).read_text(encoding="utf-8"))
        self.assertEqual(sorted(snap["exported_files"]), ["added.go", "keep.txt"])
        self.assertTrue((Path(snap["files_dir"]) / "keep.txt").is_file())
        self.assertTrue((Path(snap["files_dir"]) / "added.go").is_file())
        self.assertFalse((Path(snap["files_dir"]) / "obsolete.txt").exists())

    def test_test_mr_masked_changed_go_package_targeted_rerun_and_unverified(self) -> None:
        ws = self.tmp / "maskedws"
        repo = ws / "codes" / "gosvc"
        repo.mkdir(parents=True)
        self._git(repo, "init")
        self._git(repo, "config", "user.email", "test@example.invalid")
        self._git(repo, "config", "user.name", "tester")
        (repo / "go.mod").write_text("module example.invalid/gosvc\n\ngo 1.21\n", encoding="utf-8")
        (repo / "ext").mkdir()
        (repo / "ext" / "logic.go").write_text("package ext\nfunc Add(a, b int) int { return a + b }\n", encoding="utf-8")
        # Alphabetically first test calls os.Exit(1), aborting the whole package before later tests run
        (repo / "ext" / "a_preexisting_test.go").write_text(
            'package ext\nimport (\n\t"os"\n\t"testing"\n)\nfunc TestAAbort(t *testing.T) { os.Exit(1) }\n',
            encoding="utf-8",
        )
        self._git(repo, "add", ".")
        self._git(repo, "commit", "-m", "base with os.Exit")
        self._git(repo, "branch", "-M", "main")
        base_sha = self._git(repo, "rev-parse", "HEAD")

        # Case 1: MR adds a PASSING test in the masked package
        self._git(repo, "checkout", "-b", "mr-masked-pass")
        (repo / "ext" / "z_new_test.go").write_text(
            'package ext\nimport "testing"\nfunc TestZNewPass(t *testing.T) { if Add(1, 2) != 3 { t.Fatal("bad") } }\n',
            encoding="utf-8",
        )
        self._git(repo, "add", "ext")
        self._git(repo, "commit", "-m", "add passing test in masked pkg")
        mr_pass_sha = self._git(repo, "rev-parse", "HEAD")

        # Case 2: MR adds a FAILING test in the masked package (hidden from full `go test ./...` by os.Exit)
        self._git(repo, "checkout", "main")
        self._git(repo, "checkout", "-b", "mr-masked-fail")
        (repo / "ext" / "z_new_test.go").write_text(
            'package ext\nimport "testing"\nfunc TestZNewFail(t *testing.T) { t.Fatal("real regression") }\n',
            encoding="utf-8",
        )
        self._git(repo, "add", "ext")
        self._git(repo, "commit", "-m", "add failing test in masked pkg")
        mr_fail_sha = self._git(repo, "rev-parse", "HEAD")

        # Case 3: MR edits only production code in masked package without touching any *_test.go
        self._git(repo, "checkout", "main")
        self._git(repo, "checkout", "-b", "mr-masked-unverified")
        (repo / "ext" / "logic.go").write_text("package ext\nfunc Add(a, b int) int { return a + b + 0 }\n", encoding="utf-8")
        self._git(repo, "add", "ext")
        self._git(repo, "commit", "-m", "prod only edit in masked pkg")
        mr_unverified_sha = self._git(repo, "rev-parse", "HEAD")
        self._git(repo, "checkout", "main")

        log_dir = self.tmp / "masked-logs"

        res_pass = rc.test_mr(ws, "gosvc", ref=mr_pass_sha, base_ref=base_sha, log_dir=str(log_dir))
        self.assertEqual(res_pass["status"], "preexisting_only")
        masked_pass = res_pass["comparison"]["masked_changed_packages"]
        self.assertEqual(len(masked_pass), 1)
        self.assertEqual(masked_pass[0]["status"], "passed")
        self.assertEqual(masked_pass[0]["targeted_tests"], ["TestZNewPass"])
        self.assertIn("定向补跑通过：TestZNewPass", rc.render_test_mr_text(res_pass))

        res_fail = rc.test_mr(ws, "gosvc", ref=mr_fail_sha, base_ref=base_sha, log_dir=str(log_dir))
        self.assertEqual(res_fail["status"], "new_failures")
        self.assertIn("TestZNewFail", res_fail["comparison"]["new_failed_tests"])
        self.assertIn("example.invalid/gosvc/ext", res_fail["comparison"]["new_failures"])
        self.assertIn("定向补跑失败：TestZNewFail", rc.render_test_mr_text(res_fail))

        res_unverified = rc.test_mr(ws, "gosvc", ref=mr_unverified_sha, base_ref=base_sha, log_dir=str(log_dir))
        self.assertEqual(res_unverified["status"], "preexisting_with_unverified_changes")
        self.assertEqual(res_unverified["comparison"]["unverified_changed_packages"], ["example.invalid/gosvc/ext"])
        self.assertIn("未完成验证", rc.render_test_mr_text(res_unverified))


if __name__ == "__main__":
    unittest.main()
