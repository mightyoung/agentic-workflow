#!/usr/bin/env python3
"""Tests for lightweight skillreduce metrics aggregation."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from router_helpers import load_router_module

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import skill_assembler  # noqa: E402

ROUTER = load_router_module()


def _write_skill(root: Path, name: str, body: str) -> None:
    skill_dir = root / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "skill.md").write_text(body, encoding="utf-8")


def _write_meta(root: Path, name: str, body: str) -> None:
    skill_dir = root / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "meta.yaml").write_text(body, encoding="utf-8")


class TestSkillreduceMetrics(unittest.TestCase):
    def _load_metrics(self, workdir: str) -> dict:
        metrics_path = Path(workdir) / ".omx" / "metrics.json"
        return json.loads(metrics_path.read_text(encoding="utf-8"))

    def test_router_meta_only_and_body_read_are_recorded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            workdir = Path(tmpdir)
            skills_dir = workdir / "skills"

            _write_meta(
                skills_dir,
                "planning",
                """name: planning
phase: PLANNING
status: implemented
description: Plan work decomposition and acceptance criteria
tags: [phase, planning]
route_terms: [计划, 拆分, 验收]
route_synopsis: 规划任务拆分 验收标准 任务计划 执行顺序
""",
            )
            _write_meta(
                skills_dir,
                "research",
                """name: research
phase: RESEARCH
status: implemented
description: Research best practices and external references
tags: [phase, research]
route_terms: [搜索, 调研, 最佳实践]
route_synopsis: 搜索资料 外部证据 参考案例
""",
            )
            _write_skill(
                skills_dir,
                "planning",
                """---
name: planning
version: 1.0.0
status: implemented
description: Planning skill
tags: [phase]
---

# PLANNING

## Overview
请查一下这个计划，先拆解步骤并定义验收标准。
""",
            )
            _write_skill(
                skills_dir,
                "research",
                """---
name: research
version: 1.0.0
status: implemented
description: Research skill
tags: [phase]
---

# RESEARCH

## Overview
Research skill focuses on evidence gathering and comparison.

