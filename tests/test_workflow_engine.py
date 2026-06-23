#!/usr/bin/env python3
"""
Workflow engine integration tests.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT / "scripts"))

import memory_longterm  # noqa: E402
import frontier_scheduler  # noqa: E402
from memory_ops import update_planning_summary, update_review_summary, update_thinking_summary  # noqa: E402
import runtime_profile  # noqa: E402
import search_adapter  # noqa: E402
import unified_state  # noqa: E402
import workflow_engine  # noqa: E402
from trajectory_logger import load_trajectory  # noqa: E402


class TestWorkflowEngine(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        refs = Path(self.temp_dir) / "references" / "templates"
        refs.mkdir(parents=True, exist_ok=True)
        (refs / "task_plan.md").write_text(
            "# Task Plan: {{TASK_NAME}}\n\n> Created at: {{CREATED_AT}}\n",
            encoding="utf-8",
        )
        (refs / "progress.md").write_text(
            "# Progress\n\n## Current Phase\n\n- phase: initialization\n- status: pending\n",
            encoding="utf-8",
        )

    def tearDown(self):
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_initialize_planning_workflow_creates_runtime_files(self):
        result = workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)

        self.assertEqual(result["phase"], "PLANNING")
        self.assertEqual(result["skill_activation_level"], 0)
        self.assertTrue(result["plan_created"])
        self.assertTrue((Path(self.temp_dir) / "SESSION-STATE.md").exists())
        self.assertTrue((Path(self.temp_dir) / "progress.md").exists())
        self.assertFalse((Path(self.temp_dir) / "task_plan.md").exists())
        self.assertTrue((Path(self.temp_dir) / ".specs").exists())
        self.assertTrue((Path(self.temp_dir) / ".workflow_state.json").exists())
        self.assertTrue((Path(self.temp_dir) / ".task_tracker.json").exists())
        session_state = (Path(self.temp_dir) / "SESSION-STATE.md").read_text(encoding="utf-8")
        self.assertIn("## Skill 策略", session_state)
        self.assertIn("skill_policy", session_state)
        self.assertIn("use_skill", session_state)
        self.assertIn("skill_activation_level", session_state)
        self.assertIn("reference_selectors", session_state)
        self.assertIn("## 计划摘要", session_state)
        self.assertIn("plan_digest", session_state)

        progress_content = (Path(self.temp_dir) / "progress.md").read_text(encoding="utf-8")
        self.assertIn("## Planning Summary", progress_content)
        self.assertIn("plan_digest", progress_content)

        specs_root = Path(self.temp_dir) / ".specs"
        feature_dirs = list(specs_root.glob("*/"))
        self.assertGreater(len(feature_dirs), 0)
        feature_dir = feature_dirs[0]
        self.assertTrue((feature_dir / "spec.md").exists())
        self.assertTrue((feature_dir / "plan.md").exists())
        self.assertTrue((feature_dir / "tasks.md").exists())
        self.assertTrue((Path(self.temp_dir) / ".contract.json").exists())

        # Use unified state
        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "PLANNING")

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        is_valid, errors = unified_state.validate_workflow_state(self.temp_dir)
        self.assertTrue(is_valid, errors)
        self.assertEqual(snapshot["planning_summary"]["plan_source"], "tasks.md")
        self.assertGreaterEqual(snapshot["planning_summary"]["plan_task_count"], 1)
        self.assertIn("plan_digest", snapshot["planning_summary"])
        self.assertIsInstance(snapshot["planning_summary"]["worktree_recommended"], bool)

    def test_initialize_direct_answer_does_not_create_task_tracker_entry(self):
        result = workflow_engine.initialize_workflow("hello", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "DIRECT_ANSWER")
        self.assertEqual(result["profile_source"], "middleware+router")
        self.assertFalse(result["use_skill"])
        self.assertEqual(result["skill_activation_level"], 0)

        tracker = json.loads((Path(self.temp_dir) / ".task_tracker.json").read_text(encoding="utf-8"))
        self.assertEqual(tracker["tasks"], [])

    def test_initialize_review_fix_prompt_is_not_misclassified_as_chat(self):
        prompt = (
            "Work inside this repository. Review a workflow-engine issue, apply the minimal fix, "
            "verify the result, and close the task with explicit review evidence."
        )

        result = workflow_engine.initialize_workflow(prompt, workdir=self.temp_dir)

        self.assertNotEqual(result["trigger_type"], "DIRECT_ANSWER")
        self.assertNotEqual(result["phase"], "DIRECT_ANSWER")
        self.assertEqual(result["profile_source"], "middleware+router")
        self.assertTrue(result["created_task"])

    def test_initialize_full_workflow_uses_runtime_profile(self):
        result = workflow_engine.initialize_workflow("/agentic-workflow 开发一个电商系统", workdir=self.temp_dir)

        self.assertEqual(result["trigger_type"], "FULL_WORKFLOW")
        self.assertEqual(result["phase"], "RESEARCH")
        self.assertEqual(result["complexity"], "XL")
        self.assertEqual(result["profile_source"], "middleware+router")
        self.assertFalse(result["use_skill"])
        self.assertGreater(result["tokens_expected"], 0)
        self.assertEqual(result["skill_policy"], "disable")
        self.assertEqual(result["skill_activation_level"], 0)
        self.assertEqual(result["skill_context"], "")

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["runtime_profile_summary"]["skill_policy"], "disable")
        self.assertFalse(snapshot["runtime_profile_summary"]["use_skill"])
        self.assertEqual(snapshot["runtime_profile_summary"]["skill_activation_level"], 0)
        self.assertEqual(snapshot["runtime_profile_summary"]["profile_source"], "middleware+router")
        self.assertEqual(snapshot["runtime_profile_summary"]["complexity"], "XL")

    def test_initialize_executing_workflow_uses_seventy_five_activation_baseline(self):
        result = workflow_engine.initialize_workflow("用TDD方式实现一个栈", workdir=self.temp_dir)

        self.assertEqual(result["phase"], "EXECUTING")
        self.assertTrue(result["use_skill"])
        self.assertEqual(result["skill_policy"], "default_enable")
        self.assertEqual(result["skill_activation_level"], 75)

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["runtime_profile_summary"]["skill_activation_level"], 75)
        self.assertEqual(snapshot["runtime_profile_summary"]["complexity"], "M")
        self.assertEqual(snapshot["runtime_profile_summary"]["reference_selectors"], [])

        unified_snapshot = unified_state.get_state_snapshot(self.temp_dir)
        self.assertEqual(unified_snapshot["runtime_profile_summary"]["skill_activation_level"], 75)
        self.assertEqual(unified_snapshot["failure_event_summary"]["failure_event_count"], 0)
        self.assertEqual(unified_snapshot["runtime_profile_summary"]["complexity"], "M")
        self.assertEqual(unified_snapshot["runtime_profile_summary"]["reference_selectors"], [])

    def test_runtime_profile_activation_is_size_sensitive_for_executing(self):
        self.assertEqual(runtime_profile.skill_activation_level_for_phase("EXECUTING", "XS"), 50)
        self.assertEqual(runtime_profile.skill_activation_level_for_phase("EXECUTING", "M"), 75)
        self.assertEqual(runtime_profile.skill_activation_level_for_phase("DEBUGGING", "M"), 25)

    def test_reference_selectors_are_empty_below_100_activation(self):
        selectors = runtime_profile.reference_selectors_for_context(
            "EXECUTING",
            "XL",
            75,
            task_text="拆成两个并行子任务执行",
        )
        self.assertEqual(selectors, [])

    def test_reference_selectors_for_executing_parallel_context(self):
        selectors = runtime_profile.reference_selectors_for_context(
            "EXECUTING",
            "XL",
            100,
            task_text="拆成两个并行子任务执行",
        )
        self.assertEqual(selectors, ["parallel"])

    def test_reference_selectors_for_debugging_hard_case(self):
        selectors = runtime_profile.reference_selectors_for_context(
            "DEBUGGING",
            "M",
            100,
            task_text="排查环境依赖导致的无法复现问题",
            failure_count=3,
        )
        self.assertIn("report", selectors)
        self.assertIn("evidence", selectors)
        self.assertIn("hard", selectors)

    def test_runtime_profile_degrades_local_debugging_tasks(self):
        local_debug_text = "修复这个单文件 bug 并补一个回归"
        self.assertFalse(
            runtime_profile.should_use_skill_for_phase("DEBUGGING", "M", "DEBUGGING", local_debug_text)
        )
        self.assertEqual(
            runtime_profile.skill_activation_level_for_phase("DEBUGGING", "M", "DEBUGGING", local_debug_text),
            0,
        )

    def test_runtime_profile_debugging_activation_scales_with_context(self):
        self.assertEqual(
            runtime_profile.debugging_activation_level_for_context(
                "M",
                task_text="修复局部问题",
                owned_files_count=1,
                diff_size=3,
                failure_count=0,
            ),
            25,
        )
        self.assertEqual(
            runtime_profile.debugging_activation_level_for_context(
                "M",
                task_text="多文件重构后的连锁问题",
                owned_files_count=4,
                diff_size=9,
                failure_count=2,
            ),
            50,
        )

    def test_runtime_profile_shrinks_planning_and_debugging_prompts(self):
        """Verify skill context returns non-empty, phase-appropriate content.

        Since v6.4, skill context is assembled from tier files (tier_core.md etc.)
        when available, falling back to legacy PHASE_PROMPTS otherwise.
        We check for key methodology terms rather than exact legacy strings.
        """
        planning_prompt, planning_tokens = runtime_profile.build_skill_context("PLANNING", "XS")
        debugging_light_prompt, _ = runtime_profile.build_skill_context("DEBUGGING", "XS")
        debugging_deep_prompt, _ = runtime_profile.build_skill_context("DEBUGGING", "M")
        thinking_prompt, _ = runtime_profile.build_skill_context("THINKING", "M")

        # Planning: should contain planning methodology (from tier or legacy)
        self.assertTrue(len(planning_prompt) > 50, "Planning prompt too short")
        self.assertGreater(planning_tokens, 0)

        # Debugging light vs deep: deep should be longer (higher tier)
        self.assertTrue(len(debugging_light_prompt) > 50, "Debugging light prompt too short")
        self.assertTrue(len(debugging_deep_prompt) > 50, "Debugging deep prompt too short")
        self.assertGreaterEqual(len(debugging_deep_prompt), len(debugging_light_prompt))

        # Thinking: should contain qiushi methodology concepts
        self.assertTrue(len(thinking_prompt) > 100, "Thinking prompt too short")
        qiushi_terms = ["调查", "矛盾", "攻坚", "判断", "验证"]
        has_qiushi = any(term in thinking_prompt for term in qiushi_terms)
        self.assertTrue(has_qiushi, f"Thinking prompt missing qiushi terms: {thinking_prompt[:200]}")

    def test_runtime_profile_package_import_still_uses_tier_files(self):
        import importlib

        sys.path.insert(0, str(ROOT))
        packaged_runtime_profile = importlib.import_module("scripts.runtime_profile")
        prompt, tokens = packaged_runtime_profile.build_skill_context("EXECUTING", "M", workdir=".")

        self.assertGreater(tokens, 0)
        self.assertIn("<!-- tier:10% -->", prompt)
        self.assertIn("Execution Gate", prompt)

    def test_runtime_profile_reference_selector_loads_only_parallel_section(self):
        prompt, tokens = runtime_profile.build_skill_context(
            "EXECUTING",
            "XL",
            activation_level=100,
            task_text="拆成两个并行子任务执行",
            workdir=self.temp_dir,
        )
        self.assertGreater(tokens, 0)
        self.assertIn("## Parallel Dispatch Template", prompt)
        self.assertNotIn("## TASK_NOTES Template", prompt)

    def test_initialize_executing_workflow_keeps_reference_disabled_by_default(self):
        result = workflow_engine.initialize_workflow("用TDD方式实现一个栈", workdir=self.temp_dir)
        self.assertEqual(result["skill_activation_level"], 75)
        self.assertNotIn("## Parallel Dispatch Template", result["skill_context"])

    def test_thinking_context_includes_qiushi_summary(self):
        workflow_engine.initialize_workflow("从零开始设计一个新系统", workdir=self.temp_dir)

        result = workflow_engine.advance_workflow(
            "THINKING",
            workdir=self.temp_dir,
            progress=30,
            note="thinking summary check",
        )

        self.assertEqual(result["phase"], "THINKING")
        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        thinking_summary = snapshot["context_for_next_phase"]["thinking_summary"]
        self.assertEqual(thinking_summary["workflow_label"], "新项目启动")
        self.assertEqual(thinking_summary["thinking_mode"], "investigation_first")
        self.assertEqual(
            thinking_summary["thinking_methods"],
            ["调查研究", "矛盾分析", "群众路线", "持久战略"],
        )
        self.assertIn("目标完整性", thinking_summary["major_contradiction"])
        self.assertIn("最小可验证", thinking_summary["local_attack_point"])
        self.assertIn("战略", thinking_summary["stage_judgment"])
        self.assertIn("sources:0", thinking_summary["research_inputs"])
        self.assertIsInstance(thinking_summary["reasoning_trace_id"], str)
        self.assertEqual(len(thinking_summary["reasoning_trace_id"]), 12)
        self.assertIn(thinking_summary["confidence_level"], ["low", "medium", "high"])
        self.assertEqual(snapshot["thinking_summary"]["workflow_label"], "新项目启动")
        self.assertEqual(snapshot["thinking_summary"]["thinking_mode"], "investigation_first")
        self.assertEqual(
            snapshot["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "群众路线", "持久战略"],
        )
        self.assertIn("目标完整性", snapshot["thinking_summary"]["major_contradiction"])
        self.assertIn("调查研究", snapshot["context_for_next_phase"]["summary"])
        self.assertIn("群众路线", snapshot["context_for_next_phase"]["summary"])

        progress_content = (Path(self.temp_dir) / "progress.md").read_text(encoding="utf-8")
        self.assertIn("## THINKING Summary", progress_content)
        self.assertIn("thinking_mode: investigation_first", progress_content)
        self.assertIn("thinking_methods: 调查研究 | 矛盾分析 | 群众路线 | 持久战略", progress_content)

    def test_thinking_to_planning_persists_handoff_contract(self):
        workflow_engine.initialize_workflow("从零开始设计一个新系统", workdir=self.temp_dir)
        workflow_engine.advance_workflow(
            "THINKING",
            workdir=self.temp_dir,
            progress=30,
            note="prepare thinking handoff",
        )
        result = workflow_engine.advance_workflow(
            "PLANNING",
            workdir=self.temp_dir,
            progress=40,
            note="consume thinking handoff",
        )

        self.assertEqual(result["phase"], "PLANNING")
        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        contract = state.metadata.get("thinking_handoff_contract", {})
        self.assertEqual(contract["selector_decision"], "investigation_first")
        self.assertNotIn(contract["selector_decision"], {"", "unset", "(未设置)"})
        orchestration = state.metadata.get("thinking_method_orchestration", {})
        self.assertEqual(orchestration["mode"], "investigation_first")
        self.assertEqual(orchestration["workflow_label"], "新项目启动")
        self.assertGreaterEqual(len(orchestration["sequence"]), 4)
        self.assertEqual(orchestration["sequence"][0]["method"], "调查研究")

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(
            snapshot["thinking_handoff_contract"]["selector_decision"],
            "investigation_first",
        )
        self.assertEqual(
            snapshot["context_for_next_phase"]["thinking_handoff_contract"]["selector_decision"],
            "investigation_first",
        )
        self.assertEqual(
            snapshot["thinking_method_orchestration"]["mode"],
            "investigation_first",
        )
        self.assertEqual(
            snapshot["context_for_next_phase"]["thinking_method_orchestration"]["mode"],
            "investigation_first",
        )
        self.assertIn(
            "事实优先",
            snapshot["context_for_next_phase"]["thinking_method_orchestration"]["planning_focus"],
        )

        tasks_path = next(Path(self.temp_dir).glob(".specs/*/tasks.md"))
        tasks_content = tasks_path.read_text(encoding="utf-8")
        self.assertIn("## Planning", tasks_content)
        self.assertIn("Fact Baseline and Planning Slice", tasks_content)
        self.assertIn("**Priority:** P0", tasks_content)

        planning_tasks, planning_source = frontier_scheduler.load_planning_tasks(self.temp_dir)
        self.assertEqual(planning_source, "tasks.md")
        planning_anchor = next(
            task for task in planning_tasks
            if task["title"] == "Fact Baseline and Planning Slice"
        )
        self.assertEqual(planning_anchor["priority"], "P0")
        self.assertEqual(planning_anchor["section"], "Planning")
        story_tasks = [task for task in planning_tasks if task["id"].startswith("US")]
        self.assertGreater(len(story_tasks), 0)
        self.assertTrue(
            any(planning_anchor["id"] in task.get("dependencies", []) for task in story_tasks),
            "expected at least one story task to depend on the orchestration anchor task",
        )

        artifacts = snapshot["artifact_registry"]
        matching = [
            artifact for artifact in artifacts
            if artifact.get("type") == "summary"
            and artifact.get("phase") == "THINKING"
            and isinstance(artifact.get("metadata"), dict)
            and artifact["metadata"].get("contract_name") == "thinking_handoff_contract"
            and artifact["metadata"].get("version") == "v1"
            and Path(artifact.get("path", "")).name == f"thinking_handoff_contract_{state.session_id}.json"
        ]
        self.assertEqual(len(matching), 1)
        orchestration_artifacts = [
            artifact for artifact in artifacts
            if artifact.get("type") == "summary"
            and artifact.get("phase") == "THINKING"
            and isinstance(artifact.get("metadata"), dict)
            and artifact["metadata"].get("orchestration_name") == "thinking_method_orchestration"
            and artifact["metadata"].get("version") == "v1"
            and Path(artifact.get("path", "")).name == f"thinking_method_orchestration_{state.session_id}.json"
        ]
        self.assertEqual(len(orchestration_artifacts), 1)

        workflow_engine.advance_workflow(
            "REVIEWING",
            workdir=self.temp_dir,
            progress=40,
            note="leave thinking phase",
        )
        progress_after_leave = (Path(self.temp_dir) / "progress.md").read_text(encoding="utf-8")
        self.assertNotIn("## THINKING Summary", progress_after_leave)

        unified_snapshot = unified_state.get_state_snapshot(self.temp_dir)
        self.assertEqual(unified_snapshot["thinking_summary"]["workflow_label"], "新项目启动")
        self.assertEqual(unified_snapshot["thinking_summary"]["thinking_mode"], "investigation_first")
        self.assertEqual(
            unified_snapshot["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "群众路线", "持久战略"],
        )
        self.assertIn("目标完整性", unified_snapshot["thinking_summary"]["major_contradiction"])
        self.assertIn("最小可验证", unified_snapshot["thinking_summary"]["local_attack_point"])
        self.assertIn("战略", unified_snapshot["thinking_summary"]["stage_judgment"])

        # Even if the sidecar is temporarily blank/placeholder, snapshots should
        # fall back to the current THINKING state instead of surfacing empties.
        update_thinking_summary(str(Path(self.temp_dir) / "SESSION-STATE.md"), {})
        snapshot_fallback = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot_fallback["thinking_summary"]["workflow_label"], "新项目启动")
        self.assertEqual(snapshot_fallback["thinking_summary"]["thinking_mode"], "investigation_first")
        self.assertEqual(
            snapshot_fallback["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "群众路线", "持久战略"],
        )
        self.assertIn("目标完整性", snapshot_fallback["thinking_summary"]["major_contradiction"])
        unified_fallback = unified_state.get_state_snapshot(self.temp_dir)
        self.assertEqual(unified_fallback["thinking_summary"]["workflow_label"], "新项目启动")
        self.assertEqual(unified_fallback["thinking_summary"]["thinking_mode"], "investigation_first")
        self.assertEqual(
            unified_fallback["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "群众路线", "持久战略"],
        )
        self.assertIn("目标完整性", unified_fallback["thinking_summary"]["major_contradiction"])

    def test_advance_workflow_updates_runtime_and_tracker(self):
        init_result = workflow_engine.initialize_workflow("修复这个bug", workdir=self.temp_dir)
        self.assertEqual(init_result["phase"], "DEBUGGING")

        result = workflow_engine.advance_workflow(
            "REVIEWING",
            workdir=self.temp_dir,
            progress=80,
            task_status="completed",
            note="ready for review",
        )

        self.assertEqual(result["phase"], "REVIEWING")
        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["current_phase"], "REVIEWING")
        self.assertEqual(snapshot["task"]["status"], "completed")
        self.assertEqual(snapshot["task"]["progress"], 80)
        # Quality gate now runs and may pass or fail based on actual project state
        # Gate failure is recorded but does not block phase transition to REVIEWING
        self.assertIn(snapshot["task"]["quality_gates_passed"], [True, False])

    def test_review_summary_falls_back_to_current_state_without_artifact(self):
        workflow_engine.initialize_workflow("修复这个bug", workdir=self.temp_dir)

        workflow_engine.advance_workflow(
            "REVIEWING",
            workdir=self.temp_dir,
            progress=90,
            task_status="in_progress",
            note="review fallback check",
        )

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        review_summary = snapshot["review_summary"]
        self.assertFalse(review_summary["review_found"])
        self.assertEqual(review_summary["review_source"], "state_fallback")
        self.assertEqual(review_summary["review_status"], "pending")
        self.assertEqual(review_summary["stage_1_status"], "pending")
        self.assertEqual(review_summary["stage_2_status"], "pending")
        self.assertTrue(review_summary["degraded_mode"])
        self.assertGreaterEqual(review_summary["files_reviewed"], 0)
        self.assertEqual(review_summary["contract_alignment"], "state_fallback")
        self.assertEqual(review_summary["contract_files_count"], 0)
        self.assertEqual(review_summary["reviewed_targets_count"], review_summary["files_reviewed"])
        self.assertEqual(review_summary["matched_contract_files_count"], 0)

    def test_planning_phase_context_prefers_canonical_tasks_and_contract(self):
        result = workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "PLANNING")

        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        context = workflow_engine._build_phase_context("PLANNING", self.temp_dir, state.session_id)

        canonical_tasks = next(Path(self.temp_dir).glob(".specs/*/tasks.md"))
        contract_path = Path(self.temp_dir) / ".contract.json"
        self.assertIn(str(canonical_tasks), context["files_to_read"])
        self.assertIn(str(contract_path), context["files_to_read"])
        self.assertIn("Canonical task chain available", context["summary"])

    def test_review_exit_uses_contract_owned_files_without_plan_path_leak(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        state = unified_state.transition_phase(state, "REVIEWING", reason="test review exit")
        unified_state.save_state(self.temp_dir, state)

        src_dir = Path(self.temp_dir) / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        auth_file = src_dir / "auth.py"
        auth_file.write_text("def login():\n    return True\n", encoding="utf-8")

        contract_path = Path(self.temp_dir) / ".contract.json"
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        contract["owned_files"] = ["src/auth.py"]
        contract["impact_files"] = ["src/auth.py"]
        contract["acceptance_criteria"] = ["login works"]
        contract["rollback_note"] = "Revert src/auth.py"
        contract["status"] = "review"
        contract_path.write_text(json.dumps(contract, ensure_ascii=False, indent=2), encoding="utf-8")

        result = workflow_engine.advance_workflow("EXECUTING", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "EXECUTING")

        review_content = (Path(self.temp_dir) / ".reviews" / "review" / "review_latest.md").read_text(encoding="utf-8")
        self.assertIn("reviewed against contract_json", review_content)
        self.assertIn("Contract alignment: contract_targeted", review_content)
        self.assertIn("src/auth.py", review_content)

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["review_summary"]["contract_alignment"], "contract_targeted")
        self.assertEqual(snapshot["review_summary"]["contract_files_count"], 2)
        self.assertEqual(snapshot["review_summary"]["reviewed_targets_count"], 1)
        self.assertEqual(snapshot["review_summary"]["matched_contract_files_count"], 1)

    def test_illegal_transition_is_rejected(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)

        with self.assertRaises(ValueError):
            workflow_engine.advance_workflow("DEBUGGING", workdir=self.temp_dir)

    def test_snapshot_reports_recommended_next_phases(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertTrue(snapshot["valid"])
        self.assertIn("EXECUTING", snapshot["recommended_next_phases"])

    def test_validate_runtime_state_detects_invalid_phase(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        state_path = Path(self.temp_dir) / ".workflow_state.json"
        data = json.loads(state_path.read_text(encoding="utf-8"))
        data["phase"]["current"] = "NOT_A_PHASE"
        state_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        is_valid, errors = unified_state.validate_workflow_state(self.temp_dir)
        self.assertFalse(is_valid)
        self.assertTrue(any("NOT_A_PHASE" in e for e in errors))

    def test_validate_runtime_state_detects_sidecar_drift(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        session_path = Path(self.temp_dir) / "SESSION-STATE.md"
        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)

        # Introduce a sidecar drift without touching canonical state.
        from memory_ops import update_runtime_profile  # noqa: E402

        update_runtime_profile(
            str(session_path),
            skill_policy="conditional_enable",
            use_skill=True,
            skill_activation_level=25,
            tokens_expected=512,
            reference_selectors=["parallel"],
            profile_source="manual-drift",
            complexity="S",
            complexity_confidence=0.1,
        )

        is_valid, errors = unified_state.validate_workflow_state(self.temp_dir)
        self.assertFalse(is_valid)
        self.assertTrue(any("runtime_profile" in e for e in errors))
        self.assertTrue(any("skill_policy" in e for e in errors))

    def test_parse_task_plan_and_recommend_next_tasks(self):
        plan_path = Path(self.temp_dir) / "task_plan.md"
        plan_path.write_text(
            """# Task Plan: Demo

