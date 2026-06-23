---
name: agentic-workflow
description: |
  智能体工作流：风险自适应任务护栏。默认轻量，证据驱动，失败升级，高风险或显式请求才进入完整 workflow。
  TRIGGER when: 多步骤开发、修复、规划、分析、审查、调研、实施
  DO NOT TRIGGER when: 简单闲聊、单句问答、无需仓库状态的轻量解释
version: 6.5.0
tags: [core, workflow]
requires:
  tools: [Read, Write, Bash, Grep, Glob]
---

# Agentic Workflow v6.5

## 核心定位

`agentic-workflow` 不是强制全流程入口，而是风险自适应护栏。

默认策略：

- **direct**: 直接回答；不创建 workflow 状态。
- **lightweight**: 小任务轻量执行；只做最小验证。
- **staged**: 中等任务阶段化；计划、执行、审查、完成。
- **full**: 高风险、长程、多文件、失败重试或显式 `/agentic-workflow` 时启用完整流程。

原则：默认轻量、证据驱动、失败升级、高风险才 full workflow。

## Engineering Discipline Overlay

Fuse external engineering-method skills as discipline, not as competing workflow routes:

- **Debugging:** before root-cause work, establish a red-capable feedback loop when feasible. Name the smallest agent-runnable command, script, curl, browser check, harness, fixture replay, or test that can catch the user's exact symptom. If no loop can be built, state what was tried and what artifact or access is missing before hypothesizing.
- **Testing:** prefer behavior tests through public interfaces and observable outcomes. Avoid locking implementation details, private methods, internal collaborator calls, or database internals unless that is the public contract being verified.
- **TDD shape:** use vertical slices: one behavior test or check, one minimal implementation step, then repeat. Do not write a batch of imagined tests before learning from the first working slice.
- **Design vocabulary:** when planning or reviewing architecture, use precise terms: Module, Interface, Implementation, Seam, Adapter, Depth, Leverage, and Locality. Favor deep modules: small interfaces that hide useful behavior and concentrate change.
- **Domain language:** read existing `CONTEXT.md`, `CONTEXT-MAP.md`, and ADRs when present. Create or update glossary/ADR files only when the task explicitly changes domain terminology or makes a hard-to-reverse tradeoff.

## Canonical Decision

所有入口应收敛到 `runtime_profile.decide_workflow_profile(...)` 产生的决策对象：

```json
{
  "intent": "answer|analyze|research|plan|debug|implement|review|resume",
  "complexity": "XS|S|M|L|XL",
  "risk": "low|medium|high",
  "mode": "direct|lightweight|staged|full",
  "phase_sequence": ["..."],
  "verification_level": "none|diff|targeted_test|full_gate",
  "activation_level": 0,
  "reason": "short evidence-backed explanation"
}
```

`router.py` 负责初步识别 intent/complexity/risk；`runtime_profile.py` 是唯一策略源；`workflow_engine.py` 消费 decision，不重新发明阶段策略。

## 路由规则

| 输入形态 | 默认模式 | 说明 |
|---|---:|---|
| 闲聊、轻量解释 | direct | 不触发 workflow |
| 分析/研究/规划 | lightweight | 不自动进入 EXECUTING |
| XS/S 修复 | lightweight | 最小修复 + diff/targeted 验证 |
| M 级实现 | staged | PLANNING -> EXECUTING -> REVIEWING -> COMPLETE |
| L/XL、高风险、多轮失败 | full | RESEARCH -> THINKING -> PLANNING -> EXECUTING -> REVIEWING -> COMPLETE |
| `/agentic-workflow ...` | full | 用户显式请求完整流程 |
| `继续` / `resume` | direct 或 staged | 只有存在 `.workflow_state.json` 时恢复；无状态不触发 FULL_WORKFLOW |

## 验证等级

| verification_level | 用途 | 最小要求 |
|---|---|---|
| none | 问答、分析、研究、规划 | 明确证据来源或说明未验证 |
| diff | XS/S 文档、typo、import、小修 | 查看 diff 或等价静态检查 |
| targeted_test | M 级代码改动 | 运行相关 targeted tests |
| full_gate | L/XL、高风险、多文件、失败重试 | 测试 + diff check + review/contract/checkpoint |

