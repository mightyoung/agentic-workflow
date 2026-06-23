#!/usr/bin/env python3
"""
Task Decomposer Tests - 任务分解器专项测试

测试任务分解的核心功能：
1. 任务ID唯一性
2. 优先级分配
3. 依赖检测
4. Owned files追踪
"""

import sys
import tempfile
import unittest
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from task_decomposer import (
    DecomposedTask,
    auto_priority,
    decompose,
    decompose_from_spec,
    extract_user_stories,
    extract_owned_files,
    generate_tasks_md,
)


class TestTaskDecomposer(unittest.TestCase):
    """任务分解器测试"""

    def test_decompose_returns_list(self):
        """测试分解返回列表"""
        prompt = "实现用户管理模块，包括用户注册、登录、信息修改三个功能"
        tasks = decompose(prompt)
        self.assertIsInstance(tasks, list)
        self.assertGreater(len(tasks), 0)

    def test_task_ids_are_unique(self):
        """测试任务ID唯一性"""
        prompt = "实现电商系统，包括用户模块、订单模块、支付模块"
        tasks = decompose(prompt)
        task_ids = [t.task_id for t in tasks]
        self.assertEqual(len(task_ids), len(set(task_ids)), "Task IDs should be unique")

    def test_task_ids_format(self):
        """测试任务ID格式"""
        prompt = "实现简单的计算器功能"
        tasks = decompose(prompt)
        for task in tasks:
            self.assertTrue(task.task_id.startswith("T"), f"Task ID {task.task_id} should start with T")

    def test_priorities_are_valid(self):
        """测试优先级有效性"""
        prompt = "实现用户认证模块：注册、登录、登出"
        tasks = decompose(prompt)
        valid_priorities = {"P0", "P1", "P2", "P3"}
        for task in tasks:
            self.assertIn(task.priority, valid_priorities, f"Priority {task.priority} should be valid")

    def test_dependencies_format(self):
        """测试依赖格式为列表"""
        prompt = "实现微服务架构：API网关、用户服务、订单服务"
        tasks = decompose(prompt)
        for task in tasks:
            self.assertIsInstance(task.dependencies, list)

    def test_owned_files_format(self):
        """测试拥有文件格式为列表"""
        prompt = "实现博客系统：文章管理、评论管理、用户管理"
        tasks = decompose(prompt)
        for task in tasks:
            self.assertIsInstance(task.owned_files, list)

    def test_status_default(self):
        """测试默认状态为backlog"""
        prompt = "实现一个简单功能"
        tasks = decompose(prompt)
        for task in tasks:
            self.assertEqual(task.status, "backlog")

    def test_to_dict(self):
        """测试任务序列化"""
        prompt = "实现加法功能"
        tasks = decompose(prompt)
        for task in tasks:
            d = task.to_dict()
            self.assertIn("task_id", d)
            self.assertIn("title", d)
            self.assertIn("priority", d)

    def test_multiple_tasks(self):
        """测试多任务场景"""
        prompt = "实现多个功能：功能A、功能B、功能C"
        tasks = decompose(prompt)
        # 应该分解为多个任务
        self.assertIsInstance(tasks, list)

    def test_auto_priority(self):
        """测试自动优先级分配"""
        task = DecomposedTask(task_id="T001", title="测试任务")
        priority = auto_priority(task, index=0, total=5)
        self.assertIn(priority, ["P0", "P1", "P2", "P3"])

    def test_empty_prompt(self):
        """测试空prompt处理"""
        tasks = decompose("")
        self.assertIsInstance(tasks, list)

    def test_extract_owned_files_handles_explicit_paths(self):
        """Quoted and inline file paths should be extracted without crashing."""
        files = extract_owned_files('Update "src/api.py", `tests/test_api.py`, and file: docs/plan.md')
        self.assertIn("src/api.py", files)
        self.assertIn("tests/test_api.py", files)
        self.assertIn("docs/plan.md", files)


class TestDecomposedTask(unittest.TestCase):
    """DecomposedTask数据类测试"""

    def test_create_task(self):
        """测试创建任务"""
        task = DecomposedTask(
            task_id="T001",
            title="测试任务",
            description="这是一个测试任务",
            priority="P1",
        )
        self.assertEqual(task.task_id, "T001")
        self.assertEqual(task.title, "测试任务")
        self.assertEqual(task.priority, "P1")
        self.assertEqual(task.status, "backlog")

    def test_task_with_dependencies(self):
        """测试带依赖的任务"""
        task = DecomposedTask(
            task_id="T002",
            title="任务2",
            dependencies=["T001"],
            owned_files=["file1.py", "file2.py"],
        )
        self.assertEqual(task.dependencies, ["T001"])
        self.assertEqual(task.owned_files, ["file1.py", "file2.py"])


