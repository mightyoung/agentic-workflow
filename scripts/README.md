# Scripts 目录 (v6.3.0更新)

> 可执行的脚本，用于自动化任务执行和环境操作。支持跨平台运行。

## 当前真实运行面

### ✅ 稳定版 (核心运行时)

如果你只想知道仓库现在实际能跑什么，先看这几个脚本：

- `router.py`: 轻量关键词路由
- `workflow_engine.py`: workflow runtime，串联 router、state、task tracker、plan，含 frontier scheduler 和 checkpoint
- `unified_state.py`: 统一状态管理（单一真相来源）
- `task_decomposer.py`: 任务分解（带唯一ID）
- `trajectory_logger.py`: 轨迹持久化 + 断点恢复
- `memory_ops.py`: 维护项目内 `SESSION-STATE.md`
- `task_tracker.py`: 任务状态追踪
- `team_agent.py`: 小团队多Agent编排 (lead + typed workers)

这组脚本加上 `.workflow_state.json`、`SESSION-STATE.md`、`progress.md`、`.specs/`、`.contract.json` 这些状态/规划文件，就是当前的 workflow runtime layer。`task_plan.md` 只保留为 legacy 兼容投影，不应作为新任务主入口。

`workflow_engine.py --op snapshot` 现在还会带上下一阶段的上下文提示：
- `memory_hints`
- `memory_query`
- `memory_intent`
这些字段来自长期记忆检索，优先用于 planning / reviewing / debugging。

Research 产物现在统一落在 `.research/findings/` 目录：

- `.research/findings/findings_{session}.md`
- `.research/findings/findings_latest.md`

Review 产物现在统一落在 `.reviews/review/` 目录：

- `.reviews/review/review_{session}.md`
- `.reviews/review/review_latest.md`

### 🔬 实验版 (未纳入主线)

- `middleware.py`: 中间件链 helper（意图/复杂度/skill 注入）
- `experiment_schema.py`: 跨模型 paired evaluation 的任务/manifest/result 数据结构
- `experiment_providers.py`: 实验用模型规范化与 provider 元数据解析
- `experiment_runner.py`: 生成 paired manifests 并聚合 run result JSON
- `experiment_batch.py`: 按 model/condition/task/seed 批量执行 manifests 并收集原始响应工件
- `experiment_execution.py`: 生成 provider 请求预览、执行真实请求并规约原始响应
- `experiment_agent_runtime.py`: 为外部 agent CLI 准备隔离 workspace，并在 `AW-on` 条件下注入 workflow runtime 初始化
- `experiment_validation.py`: 执行 task validation rules 并产出结构化 run result
- `experiment_paper_report.py`: 把结构化 run result 汇总为论文主表、任务族表、failure taxonomy 和 availability 表
- `experiment_study_plan.py`: 根据模型矩阵和任务集生成主实验 runbook、分片批次和论文表格骨架
- `experimental/`: archived design references only

说明：
- 实验版模块尚未接入主流程
- `workflow_engine.py` 仍然是唯一权威 runtime；上述原型不得替代主线状态/工件管线
- 命令示例以本目录脚本的真实 CLI 为准
- 如果环境没有 `python` 命令，请使用 `python3`

## 目录内容

### Python 脚本（跨平台）

| 脚本 | 功能 | 用途 |
|------|------|------|
| `wal_scanner.py` | WAL 触发扫描 | 检测用户消息中的修正/偏好/决策信息 |
| `memory_ops.py` | 记忆操作 | 更新 SESSION-STATE.md |
| `memory_daily.py` | 每日日志 | 管理 memory/YYYY-MM-DD.md |
| `memory_longterm.py` | 长期记忆 | 管理 MEMORY.md |
| `task_tracker.py` | 任务追踪 | 追踪任务进度和状态 |
| `router.py` | 路由决策 | 辅助判断用户意图和触发阶段 |
| `worktree_manager.py` | Git Worktree 管理 | 并行任务进程级隔离 |
| `run_tracker.py` | 执行追踪 | 追踪 steps, tokens, duration |
| `step_recorder.py` | 阶段记录 | 记录每个 phase 执行情况 |
| `reward_calculator.py` | 奖励计算 | 多维度奖励计算 (OpenYoung) |
| `experience_store.py` | 经验存储 | 经验存储与查询 (v5.7.1 增强) |
| `pattern_detector.py` | 模式检测 | 失败模式检测与建议 |

