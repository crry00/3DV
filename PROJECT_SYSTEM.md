# 3DV 项目完成系统

这个系统解决三个问题：

1. 任务有清晰状态和验收标准。
2. 模糊需求不再写进 `TODO.md`，而是进入可远程回答的问题队列。
3. 完成记录能沉淀在每个任务目录中，方便后续接手、归档和提交。

## 常用命令

查看状态：

```bash
python3 tools/projectctl.py status
```

生成 `TODO.md` 和 `FINISH.md`：

```bash
python3 tools/projectctl.py sync-index
```

`TODO.md` 只显示未完成任务；已完成或已归档任务会从 TODO 视图移除，并保留在 `FINISH.md`。

校验系统数据：

```bash
python3 tools/projectctl.py validate
```

创建需要用户回答的问题：

```bash
python3 tools/projectctl.py ask \
  --task realsense_depth_estimation \
  --blocking-level blocking \
  --question "单目深度模型优先选择轻量实时模型，还是优先选择精度更高的大模型？" \
  --context "模型选择会影响部署环境、显存需求、实时性和验收指标。" \
  --option "A. 轻量实时优先" \
  --option "B. 精度优先" \
  --recommended "A. 先完成可实机运行闭环，再做精度增强。" \
  --default "若 24 小时无回答，默认采用 A。"
```

本地兜底回答：

```bash
python3 tools/projectctl.py answer-local \
  --question-id <question_id> \
  --answer "选择：A。优先完成实时可运行闭环。"
```

应用回答：

```bash
python3 tools/projectctl.py apply-answers
```

标记完成：

```bash
python3 tools/projectctl.py finish-task \
  --task-id realsense_slam \
  --evidence "realsense_slam/docs/05_validation_report.md" \
  --doc-summary "完成了 RealSense SLAM 配置、验证和文档归档。"
```

## 飞书接入

飞书接入有两种方式。

当前项目约定使用 `user` 身份。项目本地配置文件是 `.project-system/project.env`，该文件已被 `.gitignore` 忽略。

用户身份至少需要这些 Base 相关授权：

- `base:app:create`
- `base:app:read`
- `base:table:create`
- `base:table:read`
- `base:field:create`
- `base:field:read`
- `base:record:create`
- `base:record:read`
- `base:record:update`

### 方式一：已有 Base

把 `.project-system/config.example.env` 复制为 `.project-system/project.env`，填写：

```bash
PROJECT_LARK_BASE_TOKEN=<base_token>
PROJECT_LARK_TASKS_TABLE=Tasks
PROJECT_LARK_QUESTIONS_TABLE=Questions
PROJECT_LARK_IDENTITY=user
```

然后创建或检查表结构：

```bash
python3 tools/projectctl.py setup-lark
python3 tools/projectctl.py sync-lark
```

### 方式二：脚本创建 Base

需要 `lark-cli` 已完成认证：

```bash
python3 tools/projectctl.py setup-lark --create-base --name "3DV 项目完成系统"
```

脚本会创建 `Tasks` 和 `Questions` 两张表，并把生成的 base token 写入 `.project-system/project.env`。之后运行：

```bash
python3 tools/projectctl.py sync-lark
```

## 远程回答流程

1. AI 运行 `ask` 创建问题。
2. 问题同步到飞书 `Questions` 表。
3. 你远程打开飞书，在 `回答` 字段写决定，把 `状态` 改成 `answered` 或 `已回答`。
4. AI 运行 `apply-answers`，回答会写入任务 Markdown 的 `决策记录`。
5. `TODO.md` 自动更新阻塞状态。

## 完成文档要求

项目级任务不能只改状态。标记 `finished` 前，对应任务 Markdown 必须补齐：

- `## 验证结果`
- `## 复现与交付物`
- `## 完成总结`

`finish-task` 会检查这些内容，并要求至少提供一个 `--evidence`。

## 文件分工

| 文件 | 用途 |
| --- | --- |
| `RULE.md` | agent 必须遵守的项目规则 |
| `TODO.md` | 自动生成的任务看板 |
| `FINISH.md` | 自动生成的完成归档 |
| `.project-system/tasks.json` | 任务事实源 |
| `.project-system/questions.json` | 本地问题缓存 |
| `.project-system/lark_schema.md` | 飞书表结构说明 |
| `tools/projectctl.py` | 自动化控制脚本 |