class TestUserStoryDecomposition(unittest.TestCase):
    """Tests for user story based decomposition"""

    def test_extract_user_stories_basic(self):
        """Test basic user story extraction"""
        spec_content = """
# Spec: Test Feature

## User Stories

### Story 1: User Registration
**As a** new user
**I want** register an account
**So that** I can access the system

**Acceptance Criteria:**
- [ ] Criterion 1: User can enter email and password
- [ ] Criterion 2: System validates email format

### Story 2: User Login
**As a** registered user
**I want** login to my account
**So that** I can access my data
"""
        stories = extract_user_stories(spec_content)
        self.assertEqual(len(stories), 2)
        self.assertEqual(stories[0]["id"], "1")
        self.assertEqual(stories[0]["title"], "User Registration")
        self.assertEqual(stories[0]["as_a"], "new user")
        self.assertEqual(stories[0]["i_want"], "register an account")
        self.assertEqual(stories[0]["so_that"], "I can access the system")

    def test_extract_user_stories_no_stories(self):
        """Test extraction with no user stories"""
        spec_content = "# Spec: No Stories\n\nJust some text."
        stories = extract_user_stories(spec_content)
        self.assertEqual(len(stories), 0)

    def test_decompose_from_spec_without_spec(self):
        """Test decompose_from_spec falls back when no spec exists"""
        import shutil
        import tempfile
        temp_dir = tempfile.mkdtemp()
        try:
            tasks = decompose_from_spec(temp_dir)
            # Should fall back to simple decomposition
            self.assertIsInstance(tasks, list)
        finally:
            shutil.rmtree(temp_dir)

    def test_generate_tasks_md_format(self):
        """Test tasks.md generation format"""
        tasks = [
            DecomposedTask(
                task_id="US1-1",
                title="User Registration",
                description="As a new user, I want to register",
                priority="P1",
                owned_files=["src/features/user_reg.py"],
                verification="pytest tests/",
                created_at="2024-01-01T00:00:00",
                dependencies=[],
            )
        ]
        md = generate_tasks_md(tasks, ".specs/test/spec.md", "session123", "test")
        self.assertIn("# Tasks", md)
        self.assertIn("User Story 1", md)
        self.assertIn("Generated-By: agentic-workflow", md)
        self.assertIn("Source-Spec: .specs/test/spec.md", md)
        self.assertIn("US1-1", md)

    def test_decompose_from_spec_preserves_existing_status_and_progress(self):
        """Regenerating canonical tasks should keep stable IDs and task progress."""
        with tempfile.TemporaryDirectory() as tmpdir:
            specs_dir = Path(tmpdir) / ".specs" / "feature-a"
            specs_dir.mkdir(parents=True, exist_ok=True)
            spec_path = specs_dir / "spec.md"
            spec_path.write_text(
                """
# Spec: Feature A

## User Stories

### Story 1: User Registration
**As a** new user
**I want** register an account
**So that** I can access the system

**Acceptance Criteria:**
- [ ] User can submit email and password

## Technical Notes
- setup dependencies
- shared model layer
- docs and readme updates
""",
                encoding="utf-8",
            )

            initial_tasks = decompose_from_spec(tmpdir, "feature-a")
            task_map = {task.task_id: task for task in initial_tasks}
            self.assertIn("TASK-SETUP-1", task_map)
            self.assertIn("TASK-FOUND-1", task_map)
            self.assertIn("TASK-POLISH-1", task_map)
            self.assertIn("US1-1", task_map)

            task_map["TASK-SETUP-1"].status = "completed"
            task_map["TASK-SETUP-1"].progress = 100
            task_map["US1-1"].status = "in_progress"
            task_map["US1-1"].progress = 40

            tasks_md = generate_tasks_md(list(task_map.values()), str(spec_path), "session123", "feature-a")
            (specs_dir / "tasks.md").write_text(tasks_md, encoding="utf-8")

            regenerated = {task.task_id: task for task in decompose_from_spec(tmpdir, "feature-a")}
            self.assertEqual(regenerated["TASK-SETUP-1"].status, "completed")
            self.assertEqual(regenerated["TASK-SETUP-1"].progress, 100)
            self.assertEqual(regenerated["US1-1"].status, "in_progress")
            self.assertEqual(regenerated["US1-1"].progress, 40)


if __name__ == "__main__":
    unittest.main(verbosity=2)