## Task Breakdown

### P1
- [ ] TASK-002: 次要任务
  - status: backlog
  - verification: pytest

### P0
- [ ] TASK-001: 核心任务
  - status: backlog
  - verification: pytest

- [x] TASK-003: 已完成任务
  - status: done
  - verification: pytest
""",
            encoding="utf-8",
        )

        tasks = workflow_engine.parse_task_plan(self.temp_dir)
        next_tasks = workflow_engine.next_plan_tasks(self.temp_dir)

        self.assertEqual(len(tasks), 3)
        self.assertEqual(next_tasks[0]["id"], "TASK-001")
        self.assertEqual(next_tasks[1]["id"], "TASK-002")

    def test_canonical_tasks_md_takes_precedence_over_legacy_task_plan(self):
        specs_dir = Path(self.temp_dir) / ".specs" / "feature-a"
        specs_dir.mkdir(parents=True, exist_ok=True)
        (specs_dir / "tasks.md").write_text(
"""## Setup

- [ ] **US1-1:** Canonical setup [P]
  - **Files:** `src/canonical.py`
  - **Verification:** `pytest tests/test_canonical.py -v`
""",
            encoding="utf-8",
        )

        legacy_plan = Path(self.temp_dir) / "task_plan.md"
        legacy_plan.write_text(
            """# Task Plan: Legacy

