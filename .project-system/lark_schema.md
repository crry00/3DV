# 飞书 Base 结构

本项目使用飞书多维表格作为远程问题队列。仓库内 `.project-system/tasks.json` 和 `.project-system/questions.json` 是本地缓存；飞书用于远程回答和通知，不是唯一事实源。

本项目默认使用 `user` 身份。创建 Base、建表、同步任务和问题至少需要：

- `base:app:create`
- `base:app:read`
- `base:table:create`
- `base:table:read`
- `base:field:create`
- `base:field:read`
- `base:record:create`
- `base:record:read`
- `base:record:update`

## 表一：Tasks

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| 任务ID | 文本 | 稳定任务标识，例如 `realsense_slam` |
| 标题 | 文本 | 任务目标摘要 |
| 状态 | 单选 | `todo`、`clarifying`、`ready`、`in_progress`、`blocked_user`、`verifying`、`finished`、`archived` |
| 优先级 | 单选 | `P0`、`P1`、`P2`、`P3` |
| 任务文档 | 文本 | 仓库内 Markdown 路径 |
| 验收标准 | 文本 | 多行验收标准 |
| 下一步 | 文本 | 当前最小下一步 |
| 阻塞问题数 | 数字 | 当前未回答的阻塞问题数量 |
| 更新时间 | 文本 | 本地更新时间 |

## 表二：Questions

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| 问题ID | 文本 | 稳定问题标识 |
| 任务ID | 文本 | 关联任务 |
| 状态 | 单选 | `open`、`answered`、`applied`、`stale`，也接受用户填 `已回答` |
| 阻塞级别 | 单选 | `blocking`、`nonblocking`、`note` |
| 问题 | 文本 | AI 需要用户决定的问题 |
| 上下文 | 文本 | 为什么这个问题影响执行 |
| 选项 | 文本 | 选项列表 |
| 推荐 | 文本 | AI 推荐选项 |
| 默认策略 | 文本 | 超时或同类问题默认动作 |
| 回答 | 文本 | 用户远程填写的答案 |
| 回答时间 | 文本 | 用户填写或 AI 拉取时补齐 |
| 应用时间 | 文本 | AI 把答案写回任务文档的时间 |
| 本地路径 | 文本 | 相关任务文档路径 |

## 用户回答约定

远程回答只需要改 `Questions` 表：

1. 在 `回答` 字段写决定。
2. 把 `状态` 改为 `answered` 或 `已回答`。
3. 可选填写 `回答时间`。

推荐回答格式：

```text
选择：B
补充约束：优先保证实机可运行，性能优化放到第二阶段
验收标准：能保存结果、日志和对比图
默认规则：以后同类问题按这个处理
```