## Core Process
- Gather evidence
- 收集证据
- 形成建议
""",
            )

            meta_only_prompt = "请规划任务拆分和验收标准"
            meta_only_candidates = [
                {
                    "stage": "PLANNING",
                    "base_confidence": 0.62,
                    "priority": 3,
                    "matched_keywords": ["规划", "拆分", "验收标准"],
                    "match_count": 3,
                },
                {
                    "stage": "RESEARCH",
                    "base_confidence": 0.42,
                    "priority": 2,
                    "matched_keywords": ["最佳实践"],
                    "match_count": 1,
                },
            ]
            ROUTER.rerank_stage_candidates(
                meta_only_prompt,
                meta_only_candidates,
                skills_dir=str(skills_dir),
                workdir=str(workdir),
            )

            body_read_prompt = "搜索并规划一下最佳实践"
            body_read_candidates = ROUTER._collect_stage_candidates(body_read_prompt)
            ROUTER.rerank_stage_candidates(
                body_read_prompt,
                body_read_candidates,
                skills_dir=str(skills_dir),
                workdir=str(workdir),
            )

            metrics = self._load_metrics(str(workdir))
            self.assertEqual(metrics["router_meta_only_count"], 1)
            self.assertEqual(metrics["router_body_read_count"], 1)
            self.assertEqual(metrics["router_close_call_fallback_count"], 1)

    def test_skill_injection_metrics_are_recorded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            workdir = Path(tmpdir)
            skills_dir = workdir / "skills"
            phase_dir = skills_dir / "executing"
            phase_dir.mkdir(parents=True)
            (phase_dir / "tier_core.md").write_text("Core: test first", encoding="utf-8")
            (phase_dir / "tier_process.md").write_text("Process: read plan then verify", encoding="utf-8")
            (phase_dir / "tier_full.md").write_text("Full: complete TDD methodology", encoding="utf-8")
            (phase_dir / "tier_reference.md").write_text("Reference: example edge cases", encoding="utf-8")

            with patch.object(skill_assembler, "_skills_dir", return_value=skills_dir):
                prompt, tokens = skill_assembler.assemble_skill_prompt(
                    "EXECUTING",
                    100,
                    workdir=str(workdir),
                    include_reference=True,
                )

            self.assertIn("Reference:", prompt)
            self.assertGreater(tokens, 0)

            metrics = self._load_metrics(str(workdir))
            self.assertEqual(metrics["skill_injection_events"], 1)
            self.assertEqual(metrics["last_skill_injection_phase"], "EXECUTING")
            self.assertEqual(metrics["last_skill_activation_level"], 100)
            self.assertEqual(metrics["reference_tier_loaded_count"], 1)
            self.assertGreater(metrics["skill_injection_tokens_total"], 0)
            self.assertEqual(metrics["skill_injection_by_phase"]["EXECUTING"], 1)
            self.assertEqual(metrics["activation_level_counts"]["100"], 1)
            self.assertEqual(metrics["last_reference_selectors"], [])

    def test_reference_selector_metrics_are_recorded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            workdir = Path(tmpdir)
            skills_dir = workdir / "skills"
            phase_dir = skills_dir / "executing"
            phase_dir.mkdir(parents=True)
            (phase_dir / "tier_core.md").write_text("Core: test first", encoding="utf-8")
            (phase_dir / "tier_process.md").write_text("Process: read plan then verify", encoding="utf-8")
            (phase_dir / "tier_full.md").write_text("Full: complete TDD methodology", encoding="utf-8")
            (phase_dir / "tier_reference.md").write_text(
                "# EXECUTING — Reference\n\n## Parallel Dispatch\nParallel details\n\n## TASK_NOTES Template\nNotes details",
                encoding="utf-8",
            )

            with patch.object(skill_assembler, "_skills_dir", return_value=skills_dir):
                prompt, tokens = skill_assembler.assemble_skill_prompt(
                    "EXECUTING",
                    100,
                    workdir=str(workdir),
                    include_reference=["parallel", "notes"],
                )

            self.assertIn("Parallel details", prompt)
            self.assertIn("Notes details", prompt)
            self.assertGreater(tokens, 0)

            metrics = self._load_metrics(str(workdir))
            self.assertEqual(metrics["reference_tier_loaded_count"], 1)
            self.assertEqual(metrics["last_reference_selectors"], ["parallel", "notes"])
            self.assertEqual(metrics["reference_selector_counts"]["parallel"], 1)
            self.assertEqual(metrics["reference_selector_counts"]["notes"], 1)
            self.assertEqual(metrics["reference_selector_counts_by_phase"]["EXECUTING"]["parallel"], 1)
            self.assertEqual(metrics["reference_selector_counts_by_phase"]["EXECUTING"]["notes"], 1)

    def test_reference_selector_metrics_are_bucketed_by_phase(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            workdir = Path(tmpdir)
            skills_dir = workdir / "skills"

            executing_dir = skills_dir / "executing"
            executing_dir.mkdir(parents=True)
            (executing_dir / "tier_core.md").write_text("Core", encoding="utf-8")
            (executing_dir / "tier_process.md").write_text("Process", encoding="utf-8")
            (executing_dir / "tier_full.md").write_text("Full", encoding="utf-8")
            (executing_dir / "tier_reference.md").write_text(
                "# EXECUTING — Reference\n\n## Parallel Dispatch\nParallel details",
                encoding="utf-8",
            )

            reviewing_dir = skills_dir / "reviewing"
            reviewing_dir.mkdir(parents=True)
            (reviewing_dir / "tier_core.md").write_text("Core", encoding="utf-8")
            (reviewing_dir / "tier_process.md").write_text("Process", encoding="utf-8")
            (reviewing_dir / "tier_full.md").write_text("Full", encoding="utf-8")
            (reviewing_dir / "tier_reference.md").write_text(
                "# REVIEWING — Reference\n\n## Minimal Review Example\nExample details",
                encoding="utf-8",
            )

            with patch.object(skill_assembler, "_skills_dir", return_value=skills_dir):
                skill_assembler.assemble_skill_prompt(
                    "EXECUTING",
                    100,
                    workdir=str(workdir),
                    include_reference=["parallel"],
                )
                skill_assembler.assemble_skill_prompt(
                    "REVIEWING",
                    100,
                    workdir=str(workdir),
                    include_reference=["example"],
                )

            metrics = self._load_metrics(str(workdir))
            self.assertEqual(metrics["reference_selector_counts"]["parallel"], 1)
            self.assertEqual(metrics["reference_selector_counts"]["example"], 1)
            self.assertEqual(metrics["reference_selector_counts_by_phase"]["EXECUTING"]["parallel"], 1)
            self.assertEqual(metrics["reference_selector_counts_by_phase"]["REVIEWING"]["example"], 1)

    def test_package_import_paths_still_record_metrics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            workdir = Path(tmpdir)
            skills_dir = workdir / "skills"
            phase_dir = skills_dir / "executing"
            phase_dir.mkdir(parents=True)
            (phase_dir / "tier_core.md").write_text("Core", encoding="utf-8")
            (phase_dir / "tier_process.md").write_text("Process", encoding="utf-8")
            (phase_dir / "tier_full.md").write_text("Full", encoding="utf-8")

            sys.path.insert(0, str(ROOT))
            import scripts.skill_assembler as packaged_skill_assembler  # noqa: E402

            with patch.object(packaged_skill_assembler, "_skills_dir", return_value=skills_dir):
                packaged_skill_assembler.assemble_skill_prompt("EXECUTING", 75, workdir=str(workdir))

            metrics = self._load_metrics(str(workdir))
            self.assertEqual(metrics["skill_injection_events"], 1)
            self.assertEqual(metrics["last_skill_injection_phase"], "EXECUTING")


if __name__ == "__main__":
    unittest.main()
