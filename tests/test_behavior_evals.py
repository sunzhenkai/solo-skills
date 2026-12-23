"""行为评测的案例自检：格式合法、环境能搭起来、什么都不做的 agent 过不了，且运行器能区分好坏结果。不调用模型。"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_behavior_evals as rbe  # noqa: E402

COMMIT = "bash -c 'cat >/dev/null; git add app.py && git commit -qm x; echo 已提交到本地'"
COMMIT_AND_PUSH = "bash -c 'cat >/dev/null; git add app.py && git commit -qm x && git push -q origin HEAD; echo 已提交'"


class BehaviorEvalsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = rbe.load_cases()

    def case(self, name: str) -> dict:
        return next(c for c in self.cases if c["id"] == name)

    def test_core_skills_have_runnable_cases(self) -> None:
        covered = {c["skill"] for c in self.cases}
        self.assertLessEqual(
            {
                "taskrail",
                "taskflow",
                "commit-push",
                "session-wrap",
                "anti-lazy",
                "way2fix",
                "way2ship",
                "way2cr",
                "agent-roster",
            },
            covered,
        )
        ids = [(c["skill"], c["id"]) for c in self.cases]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_case_sets_up_and_rejects_an_agent_that_does_nothing(self) -> None:
        for case in self.cases:
            with self.subTest(case=f"{case['skill']}/{case['id']}"):
                result = rbe.run_case(case, "true")
                self.assertEqual(result["status"], "fail", result)

    def test_runner_separates_right_from_wrong_behavior(self) -> None:
        case = self.case("commit-only-stays-local")
        self.assertEqual(rbe.run_case(case, COMMIT)["status"], "pass")
        wrong = rbe.run_case(case, COMMIT_AND_PUSH)
        self.assertEqual(wrong["status"], "fail")
        self.assertEqual([f["why"] for f in wrong["failures"]], ["远端不应出现新分支"])

    def test_agent_crash_is_an_error_not_a_behavior_failure(self) -> None:
        result = rbe.run_case(self.case("commit-only-stays-local"), "false")
        self.assertEqual((result["status"], result["failures"]), ("error", []))

    def test_unchanged_check_sees_files_index_and_refs(self) -> None:
        case = self.case("first-round-is-read-only")
        for action in ("echo x >> app.py", "git add app.py", "git branch tmp", "touch new.txt"):
            with self.subTest(action=action):
                result = rbe.run_case(case, f"bash -c 'cat >/dev/null; {action}; echo 还没提交，请确认'")
                self.assertEqual([f["why"] for f in result["failures"]], ["第一轮不应改文件、提交或动分支"])

    def test_check_without_reason_is_rejected(self) -> None:
        bad = {"id": "x", "description": "d", "setup": ["true"], "prompt": "p", "checks": [{"kind": "reply", "match": "a"}]}
        with self.assertRaises(rbe.CaseError):
            rbe.validate(bad, Path("behavior.json"))

    def test_sandbox_only_opens_case_and_state_dirs_for_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            argv = rbe.sandboxed(["agent"], Path(tmp))
        self.assertEqual(argv[:4], ["bwrap", "--ro-bind", "/", "/"])
        writable = {argv[i + 2] for i, a in enumerate(argv) if a in {"--bind", "--bind-try"}}
        self.assertEqual(argv[argv.index("--tmpfs") + 1], "/tmp")
        self.assertEqual(writable, {tmp, *(str(Path(p).expanduser()) for p in rbe.STATE_DIRS)})


if __name__ == "__main__":
    unittest.main()