### Bash 脚本（Unix/Linux/macOS）

| 脚本 | 功能 | 用途 |
|------|------|------|
| `init_session.sh` | 初始化会话 | 创建 SESSION-STATE.md |
| `check_template.sh` | 检查模板 | 验证 `references/templates/` 下模板是否存在 |
| `quick_tdd.sh` | 快速 TDD | 执行 TDD 循环 (红-绿-重构) |
| `check_env.sh` | 环境检查 | 检查必需工具和环境变量 |
| `auto_commit.sh` | 自动提交 | 快捷 git 提交 |
| `create_plan.sh` | 创建计划 | 生成 `task_plan.md` 兼容投影 (legacy) |
| `quick_review.sh` | 快速审查 | 代码审查 (TODO/密码/空文件) |
| `watch_progress.sh` | 监控进度 | 监控 progress.md 变化 |

### Windows 批处理脚本（Windows）

位于 `win/` 子目录：

| 脚本 | 功能 | 用途 |
|------|------|------|
| `init_session.bat` | 初始化会话 | 创建 SESSION-STATE.md |
| `check_template.bat` | 检查模板 | 验证 `references\templates\` 下模板是否存在 |
| `check_env.bat` | 环境检查 | 检查必需工具和环境变量 |
| `create_plan.bat` | 创建计划 | 生成 `task_plan.md` 兼容投影 (legacy) |
| `quick_review.bat` | 快速审查 | 代码审查 (TODO/密码/空文件) |

### 跨平台脚本调用

Agent 应该自动检测操作系统并选择正确的脚本版本：

```python
import platform
import os

def get_script_path(script_name):
    """获取跨平台脚本路径"""
    system = platform.system().lower()

    if system == "windows" or os.name == "nt":
        # Windows: 使用 .bat 脚本
        base = "scripts/win"
        if script_name.endswith(".py"):
            return f"{base}/../{script_name}"  # Python 跨平台
        return f"{base}/{script_name}.bat"
    else:
        # Unix/Linux/macOS: 使用 .sh 或 .py 脚本
        base = "scripts"
        if script_name.endswith(".py"):
            return f"{base}/{script_name}"
        return f"{base}/{script_name}.sh"
```

## 使用方式

Agent 在需要时通过 Bash 工具调用这些脚本：

```bash
# Python 脚本
python3 scripts/wal_scanner.py "用户消息文本"
python3 scripts/memory_ops.py --op=update --key=task --value="任务描述"
python3 scripts/memory_daily.py --op=create --date=2026-03-20
python3 scripts/memory_daily.py --op=add-task --task-id=T001 --desc="完成任务" --result=success
python3 scripts/memory_daily.py --op=distill  # 从SESSION-STATE蒸馏到每日日志
python3 scripts/memory_longterm.py --op=init
python3 scripts/memory_longterm.py --op=add-experience --exp="学到X"
python3 scripts/memory_longterm.py --op=refine --days=7  # 从7天日志提炼
python3 scripts/memory_longterm.py --op=search --query="关键词"
python3 scripts/task_tracker.py --op=create --task-id=T001 --desc="开发功能X"
python3 scripts/router.py "帮我搜索最佳实践"
python3 scripts/workflow_engine.py --op=init --prompt "帮我制定一个开发计划" --workdir .
python3 scripts/workflow_engine.py --op=advance --phase=EXECUTING --progress=30 --task-status=in_progress --workdir .
python3 scripts/workflow_engine.py --op=snapshot --workdir .
python3 scripts/workflow_engine.py --op=recommend --workdir .
python3 scripts/workflow_engine.py --op=validate --workdir .
python3 scripts/workflow_engine.py --op=plan --workdir .