### P0
- [ ] TASK-LEGACY-1: Legacy task
  - status: backlog
  - verification: pytest
""",
            encoding="utf-8",
        )

        tasks = workflow_engine.parse_tasks_md(self.temp_dir)
        next_tasks = workflow_engine.next_plan_tasks(self.temp_dir)
        frontier = workflow_engine.compute_frontier(self.temp_dir)
        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)

        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["id"], "US1-1")
        self.assertEqual(next_tasks[0]["id"], "US1-1")
        self.assertEqual(frontier["executable_frontier"][0]["id"], "US1-1")
        self.assertEqual(snapshot["plan_source"], "tasks.md")

    def test_update_task_status_updates_canonical_tasks_md(self):
        specs_dir = Path(self.temp_dir) / ".specs" / "feature-b"
        specs_dir.mkdir(parents=True, exist_ok=True)
        tasks_path = specs_dir / "tasks.md"
        tasks_path.write_text(
            """# Tasks

## User Story 1

- [ ] **US1-1:** Implement canonical flow [P]
  - **Files:** `src/canonical.py`
  - **Verification:** `pytest tests/test_canonical.py -v`
""",
            encoding="utf-8",
        )

        result = workflow_engine.update_task_status_in_plan(self.temp_dir, "US1-1", "completed")

        self.assertTrue(result["success"])
        self.assertEqual(result["source"], "tasks.md")
        updated = tasks_path.read_text(encoding="utf-8")
        self.assertIn("**Status:** completed", updated)
        next_tasks = workflow_engine.next_plan_tasks(self.temp_dir)
        self.assertEqual(next_tasks, [])

    def test_snapshot_includes_plan_tasks(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        plan_path = Path(self.temp_dir) / "task_plan.md"
        plan_path.write_text(
            """# Task Plan: Demo