不得因为任务小而伪造验证；也不得因为规则重而对低风险任务强制全量验证。

## 进度输出

进入阶段时输出：

```text
[N/M PHASE] 一句话描述当前目标
```

阶段完成时输出：

```text
[N/M PHASE ✓] 一句话总结产出
```

进度摘要应包含：

- Workflow Decision: intent/mode/risk/verification_level
- Skill Policy: use_skill/activation_level/profile_source
- Planning Summary: planning_mode/plan_digest/worktree_recommended
- Research Summary: research_found/evidence_status/sources_count

## 阶段上下文传递

| 当前阶段 -> 下一阶段 | 必读内容 |
|---|---|
| RESEARCH -> THINKING | `.research/findings/findings_{session}.md` 或 `findings_latest.md` |
| THINKING -> PLANNING | `memory_hints` / `memory_query` / `memory_intent`，然后输出调查结论、主要矛盾、阶段判断、局部攻坚点 |
| PLANNING -> EXECUTING | `.specs/<feature>/tasks.md`；XS/S 可只用轻量计划 |
| EXECUTING -> REVIEWING | `git diff`、owned files、contract 更新 |
| REVIEWING -> REFINING | review artifact 和 blockers |

## Runtime 边界

- `scripts/workflow_engine.py` 是权威 runtime。
- `scripts/runtime_profile.py` 是 workflow decision 的唯一策略源。
- `scripts/router.py` 是输入分类器，不直接决定完整流程。
- `scripts/middleware.py` 仅作兼容/实验信号源，不得覆盖核心策略。
- `scripts/experimental/` 不作为主线 runtime。

## 关键文件约定

- `.workflow_state.json` 唯一可信状态文件。
- `.specs/<feature>/spec.md` 需求与验收标准。
- `.specs/<feature>/plan.md` 技术方案与约束。
- `.specs/<feature>/tasks.md` 执行任务清单。
- `.contract.json` 履约契约。
- `task_plan.md` legacy 兼容投影，仅在旧 runtime 需要时使用。
- `.research/findings/findings_{session}.md` RESEARCH 输出。
- `.reviews/review/review_{session}.md` REVIEWING 输出。

## Codex App 降级

在 Codex App outside tmux 中，不依赖 `omx question/team/hud`。使用 native tools、Codex subagents、普通 shell 验证和本地 artifact。只有用户显式启动 OMX CLI/tmux runtime 时，才使用 tmux 专属交互面。

## 铁律

```text
NO FIX WITHOUT ROOT CAUSE — DEBUGGING 时先定位根因再修复。
NO COMPLETE WITHOUT VERIFICATION — 完成声明必须有对应 verification_level 的证据。
NO FULL WORKFLOW BY DEFAULT — FULL_WORKFLOW 只用于显式请求、高风险、L/XL 或失败升级。
NO ANALYSIS TO EXECUTION DRIFT — 分析/研究/规划任务不得自动进入 EXECUTING。
```

## 阶段指南

### DEBUGGING

1. 收集症状。
2. 追踪代码。
3. 验证假设。
4. 最小修复。
5. 回归验证。
6. 重复失败再升级 workflow mode。

### PLANNING

- XS/S: 轻量步骤和验收标准。
- M: `spec.md` + `tasks.md`。
- L/XL: `spec.md` + `plan.md` + `tasks.md` + `.contract.json`。

### EXECUTING

- 机械性问题直接修复。
- 判断性架构问题先收集证据。
- 优先最小 diff。
- 改完按 verification_level 验证。

### REVIEWING

优先级：P0 安全 > P1 逻辑/性能 > P2 可维护性。

输出格式：

```text
[文件:行号] 问题描述 (P0/P1/P2)
影响: 一句话
修复: 建议
```

### RESEARCH

- 官方文档、论文、上游源码优先。
- 外部事实必须给来源。
- 搜索不可用时说明 degraded，不得静默降级。
