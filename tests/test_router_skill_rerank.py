#!/usr/bin/env python3
"""
Tests for SkillRouter-style reranking in router.py.
"""

import tempfile
import unittest
from pathlib import Path
import sys
from unittest import mock

from router_helpers import load_router_module


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

ROUTER = load_router_module()


def _write_skill(root: Path, name: str, body: str) -> None:
    skill_dir = root / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "skill.md").write_text(body, encoding="utf-8")


def _write_meta(root: Path, name: str, body: str) -> None:
    skill_dir = root / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "meta.yaml").write_text(body, encoding="utf-8")


class TestRouterSkillRerank(unittest.TestCase):
    def test_rerank_uses_meta_only_when_winner_is_clear(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            skills_dir = Path(tmpdir)
            _write_meta(
                skills_dir,
                "planning",
                """name: planning
phase: PLANNING
status: implemented
description: Plan work decomposition and acceptance criteria
tags: [phase, planning]
route_terms: [计划, 拆分, 验收]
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
This body should not be needed for clear planning requests.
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
This body should not be needed for clear planning requests.
""",
            )

            with mock.patch("skill_loader.SkillLoader.load_skill", side_effect=AssertionError("body read should not happen")):
                result = ROUTER.route("请帮我规划一下任务拆分和验收标准", use_skill_rerank=True, skills_dir=str(skills_dir))

            self.assertEqual(result[0], "STAGE")
            self.assertEqual(result[1], "PLANNING")

    def test_rerank_prefers_full_skill_body_match(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            skills_dir = Path(tmpdir)
            _write_meta(
                skills_dir,
                "planning",
                """name: planning
phase: PLANNING
status: implemented
description: Planning skill
tags: [phase, planning]
""",
            )
            _write_meta(
                skills_dir,
                "research",
                """name: research
phase: RESEARCH
status: implemented
description: Research skill
tags: [phase, research]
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

## Core Process
- 请查一下这个计划
- 拆解步骤
- 定义验收标准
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

            prompt = "请查一下这个计划"
            without_rerank = ROUTER.route(prompt, use_skill_rerank=False, skills_dir=str(skills_dir))
            with_rerank = ROUTER.route(prompt, use_skill_rerank=True, skills_dir=str(skills_dir))

            self.assertEqual(without_rerank[0], "STAGE")
            self.assertEqual(without_rerank[1], "RESEARCH")
            self.assertEqual(with_rerank[0], "STAGE")
            self.assertEqual(with_rerank[1], "PLANNING")
            self.assertGreaterEqual(with_rerank[2], without_rerank[2])

    def test_repo_meta_route_surface_supports_common_phase_prompts(self):
        cases = [
            ("请规划任务拆分和验收标准", "PLANNING"),
            ("用TDD方式实现一个栈", "EXECUTING"),
            ("帮我review这段代码", "REVIEWING"),
            ("帮我搜索最佳实践", "RESEARCH"),
            ("排查环境依赖导致的无法复现问题", "DEBUGGING"),
            ("研究一下然后给出实现方案", "EXPLORING"),
            ("搜索并规划一下最佳实践", "RESEARCH"),
            ("分析并规划任务拆分", "PLANNING"),
        ]

        for prompt, expected_stage in cases:
            with self.subTest(prompt=prompt, expected_stage=expected_stage):
                result = ROUTER.route(prompt, use_skill_rerank=True, skills_dir=str(ROOT / "skills"))
                self.assertEqual(result[0], "STAGE")
                self.assertEqual(result[1], expected_stage)

    def test_meta_clear_winner_does_not_fallback_on_small_base_gap(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            skills_dir = Path(tmpdir)
            _write_meta(
                skills_dir,
                "planning",
                """name: planning
phase: PLANNING
status: implemented
description: Task decomposition and acceptance criteria
tags: [phase, planning]
route_terms: [计划, 拆分, 验收]
route_synopsis: 计划 拆分 验收 任务
""",
            )
            _write_meta(
                skills_dir,
                "research",
                """name: research
phase: RESEARCH
status: implemented
description: Search best practices and external references
tags: [phase, research]
route_terms: [搜索, 调研, 最佳实践]
route_synopsis: 搜索 调研 文档 资料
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
""",
            )

            with mock.patch("skill_loader.SkillLoader.load_skill", side_effect=AssertionError("body read should not happen")):
                result = ROUTER.route("请查一下这个计划", use_skill_rerank=True, skills_dir=str(skills_dir))

            self.assertEqual(result[0], "STAGE")
            self.assertEqual(result[1], "PLANNING")


if __name__ == "__main__":
    unittest.main()