## Task Breakdown

### P0
- [ ] TASK-001: 核心任务
  - status: backlog
""",
            encoding="utf-8",
        )

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["plan_source"], "tasks.md")
        self.assertEqual(snapshot["planning_summary"]["planning_mode"], "canonical")
        self.assertEqual(snapshot["next_plan_tasks"][0]["id"], "US1-1")

    def test_snapshot_uses_lightweight_planning_mode_without_canonical_plan(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        specs_dir = Path(self.temp_dir) / ".specs"
        if specs_dir.exists():
            import shutil

            shutil.rmtree(specs_dir)

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["planning_summary"]["plan_source"], "none")
        self.assertEqual(snapshot["planning_summary"]["planning_mode"], "lightweight")

    def test_snapshot_includes_context_for_next_phase_memory_hints(self):
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        memory_md = Path(self.temp_dir) / "MEMORY.md"
        memory_longterm.record_reflection_experience(
            task="帮我制定一个开发计划",
            trigger="PLANNING::plan",
            mistake="Skipped validation of acceptance criteria",
            fix="Add explicit acceptance criteria and verification methods",
            signal="planning_gap",
            filepath=str(memory_md),
            index_file=str(Path(self.temp_dir) / ".memory_index.jsonl"),
            confidence=0.8,
            scope="project",
            tags=["planning", "contract"],
        )

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        context = snapshot["context_for_next_phase"]
        self.assertIn("memory_hints", context)
        self.assertGreater(len(context["memory_hints"]), 0)
        self.assertIn("memory_query", context)
        self.assertIn("memory_intent", context)

    def test_research_findings_are_written_to_dedicated_directory(self):
        workflow_engine.initialize_workflow("帮我搜索最佳实践", workdir=self.temp_dir)
        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        session_id = state.session_id or "unknown"

        fake_response = search_adapter.SearchResponse(
            query="帮我搜索最佳实践",
            results=[
                search_adapter.SearchResult(
                    title="Example Best Practice",
                    url="https://example.com/best-practice",
                    snippet="Use clear contracts and structured memory boundaries.",
                    source="web",
                )
            ],
            total_results=1,
            search_engine="duckduckgo",
            metadata={"degraded_mode": True, "degraded_reason": "test stub"},
        )

        original_search = workflow_engine.search_adapter.search
        workflow_engine.search_adapter.search = lambda query, num_results=5: fake_response
        try:
            workflow_engine.advance_workflow("THINKING", workdir=self.temp_dir)
        finally:
            workflow_engine.search_adapter.search = original_search

        findings_dir = Path(self.temp_dir) / ".research" / "findings"
        session_file = findings_dir / f"findings_{session_id}.md"
        latest_file = findings_dir / "findings_latest.md"

        self.assertTrue(findings_dir.exists())
        self.assertTrue(session_file.exists())
        self.assertTrue(latest_file.exists())
        self.assertFalse(list(Path(self.temp_dir).glob("findings_*.md")))

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        research_summary = snapshot["research_summary"]
        self.assertTrue(research_summary["research_found"])
        self.assertEqual(research_summary["research_source"], "findings_session")
        self.assertEqual(research_summary["search_engine"], "duckduckgo")
        self.assertEqual(research_summary["sources_count"], 1)
        self.assertTrue(research_summary["used_real_search"])
        self.assertEqual(research_summary["evidence_status"], "verified")
        self.assertEqual(research_summary["evidence_tier"], "secondary_verified")
        self.assertAlmostEqual(research_summary["source_confidence"], 0.75)
        self.assertIn("search_results", research_summary["source_types"])
        self.assertEqual(research_summary["coverage_scope"], "normal")
        self.assertEqual(research_summary["freshness"], "current")
        self.assertFalse(research_summary["assumptions_logged"])
        self.assertEqual(
            snapshot["context_for_next_phase"]["research_summary"]["research_source"],
            "findings_session",
        )

    def test_research_summary_detects_assumption_log_in_findings(self):
        findings_dir = Path(self.temp_dir) / ".research" / "findings"
        findings_dir.mkdir(parents=True, exist_ok=True)
        findings_path = findings_dir / "findings_latest.md"
        findings_path.write_text(
            "# 研究发现\n\n"
            "## 假设清单\n"
            "- 已确认事实：A\n"
            "- 待验证假设：B\n",
            encoding="utf-8",
        )

        summary = unified_state.get_research_summary(self.temp_dir)
        self.assertTrue(summary["assumptions_logged"])

    def test_research_no_results_generates_explicit_degraded_report(self):
        workflow_engine.initialize_workflow("帮我搜索最佳实践", workdir=self.temp_dir)
        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        session_id = state.session_id or "unknown"

        empty_response = search_adapter.SearchResponse(
            query="帮我搜索最佳实践",
            results=[],
            total_results=0,
            search_engine="duckduckgo",
            error="Search unavailable",
            metadata={"degraded_mode": True, "degraded_reason": "test stub empty"},
        )

        original_search = workflow_engine.search_adapter.search
        workflow_engine.search_adapter.search = lambda query, num_results=5: empty_response
        try:
            workflow_engine.advance_workflow("THINKING", workdir=self.temp_dir)
        finally:
            workflow_engine.search_adapter.search = original_search

        findings_dir = Path(self.temp_dir) / ".research" / "findings"
        session_file = findings_dir / f"findings_{session_id}.md"
        content = session_file.read_text(encoding="utf-8")

        self.assertIn("No verifiable external sources", content)
        self.assertIn("degraded", content.lower())
        self.assertGreater(len(content.strip()), 100)

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        research_summary = snapshot["research_summary"]
        self.assertTrue(research_summary["research_found"])
        self.assertEqual(research_summary["research_source"], "findings_session")
        self.assertEqual(research_summary["sources_count"], 0)
        self.assertFalse(research_summary["used_real_search"])
        self.assertTrue(research_summary["degraded_mode"])
        self.assertEqual(research_summary["evidence_status"], "degraded")
        self.assertEqual(research_summary["evidence_tier"], "degraded")
        self.assertAlmostEqual(research_summary["source_confidence"], 0.25)
        self.assertEqual(research_summary["coverage_scope"], "narrow")
        self.assertEqual(research_summary["freshness"], "stale")
        self.assertEqual(
            snapshot["context_for_next_phase"]["research_summary"]["evidence_status"],
            "degraded",
        )


class TestQualityGateCompletionBlock(unittest.TestCase):
    """Regression tests for quality gate COMPLETE blocking - P0 hardening."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        refs = Path(self.temp_dir) / "references" / "templates"
        refs.mkdir(parents=True, exist_ok=True)
        (refs / "task_plan.md").write_text(
            "# Task Plan: {{TASK_NAME}}\n\n> Created at: {{CREATED_AT}}\n",
            encoding="utf-8",
        )
        # Create dummy Python file so quality gate can pass
        src_dir = Path(self.temp_dir) / "src"
        src_dir.mkdir(exist_ok=True)
        (src_dir / "main.py").write_text("def main(): pass\n", encoding="utf-8")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _setup_code_task_with_gate(
        self,
        gate_value,
        with_review: bool = False,
        review_files_reviewed: int = 1,
        include_karpathy_lens: bool = True,
    ):
        """Set up a workflow with a code task that has explicit gate value."""
        # Init with EXECUTING (code task)
        workflow_engine.initialize_workflow("帮我实现这个功能", workdir=self.temp_dir)
        # Manually add EXECUTING to phase history to mark as code task
        state_path = Path(self.temp_dir) / ".workflow_state.json"
        state_data = json.loads(state_path.read_text(encoding="utf-8"))
        state_data["phase"]["history"].append({
            "phase": "EXECUTING",
            "entered_at": "2026-04-01T00:00:00",
            "exited_at": "2026-04-01T00:00:01",
            "reason": "test",
            "actions": [],
            "decisions": [],
            "file_changes": [],
            "error": None,
        })
        state_path.write_text(json.dumps(state_data, ensure_ascii=False, indent=2), encoding="utf-8")
        # Set quality_gates_passed in tracker
        tracker_path = Path(self.temp_dir) / ".task_tracker.json"
        tracker_data = json.loads(tracker_path.read_text(encoding="utf-8"))
        if tracker_data["tasks"]:
            tracker_data["tasks"][0]["quality_gates_passed"] = gate_value
            tracker_path.write_text(json.dumps(tracker_data, ensure_ascii=False, indent=2), encoding="utf-8")

        if with_review:
            review_dir = Path(self.temp_dir) / ".reviews" / "review"
            review_dir.mkdir(parents=True, exist_ok=True)
            review_content = """# Code Review: Test task

## Stage 1: Spec Compliance
- Contract/owned_files alignment: reviewed against contract_json
- Acceptance coverage: checked via task contract and target files
- Scope completeness: target files count = 1

## Contract Coverage
- Contract alignment: contract_targeted
- Contract files count: 1
- Reviewed targets count: 1
- Matched contract files: 1

## Files Reviewed
**Files Reviewed**: {files_reviewed} code files

## Stage 2: Code Quality
- Correctness: reviewed
- Security: reviewed
- Performance: reviewed
- Maintainability: reviewed

## Verdict
- Status: REVIEWED
""".format(files_reviewed=review_files_reviewed)
            if include_karpathy_lens:
                review_content += """

## Karpathy Review Lens
- 该实现是否过度设计: 否
- 是否存在越界修改: 否
- 是否有更小且同样满足需求的实现路径: 无
- 当前验证是否足以支撑“可交付”结论: 是
"""
            (review_dir / "review_latest.md").write_text(review_content, encoding="utf-8")
            (review_dir / "review_test.md").write_text(review_content, encoding="utf-8")

    def test_complete_blocks_when_quality_gate_none(self):
        """complete_workflow must block when quality_gates_passed=None for code tasks."""
        self._setup_code_task_with_gate(None)
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.complete_workflow(workdir=self.temp_dir, final_state="completed")
        self.assertIn("quality gate not passed", str(ctx.exception))

    def test_complete_blocks_when_quality_gate_false(self):
        """complete_workflow must block when quality_gates_passed=False for code tasks."""
        self._setup_code_task_with_gate(False)
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.complete_workflow(workdir=self.temp_dir, final_state="completed")
        self.assertIn("quality gate not passed", str(ctx.exception))

    def test_complete_allows_when_quality_gate_true(self):
        """complete_workflow must allow when quality_gates_passed=True for code tasks."""
        self._setup_code_task_with_gate(True, with_review=True, review_files_reviewed=1)
        result = workflow_engine.complete_workflow(workdir=self.temp_dir, final_state="completed")
        self.assertEqual(result["final_state"], "completed")

    def test_complete_blocks_when_review_is_template_or_empty(self):
        """complete_workflow must block when review exists but no files were analyzed."""
        self._setup_code_task_with_gate(True, with_review=True, review_files_reviewed=0)
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.complete_workflow(workdir=self.temp_dir, final_state="completed")
        self.assertIn("review did not analyze any files", str(ctx.exception))

    def test_complete_blocks_when_review_missing(self):
        """complete_workflow must block when the review artifact is missing."""
        self._setup_code_task_with_gate(True, with_review=False)
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.complete_workflow(workdir=self.temp_dir, final_state="completed")
        self.assertIn("review artifact not found", str(ctx.exception))

    def test_complete_blocks_when_review_missing_karpathy_lens(self):
        """complete_workflow must block when review lacks Karpathy Review Lens."""
        self._setup_code_task_with_gate(True, with_review=True, include_karpathy_lens=False)
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.complete_workflow(workdir=self.temp_dir, final_state="completed")
        self.assertIn("review karpathy lens missing", str(ctx.exception))

    def test_advance_to_complete_blocks_when_quality_gate_none(self):
        """advance(phase=COMPLETE) must block when quality_gates_passed=None for code tasks."""
        self._setup_code_task_with_gate(None)
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.advance_workflow(workdir=self.temp_dir, phase="COMPLETE")
        self.assertIn("quality gate not passed", str(ctx.exception))

    def test_advance_to_complete_blocks_when_quality_gate_false(self):
        """advance(phase=COMPLETE) must block when quality_gates_passed=False for code tasks."""
        self._setup_code_task_with_gate(False)
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.advance_workflow(workdir=self.temp_dir, phase="COMPLETE")
        self.assertIn("quality gate not passed", str(ctx.exception))

    def test_complete_blocks_when_task_id_missing(self):
        """complete_workflow must block when task_id is None for code tasks (bypass prevention)."""
        # Init with EXECUTING (code task)
        workflow_engine.initialize_workflow("帮我实现这个功能", workdir=self.temp_dir)
        # Manually add EXECUTING to phase history to mark as code task
        state_path = Path(self.temp_dir) / ".workflow_state.json"
        state_data = json.loads(state_path.read_text(encoding="utf-8"))
        state_data["phase"]["history"].append({
            "phase": "EXECUTING",
            "entered_at": "2026-04-01T00:00:00",
            "exited_at": "2026-04-01T00:00:01",
            "reason": "test",
            "actions": [],
            "decisions": [],
            "file_changes": [],
            "error": None,
        })
        # Set task_id to None to simulate the bypass scenario
        state_data["task"]["task_id"] = None
        state_path.write_text(json.dumps(state_data, ensure_ascii=False, indent=2), encoding="utf-8")

        with self.assertRaises(ValueError) as ctx:
            workflow_engine.complete_workflow(workdir=self.temp_dir, final_state="completed")
        self.assertIn("task has no task_id", str(ctx.exception))
        self.assertIn("Cannot verify quality gate was run", str(ctx.exception))