# 评估与追踪 (v5.7)
python3 scripts/run_tracker.py --op=start --run-id=R001 --category=DEBUGGING
python3 scripts/run_tracker.py --op=step --run-id=R001 --step=THINKING --tokens=1500
python3 scripts/run_tracker.py --op=finish --run-id=R001 --status=success
python3 scripts/step_recorder.py --op=start --run-id=R001 --phase=EXECUTING --input-tokens=120
python3 scripts/step_recorder.py --op=end --run-id=R001 --phase=EXECUTING --output-tokens=500
python3 scripts/reward_calculator.py --success=1 --steps=15 --tokens=800 --json
python3 scripts/experience_store.py --op=stats
python3 scripts/experience_store.py --op=extract-patterns --category=DEBUGGING
python3 scripts/experience_store.py --op=suggest-skills
python3 scripts/pattern_detector.py --op=detect-failures --json

# Git Worktree 隔离 (v5.7.1)
python3 scripts/worktree_manager.py --op=create --task-id=T001 --branch=feature-x
python3 scripts/worktree_manager.py --op=list
python3 scripts/worktree_manager.py --op=completed --task-id=T001
python3 scripts/worktree_manager.py --op=merge --task-id=T001
python3 scripts/worktree_manager.py --op=cleanup

# Bash 脚本
bash scripts/init_session.sh                    # 初始化会话
bash scripts/check_template.sh                 # 检查模板
bash scripts/check_env.sh                      # 检查环境
bash scripts/quick_tdd.sh "npm test" "npm run build"  # TDD循环
bash scripts/create_plan.sh "新功能开发"        # 创建 task_plan.md 兼容投影 (legacy)
bash scripts/quick_review.sh src/              # 快速审查
bash scripts/auto_commit.sh . "完成功能X"     # 提交代码
bash scripts/watch_progress.sh progress.md 5   # 监控进度
```

## 依赖

- Python 3.6+
- 无外部依赖（使用标准库）

## 与 SKILL.md 的关系

这些脚本是 SKILL.md 中描述的"可执行机制"的实际实现。

SKILL.md 定义了：
- 工作流程和阶段
- 触发条件和路由逻辑
- 核心原则和铁律

脚本负责：
- 实际的文件操作
- 状态追踪和更新
- 辅助决策计算

## 设计原则

### Python 脚本
1. **无外部依赖** - 只使用 Python 标准库
2. **复杂逻辑** - 处理数据结构和模式匹配
3. **结构化输出** - JSON 格式便于解析

### Bash 脚本
1. **快速执行** - 文件操作、管道组合
2. **确定性** - 相同输入产生相同输出
3. **Unix 哲学** - 单一职责，可组合

### 选择指南

| 场景 | 推荐 |
|------|------|
| 文件存在检查 | Bash/Windows (`test -f` / `if exist`) |
| 正则表达式匹配 | Python (`re`) |
| Git 操作 | Bash (`git add/commit`) |
| 复杂数据处理 | Python (`json`, `dict`) |
| 模板创建 | Bash/Windows (`cat <<EOF` / `echo`) |
| 进度追踪 | Python（跨平台） |
| 跨平台兼容 | Python（始终优先） |

### 跨平台支持

| 脚本类型 | Windows | macOS | Linux | 优先级 |
|-----------|---------|--------|-------|--------|
| Python (.py) | ✅ | ✅ | ✅ | 高 |
| Bash (.sh) | ❌* | ✅ | ✅ | 中 |
| Batch (.bat) | ✅ | ❌ | ❌ | 低 |

*在 Git Bash 或 WSL 环境下可运行

详见：`win/README.md`
