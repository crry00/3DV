# 项目完成系统规则

本仓库以根目录作为项目级管理边界。任务执行、问题澄清、验证记录和完成归档都必须落到仓库内，并可选同步到飞书。

## 1. 事实源

- `.project-system/tasks.json` 是任务结构化事实源。
- `.project-system/questions.json` 是问题队列的本地缓存。
- `TODO.md` 和 `FINISH.md` 由 `python3 tools/projectctl.py sync-index` 生成，不作为手动回答区。
- `TODO.md` 只显示未完成任务；`finished` / `archived` 任务只进入 `FINISH.md`。
- 每个任务必须有自己的 Markdown 工作记录，例如 `realsense_slam/README.md`。
- 飞书 Base 是远程协作入口，用于用户在手机或远程环境回答问题；本项目默认使用 `user` 身份操作飞书，使 Base 归属和可见性跟随你的账号。

## 2. 状态机

任务状态只能使用以下值：

- `todo`: 已登记，尚未进入澄清或执行。
- `clarifying`: 正在拆解需求，可能存在非阻塞问题。
- `ready`: 需求足够明确，可以开工。
- `in_progress`: 正在执行。
- `blocked_user`: 有阻塞问题等待用户回答。
- `verifying`: 已完成主要实现，正在验证或整理证据。
- `finished`: 已达到完成标准，等待归档。
- `archived`: 已写入 FINISH 并完成项目级归档。

## 3. 模糊需求处理

AI 遇到模糊需求时，不直接在 `TODO.md` 里写 question，也不要求用户和 AI 共改同一个文件。

必须按以下顺序处理：

1. 判断是否可以保守默认。若可以，直接执行并在任务 Markdown 的执行记录或决策记录中写明假设。
2. 如果会影响方向、成本、硬件、账号、验收标准或安全边界，必须创建问题。
3. 创建问题使用：

```bash
python3 tools/projectctl.py ask \
  --task <task_id> \
  --blocking-level blocking \
  --question "需要你决定的问题" \
  --context "为什么这个问题会影响执行" \
  --option "A. 方案 A" \
  --option "B. 方案 B" \
  --recommended "推荐 B，因为 ..." \
  --default "若 24 小时无回答，默认采用 B"
```

4. 如果配置了飞书，问题会同步到 `Questions` 表；用户只需要远程填写 `回答` 并把 `状态` 改为 `answered` 或 `已回答`。
5. AI 继续任务前运行：

```bash
python3 tools/projectctl.py apply-answers
```

该命令会拉取飞书回答，写入任务 Markdown 的 `决策记录`，更新本地问题状态，并重新生成 `TODO.md` / `FINISH.md`。

## 4. 提问格式

每个问题必须包含：

- `task_id`
- 问题本身
- 为什么需要用户决定
- 2 到 3 个可选项，除非问题天然是开放输入
- AI 推荐选项
- 用户不回答时的默认策略
- 影响范围

用户推荐回答格式：

```text
选择：B
补充约束：优先保证可实机运行，性能优化放到第二阶段
验收标准：能保存结果、日志和对比图
默认规则：以后同类问题按这个处理
```

## 5. 任务执行记录

每个任务 Markdown 至少包含：

- 目标
- 验收标准
- 当前计划
- 执行记录
- 验证结果
- 复现与交付物
- 完成总结
- 决策记录
- 遗留问题

任务执行过程中，重要命令、环境、错误、修复、验证结果都要写入对应任务 Markdown。

## 6. 完成和归档

项目级任务完成后，必须先补充对应任务 Markdown。至少写清：

- `## 验证结果`: 实际验证命令、结果路径、失败边界或未验证原因。
- `## 复现与交付物`: 可复现命令、关键脚本、输出文件、报告或链接。
- `## 完成总结`: 任务最终做成了什么、还有什么风险、后续怎么接。

没有补齐对应 doc 的任务不能标记为 `finished`。

任务满足验收标准后运行：

```bash
python3 tools/projectctl.py finish-task \
  --task-id <task_id> \
  --evidence "验证命令或结果路径" \
  --doc-summary "完成总结"
```

归档前必须检查：

```bash
python3 tools/projectctl.py validate
python3 tools/projectctl.py sync-index
```

如果启用了飞书，同步远程状态：

```bash
python3 tools/projectctl.py sync-lark
```

## 7. Git 管理
- 远程仓库：https://github.com/crry00/3DV
- 项目级 git 仓库以当前根目录为边界。
- 不把 `.project-system/project.env`、本地缓存、密钥、账号 token 提交进仓库。
- 可以使用多个 agent 并行处理不同任务，但每个 agent 必须维护对应任务 Markdown，并在任务状态变化后运行 `sync-index`。
