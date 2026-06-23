<!-- tier:30% -->

# EXECUTING — Process

## Entry Criteria

- 已知当前任务、目标文件、验证方式
- 有 `.specs/<feature>/tasks.md` / `.contract.json` 时先读取；无则仅限小任务快速执行
- 无法说明“改什么、怎么验”时，回到 PLANNING

## Core Flow

1. **Read plan**：确认当前任务、影响文件、验证命令
2. **Prefer TDD**：先写失败测试；不适合 TDD 时至少声明验证路径
3. **Execution Gate**：最小可交付结果、是否引入无关抽象、每个改动文件是否可追溯到任务
4. **Implement minimally**：只做让当前任务成立所需的最小改动
5. **Run verification**：执行相关测试 / 构建 / 脚本，直到拿到通过证据
6. **Sync state**：更新 `tasks.md`、`.contract.json`、必要的执行笔记

## Dispatch Rule

- 子任务彼此独立且不共享文件：可并行派发
- 共享文件、共享状态或顺序依赖明显：保持串行

## Exit Criteria

- P0 任务状态已同步
- 验证命令已运行并通过
- 当前 diff 仍保持任务边界内