class TestNewPhases(unittest.TestCase):
    """Tests for newly added phases: REFINING, EXPLORING, OFFICE_HOURS, SUBAGENT."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_refining_phase_transition(self):
        """Test REFINING phase is reachable and transitions correctly."""
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        # PLANNING -> REFINING is valid
        result = workflow_engine.advance_workflow("REFINING", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "REFINING")

        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "REFINING")

    def test_exploring_phase_transition(self):
        """Test EXPLORING phase is reachable and transitions correctly."""
        workflow_engine.initialize_workflow("深层探索", workdir=self.temp_dir)
        # Should route to EXPLORING automatically
        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "EXPLORING")

    def test_office_hours_phase_transition(self):
        """Test OFFICE_HOURS phase is reachable and transitions correctly."""
        workflow_engine.initialize_workflow("产品咨询", workdir=self.temp_dir)
        # Should route to OFFICE_HOURS automatically
        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "OFFICE_HOURS")

    def test_subagent_phase_transition(self):
        """Test SUBAGENT phase is reachable and transitions to COMPLETE."""
        workflow_engine.initialize_workflow("给我结果就行", workdir=self.temp_dir)
        # Should route to SUBAGENT automatically
        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "SUBAGENT")

        # SUBAGENT -> COMPLETE is valid
        result = workflow_engine.advance_workflow("COMPLETE", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "COMPLETE")

    def test_refining_to_executing_transition(self):
        """Test REFINING can transition to EXECUTING."""
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        workflow_engine.advance_workflow("REFINING", workdir=self.temp_dir)
        result = workflow_engine.advance_workflow("EXECUTING", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "EXECUTING")

    def test_exploring_to_planning_transition(self):
        """Test EXPLORING can transition to PLANNING."""
        workflow_engine.initialize_workflow("深层探索", workdir=self.temp_dir)
        # Already in EXPLORING from routing
        result = workflow_engine.advance_workflow("PLANNING", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "PLANNING")

    def test_office_hours_to_planning_transition(self):
        """Test OFFICE_HOURS can transition to PLANNING."""
        workflow_engine.initialize_workflow("产品想法", workdir=self.temp_dir)
        # Already in OFFICE_HOURS from routing
        result = workflow_engine.advance_workflow("PLANNING", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "PLANNING")

    def test_analyzing_phase_transition(self):
        """Test ANALYZING phase is reachable and transitions correctly."""
        workflow_engine.initialize_workflow("分析需求", workdir=self.temp_dir)
        # Should route to ANALYZING automatically
        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "ANALYZING")

    def test_planning_to_analyzing_transition(self):
        """Test PLANNING can transition to ANALYZING."""
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        result = workflow_engine.advance_workflow("ANALYZING", workdir=self.temp_dir)
        self.assertEqual(result["phase"], "ANALYZING")

    def test_analyzing_to_executing_requires_analyze_gate(self):
        """Test ANALYZING -> EXECUTING requires passing analyze gate."""
        workflow_engine.initialize_workflow("分析需求", workdir=self.temp_dir)
        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "ANALYZING")

        # Without spec files, analyze gate should fail
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.advance_workflow("EXECUTING", workdir=self.temp_dir)
        self.assertIn("analyze gate failed", str(ctx.exception))

    def test_analyze_gate_blocks_planning_to_executing(self):
        """Test PLANNING -> EXECUTING is blocked without analyze gate."""
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        state = unified_state.load_state(self.temp_dir)
        self.assertEqual(state.phase.get("current"), "PLANNING")

        # Without going through ANALYZING, going directly to EXECUTING should still check gate
        with self.assertRaises(ValueError) as ctx:
            workflow_engine.advance_workflow("EXECUTING", workdir=self.temp_dir)
        self.assertIn("analyze gate failed", str(ctx.exception))

    def test_execution_contract_gate_blocks_placeholder_contract_fields(self):
        """Test PLANNING -> EXECUTING is blocked when contract fields are still placeholders."""
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        state_path = Path(self.temp_dir) / ".workflow_state.json"
        state_data = json.loads(state_path.read_text(encoding="utf-8"))
        state_data["trigger_type"] = "FULL_WORKFLOW"
        state_data["metadata"]["complexity"] = "M"
        state_data["metadata"]["complexity_confidence"] = 0.95
        state_path.write_text(json.dumps(state_data, ensure_ascii=False, indent=2), encoding="utf-8")

        specs_root = Path(self.temp_dir) / ".specs"
        feature_dirs = sorted(specs_root.glob("*/"), key=lambda p: p.stat().st_mtime, reverse=True)
        self.assertTrue(feature_dirs, "Expected init to create at least one feature directory")
        feature_dir = feature_dirs[0]
        spec_file = feature_dir / "spec.md"
        spec_file.write_text(
            "# Spec: Execution Contract Gate\n\n"
            + "x" * 320
            + "\n\n## User Stories\n\n"
            + "### Story 1: Gate\n"
            + "## Success Criteria\n"
            + "- [ ] **SC-1:** Measurable outcome\n"
            + "## Constraints\n"
            + "- **Tech Stack:** Python 3.11+\n",
            encoding="utf-8",
        )
        tasks_file = feature_dir / "tasks.md"
        tasks_file.write_text(
            "# Tasks\n\n"
            + "Generated-By: agentic-workflow\n"
            + "Session: test-session\n"
            + "Source-Spec: .specs/execution_contract_gate/spec.md\n"
            + "Timestamp: 2026-04-11T00:00:00\n\n"
            + "- [ ] **TASK-US1-1:** Gate Task\n"
            + "  **Files:** src/main.py\n"
            + "  **Verification:** pytest tests/test_workflow_engine.py -q\n",
            encoding="utf-8",
        )
        contract_file = Path(self.temp_dir) / ".contract.json"
        contract_file.write_text(
            json.dumps({
                "version": "1.1",
                "task": "帮我制定一个开发计划",
                "description": "帮我制定一个开发计划",
                "created": "2026-04-11T00:00:00",
                "goals": ["Deliver the requested task"],
                "goal_status": {},
                "verification_methods": ["pytest tests/test_workflow_engine.py -q"],
                "verification_results": {},
                "owned_files": ["src/main.py"],
                "acceptance_criteria": ["to be filled"],
                "impact_files": ["unset"],
                "dependencies": [],
                "rollback_note": "to be filled",
                "review_evidence": None,
                "failure_threshold": {"hard_failure": [], "soft_failure": [], "retry_strategy": "max_3_retries"},
                "status": "active",
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError) as ctx:
            workflow_engine.advance_workflow("EXECUTING", workdir=self.temp_dir)
        self.assertIn("execution contract gate failed", str(ctx.exception))
        self.assertIn("acceptance_criteria", str(ctx.exception))

    def test_handle_workflow_failure_records_reflection_memory(self):
        """Failure handling should persist a reflection artifact and long-term memory entry."""
        workflow_engine.initialize_workflow("修复这个bug", workdir=self.temp_dir)

        result = workflow_engine.handle_workflow_failure(
            self.temp_dir,
            error="AssertionError: email not found",
            strategy="retry",
            max_retries=3,
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["reflection_recorded"])

        reflection_path = Path(result["reflection_path"])
        self.assertTrue(reflection_path.exists())

        memory_md = Path(self.temp_dir) / "MEMORY.md"
        memory_index = Path(self.temp_dir) / ".memory_index.jsonl"
        self.assertTrue(memory_md.exists())
        self.assertTrue(memory_index.exists())

        memory_content = memory_md.read_text(encoding="utf-8")
        self.assertIn("Task:", memory_content)
        self.assertIn("Fix:", memory_content)

    def test_handle_workflow_failure_escalates_skill_activation_audit(self):
        """Failure handling should persist an auditable skill activation escalation."""
        workflow_engine.initialize_workflow("用TDD方式实现一个栈", workdir=self.temp_dir)

        result = workflow_engine.handle_workflow_failure(
            self.temp_dir,
            error="quality gate failed: pytest tests/test_stack.py",
            strategy="retry",
            max_retries=3,
        )

        self.assertTrue(result["success"])

        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        self.assertEqual(state.metadata["runtime_profile"]["skill_activation_level"], 100)
        self.assertTrue(
            any(
                decision.decision == "Escalate skill activation"
                and decision.metadata.get("escalated_activation_level") == 100
                and decision.metadata.get("escalation_reason") == "high_signal_failure:quality_gate_failed"
                for decision in state.decisions
            )
        )

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["failure_event_summary"]["escalation_event_count"], 1)
        self.assertEqual(
            snapshot["failure_event_summary"]["latest_escalation_event"]["escalated_activation_level"],
            100,
        )
        self.assertEqual(snapshot["runtime_profile_summary"]["complexity"], "M")
        self.assertEqual(snapshot["debug_summary"]["debug_source"], "retry")
        unified_snapshot = unified_state.get_state_snapshot(self.temp_dir)
        self.assertEqual(unified_snapshot["failure_event_summary"]["escalation_event_count"], 1)
        self.assertEqual(unified_snapshot["debug_summary"]["debug_source"], "retry")

    def test_handle_workflow_failure_does_not_escalate_on_generic_unknown_error(self):
        """Generic recoverable failures should not automatically increase activation."""
        workflow_engine.initialize_workflow("用TDD方式实现一个栈", workdir=self.temp_dir)

        result = workflow_engine.handle_workflow_failure(
            self.temp_dir,
            error="transient network timeout",
            strategy="retry",
            max_retries=3,
        )

        self.assertTrue(result["success"])

        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        self.assertEqual(state.metadata["runtime_profile"]["skill_activation_level"], 75)
        self.assertFalse(
            any(
                decision.decision == "Escalate skill activation"
                for decision in state.decisions
            )
        )

        snapshot = workflow_engine.get_workflow_snapshot(self.temp_dir)
        self.assertEqual(snapshot["failure_event_summary"]["failure_event_count"], 1)
        self.assertEqual(snapshot["failure_event_summary"]["escalation_event_count"], 0)
        self.assertEqual(snapshot["failure_event_summary"]["error_types"], ["unknown"])
        self.assertEqual(snapshot["runtime_profile_summary"]["complexity"], "M")

    def test_resume_workflow_surfaces_runtime_and_failure_summaries(self):
        """Resuming should expose runtime profile and failure summaries in the result."""
        init_result = workflow_engine.initialize_workflow("用TDD方式实现一个栈", workdir=self.temp_dir)
        workflow_engine.handle_workflow_failure(
            self.temp_dir,
            error="quality gate failed: pytest tests/test_stack.py",
            strategy="retry",
            max_retries=3,
        )
        update_planning_summary(
            str(Path(self.temp_dir) / "SESSION-STATE.md"),
            {
                "plan_source": "tasks.md",
                "planning_mode": "canonical",
                "plan_task_count": 2,
                "completed_task_count": 1,
                "in_progress_task_count": 1,
                "blocked_task_count": 0,
                "backlog_task_count": 0,
                "ready_task_count": 1,
                "parallel_candidate_group_count": 1,
                "parallel_ready_task_count": 1,
                "conflict_group_count": 0,
                "next_task_ids": ["TASK-001"],
                "worktree_recommended": True,
                "worktree_reason": "multi-step plan detected",
                "plan_digest": "tasks.md: 2 task(s), 1 done, 1 in progress, 0 blocked, 1 ready; next=TASK-001; worktree=yes",
            },
        )
        update_thinking_summary(
            str(Path(self.temp_dir) / "SESSION-STATE.md"),
            {
                "workflow_label": "复杂问题攻坚",
                "workflow": "workflow_2_complex_problem",
                "major_contradiction": "目标完整性 vs 交付节奏",
                "stage_judgment": "战略相持",
                "local_attack_point": "最小可验证切口",
                "recommendation": "先做事实收集",
                "memory_hints_count": 1,
            },
        )
        update_review_summary(
            str(Path(self.temp_dir) / "SESSION-STATE.md"),
            {
                "review_found": True,
                "review_source": "review_latest",
                "review_status": "reviewed",
                "stage_1_status": "reviewed",
                "stage_2_status": "reviewed",
                "risk_level": "low",
                "verdict": "approved",
                "degraded_mode": False,
                "files_reviewed": 2,
            },
        )

        result = workflow_engine.resume_workflow(self.temp_dir, init_result["session_id"])

        self.assertTrue(result["success"])
        self.assertEqual(result["runtime_profile_summary"]["complexity"], "M")
        self.assertEqual(result["runtime_profile_summary"]["skill_activation_level"], 100)
        self.assertEqual(result["failure_event_summary"]["escalation_event_count"], 1)
        self.assertEqual(result["failure_event_summary"]["latest_escalation_event"]["escalated_activation_level"], 100)
        self.assertEqual(result["resume_summary"]["resume_from"], "EXECUTING")
        self.assertEqual(result["resume_summary"]["next_phase"], "REVIEWING")
        self.assertEqual(result["resume_summary"]["planning_summary"]["plan_source"], "tasks.md")
        self.assertEqual(result["resume_summary"]["planning_summary"]["planning_mode"], "canonical")
        self.assertEqual(result["review_summary"]["review_source"], "review_latest")
        self.assertEqual(result["review_summary"]["contract_alignment"], "(未设置)")
        self.assertEqual(result["review_summary"]["contract_files_count"], 0)
        self.assertEqual(result["review_summary"]["reviewed_targets_count"], 0)
        self.assertEqual(result["review_summary"]["matched_contract_files_count"], 0)
        self.assertEqual(result["thinking_summary"]["workflow_label"], "复杂问题攻坚")
        self.assertEqual(result["thinking_summary"]["thinking_mode"], "contradiction_analysis")
        self.assertEqual(
            result["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "集中力量", "实践认知", "批评自我批评"],
        )
        self.assertIn("目标完整性", result["thinking_summary"]["major_contradiction"])
        self.assertIn("sources:0", result["thinking_summary"]["research_inputs"])
        self.assertIsInstance(result["thinking_summary"]["reasoning_trace_id"], str)
        self.assertEqual(len(result["thinking_summary"]["reasoning_trace_id"]), 12)

        state = unified_state.load_state(self.temp_dir)
        self.assertIsNotNone(state)
        self.assertTrue(
            any(
                decision.decision == "Resumed from " + init_result["session_id"]
                for decision in state.decisions
            )
        )

        session_state = (Path(self.temp_dir) / "SESSION-STATE.md").read_text(encoding="utf-8")
        self.assertIn("## 恢复摘要", session_state)
        self.assertIn("original_session_id", session_state)
        self.assertIn("resume_from", session_state)
        self.assertIn("next_phase", session_state)
        self.assertIn("planning_planning_mode", session_state)
        self.assertIn("failure_event_count", session_state)
        self.assertIn("review_source", session_state)
        self.assertIn("thinking_workflow_label", session_state)

        resumed_trajectory = load_trajectory(self.temp_dir, result["new_session_id"])
        self.assertIsNotNone(resumed_trajectory)
        assert resumed_trajectory is not None
        self.assertEqual(resumed_trajectory["resume_summary"]["resume_from"], "EXECUTING")
        self.assertEqual(resumed_trajectory["resume_summary"]["next_phase"], "REVIEWING")
        self.assertEqual(resumed_trajectory["resume_summary"]["planning_summary"]["plan_source"], "tasks.md")
        self.assertEqual(resumed_trajectory["resume_summary"]["planning_summary"]["planning_mode"], "canonical")
        self.assertEqual(resumed_trajectory["resume_summary"]["review_summary"]["review_source"], "review_latest")
        self.assertEqual(resumed_trajectory["resume_summary"]["thinking_summary"]["workflow_label"], "复杂问题攻坚")
        self.assertEqual(resumed_trajectory["resume_summary"]["thinking_summary"]["thinking_mode"], "contradiction_analysis")
        self.assertEqual(
            resumed_trajectory["resume_summary"]["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "集中力量", "实践认知", "批评自我批评"],
        )
        self.assertEqual(resumed_trajectory["runtime_profile"]["skill_activation_level"], 100)

    def test_resume_workflow_falls_back_when_thinking_sidecar_is_placeholder(self):
        """Thinking summary should fall back to live state when sidecar is placeholder."""
        init_result = workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)
        update_thinking_summary(
            str(Path(self.temp_dir) / "SESSION-STATE.md"),
            {},
        )

        result = workflow_engine.resume_workflow(self.temp_dir, init_result["session_id"])

        self.assertTrue(result["success"])
        self.assertEqual(result["thinking_summary"]["workflow_label"], "复杂问题攻坚")
        self.assertEqual(result["thinking_summary"]["thinking_mode"], "contradiction_analysis")
        self.assertEqual(
            result["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "集中力量", "实践认知", "批评自我批评"],
        )
        self.assertEqual(result["thinking_summary"]["major_contradiction"], "事实 vs 假设")
        self.assertEqual(result["thinking_summary"]["stage_judgment"], "战术速决")
        self.assertIn("sources:0", result["thinking_summary"]["research_inputs"])
        self.assertIsInstance(result["thinking_summary"]["reasoning_trace_id"], str)
        self.assertEqual(len(result["thinking_summary"]["reasoning_trace_id"]), 12)

        resumed_trajectory = load_trajectory(self.temp_dir, result["new_session_id"])
        self.assertIsNotNone(resumed_trajectory)
        assert resumed_trajectory is not None
        self.assertEqual(resumed_trajectory["resume_summary"]["thinking_summary"]["workflow_label"], "复杂问题攻坚")
        self.assertEqual(resumed_trajectory["resume_summary"]["thinking_summary"]["thinking_mode"], "contradiction_analysis")
        self.assertEqual(
            resumed_trajectory["resume_summary"]["thinking_summary"]["thinking_methods"],
            ["调查研究", "矛盾分析", "集中力量", "实践认知", "批评自我批评"],
        )

    def test_phase_context_includes_memory_hints(self):
        """Next phase context should expose relevant long-term memory hints."""
        workflow_engine.initialize_workflow("帮我制定一个开发计划", workdir=self.temp_dir)

        memory_md = Path(self.temp_dir) / "MEMORY.md"
        memory_longterm.record_reflection_experience(
            task="帮我制定一个开发计划",
            trigger="PLANNING::plan",
            mistake="Skipped validation of acceptance criteria",
            fix="Add explicit acceptance criteria and verification methods",
            signal="planning_gap",
            filepath=str(memory_md),
            index_file=str(Path(self.temp_dir) / ".memory_index.jsonl"),
            confidence=0.8,
            scope="project",
            tags=["planning", "contract"],
        )

        state = unified_state.load_state(self.temp_dir)
        context = workflow_engine._build_phase_context("PLANNING", self.temp_dir, state.session_id)
        self.assertIn("memory_hints", context)
        self.assertGreater(len(context["memory_hints"]), 0)
        self.assertIn("memory_query", context)
        self.assertIn("memory_intent", context)
