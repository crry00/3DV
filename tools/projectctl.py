#!/usr/bin/env python3
"""Project completion system controller.

This script keeps the repository-local task index, task records, and optional
Lark Base question queue in sync.  It intentionally uses only the Python
standard library so it can run on a fresh remote machine.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SYSTEM_DIR = ROOT / ".project-system"
TASKS_PATH = SYSTEM_DIR / "tasks.json"
QUESTIONS_PATH = SYSTEM_DIR / "questions.json"
LOCAL_ENV_PATH = SYSTEM_DIR / "project.env"

TASKS_TABLE_DEFAULT = "Tasks"
QUESTIONS_TABLE_DEFAULT = "Questions"

TASK_STATUSES = [
    "todo",
    "clarifying",
    "ready",
    "in_progress",
    "blocked_user",
    "verifying",
    "finished",
    "archived",
]

QUESTION_STATUSES = ["open", "answered", "applied", "stale"]
BLOCKING_LEVELS = ["blocking", "nonblocking", "note"]

TASK_FIELDS = {
    "task_id": "任务ID",
    "title": "标题",
    "status": "状态",
    "priority": "优先级",
    "task_doc": "任务文档",
    "acceptance_criteria": "验收标准",
    "current_next_action": "下一步",
    "blocked_question_count": "阻塞问题数",
    "updated_at": "更新时间",
}

QUESTION_FIELDS = {
    "question_id": "问题ID",
    "task_id": "任务ID",
    "status": "状态",
    "blocking_level": "阻塞级别",
    "question": "问题",
    "context": "上下文",
    "options": "选项",
    "recommended_option": "推荐",
    "default_if_no_answer": "默认策略",
    "answer": "回答",
    "answered_at": "回答时间",
    "applied_at": "应用时间",
    "local_path": "本地路径",
}


def now_stamp() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")


def today() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d")


def load_local_env() -> None:
    if not LOCAL_ENV_PATH.exists():
        return
    for raw_line in LOCAL_ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_tasks() -> dict[str, Any]:
    return load_json(TASKS_PATH, {"schema_version": 1, "project": "3DV", "tasks": []})


def save_tasks(data: dict[str, Any]) -> None:
    write_json(TASKS_PATH, data)


def load_questions() -> dict[str, Any]:
    return load_json(QUESTIONS_PATH, {"schema_version": 1, "questions": []})


def save_questions(data: dict[str, Any]) -> None:
    write_json(QUESTIONS_PATH, data)


def escape_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        value = "<br>".join(str(item) for item in value)
    text = str(value).replace("\n", "<br>").replace("|", "\\|")
    return text


def link_for(path: str) -> str:
    if not path:
        return ""
    return f"[{path}]({path})"


def open_question_counts(questions: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for question in questions.get("questions", []):
        if question.get("status") == "open" and question.get("blocking_level") == "blocking":
            task_id = question.get("task_id", "")
            counts[task_id] = counts.get(task_id, 0) + 1
    return counts


def task_by_id(tasks: dict[str, Any], task_id: str) -> dict[str, Any] | None:
    for task in tasks.get("tasks", []):
        if task.get("task_id") == task_id:
            return task
    return None


def question_by_id(questions: dict[str, Any], question_id: str) -> dict[str, Any] | None:
    for question in questions.get("questions", []):
        if question.get("question_id") == question_id:
            return question
    return None


def slugify(value: str, limit: int = 32) -> str:
    value = re.sub(r"[^0-9A-Za-z_\-\u4e00-\u9fff]+", "-", value.strip())
    value = value.strip("-_") or "item"
    return value[:limit].strip("-_") or "item"


def update_blocked_counts(tasks: dict[str, Any], questions: dict[str, Any]) -> None:
    counts = open_question_counts(questions)
    for task in tasks.get("tasks", []):
        task_id = task.get("task_id", "")
        task["blocked_question_count"] = counts.get(task_id, 0)
        if task.get("status") == "blocked_user" and counts.get(task_id, 0) == 0:
            task["status"] = "ready"
            task["current_next_action"] = "已收到阻塞问题回答，继续执行任务。"
            task["updated_at"] = today()


def render_todo(tasks: dict[str, Any], questions: dict[str, Any]) -> str:
    counts = open_question_counts(questions)
    active_tasks = [
        task
        for task in tasks.get("tasks", [])
        if task.get("status") not in {"finished", "archived"}
    ]
    lines = [
        "# TODO",
        "",
        "> 本文件由 `python3 tools/projectctl.py sync-index` 生成，只显示未完成任务。不要在这里回答问题；远程回答请使用飞书 `Questions` 表，本地兜底用 `python3 tools/projectctl.py answer-local`。",
        "",
        "## 任务看板",
        "",
    ]
    if not active_tasks:
        lines.append("暂无未完成任务。")
    else:
        lines.extend(
            [
                "| 任务ID | 状态 | 优先级 | 当前阻塞 | 下一步 | 验收标准 | 任务文档 | 更新时间 |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for task in active_tasks:
            task_id = task.get("task_id", "")
            blocked = counts.get(task_id, 0)
            blocked_text = f"{blocked} 个阻塞问题" if blocked else "-"
            criteria = task.get("acceptance_criteria", [])
            if isinstance(criteria, list):
                criteria_text = "<br>".join(criteria)
            else:
                criteria_text = str(criteria)
            lines.append(
                "| "
                + " | ".join(
                    [
                        escape_cell(task_id),
                        escape_cell(task.get("status", "")),
                        escape_cell(task.get("priority", "")),
                        escape_cell(blocked_text),
                        escape_cell(task.get("current_next_action", "")),
                        escape_cell(criteria_text),
                        escape_cell(link_for(task.get("task_doc", ""))),
                        escape_cell(task.get("updated_at", "")),
                    ]
                )
                + " |"
            )

    open_questions = [
        question for question in questions.get("questions", []) if question.get("status") == "open"
    ]
    lines.extend(["", "## 开放问题", ""])
    if not open_questions:
        lines.append("暂无开放问题。")
    else:
        lines.extend(
            [
                "| 问题ID | 任务ID | 阻塞级别 | 问题 | 推荐 | 默认策略 |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for question in open_questions:
            lines.append(
                "| "
                + " | ".join(
                    [
                        escape_cell(question.get("question_id", "")),
                        escape_cell(question.get("task_id", "")),
                        escape_cell(question.get("blocking_level", "")),
                        escape_cell(question.get("question", "")),
                        escape_cell(question.get("recommended_option", "")),
                        escape_cell(question.get("default_if_no_answer", "")),
                    ]
                )
                + " |"
            )

    lines.extend(
        [
            "",
            "## 状态说明",
            "",
            "- `todo`: 已登记，尚未进入澄清或执行。",
            "- `clarifying`: AI 正在拆解需求，可能会生成非阻塞问题。",
            "- `ready`: 需求足够明确，可以开工。",
            "- `in_progress`: 正在执行。",
            "- `blocked_user`: 有阻塞问题等待用户回答。",
            "- `verifying`: 已完成主要实现，正在验证或整理证据。",
            "- `finished`: 已达到完成标准，等待归档。",
            "- `archived`: 已写入 FINISH 并完成项目级归档。",
            "",
        ]
    )
    return "\n".join(lines)


def render_finish(tasks: dict[str, Any]) -> str:
    finished = [
        task
        for task in tasks.get("tasks", [])
        if task.get("status") in {"finished", "archived"}
    ]
    lines = [
        "# FINISH",
        "",
        "> 本文件由 `python3 tools/projectctl.py sync-index` 生成。只记录已完成或已归档任务。",
        "",
        "## 完成任务",
        "",
    ]
    if not finished:
        lines.append("暂无已完成任务。")
    else:
        lines.extend(
            [
                "| 任务ID | 状态 | 成果文档 | 完成证据 | 更新时间 |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for task in finished:
            evidence = task.get("finish_evidence", [])
            if isinstance(evidence, list):
                evidence_text = "<br>".join(evidence)
            else:
                evidence_text = str(evidence)
            lines.append(
                "| "
                + " | ".join(
                    [
                        escape_cell(task.get("task_id", "")),
                        escape_cell(task.get("status", "")),
                        escape_cell(link_for(task.get("task_doc", ""))),
                        escape_cell(evidence_text),
                        escape_cell(task.get("updated_at", "")),
                    ]
                )
                + " |"
            )
    lines.extend(
        [
            "",
            "## 归档要求",
            "",
            "- 每个完成任务必须在任务 Markdown 中保留目标、关键过程、验证结果、遗留问题和可复现命令。",
            "- 项目级提交前运行 `python3 tools/projectctl.py validate` 和必要的任务验证命令。",
            "- 如果任务已同步到飞书，运行 `python3 tools/projectctl.py sync-lark` 更新远程状态。",
            "",
        ]
    )
    return "\n".join(lines)


def cmd_sync_index(_args: argparse.Namespace) -> int:
    tasks = load_tasks()
    questions = load_questions()
    update_blocked_counts(tasks, questions)
    save_tasks(tasks)
    (ROOT / "TODO.md").write_text(render_todo(tasks, questions), encoding="utf-8")
    (ROOT / "FINISH.md").write_text(render_finish(tasks), encoding="utf-8")
    return 0


def validate_data(tasks: dict[str, Any], questions: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    seen_tasks: set[str] = set()
    for task in tasks.get("tasks", []):
        task_id = task.get("task_id")
        if not task_id:
            errors.append("任务缺少 task_id")
            continue
        if task_id in seen_tasks:
            errors.append(f"重复任务ID: {task_id}")
        seen_tasks.add(task_id)
        if task.get("status") not in TASK_STATUSES:
            errors.append(f"{task_id}: 非法状态 {task.get('status')}")
        doc = task.get("task_doc")
        if not doc:
            errors.append(f"{task_id}: 缺少 task_doc")
        elif not (ROOT / doc).exists():
            errors.append(f"{task_id}: 任务文档不存在 {doc}")
        elif task.get("status") in {"finished", "archived"}:
            text = (ROOT / doc).read_text(encoding="utf-8")
            if not section_has_content(text, "完成总结"):
                errors.append(f"{task_id}: 已完成任务必须在 {doc} 补充 `## 完成总结`")
            if not section_has_content(text, "验证结果"):
                errors.append(f"{task_id}: 已完成任务必须在 {doc} 补充 `## 验证结果`")
            evidence = task.get("finish_evidence") or []
            if not evidence:
                errors.append(f"{task_id}: 已完成任务必须记录 finish_evidence")

    seen_questions: set[str] = set()
    for question in questions.get("questions", []):
        question_id = question.get("question_id")
        if not question_id:
            errors.append("问题缺少 question_id")
            continue
        if question_id in seen_questions:
            errors.append(f"重复问题ID: {question_id}")
        seen_questions.add(question_id)
        task_id = question.get("task_id")
        if task_id not in seen_tasks:
            errors.append(f"{question_id}: 关联了不存在的任务 {task_id}")
        if question.get("status") not in QUESTION_STATUSES:
            errors.append(f"{question_id}: 非法问题状态 {question.get('status')}")
        if question.get("blocking_level") not in BLOCKING_LEVELS:
            errors.append(f"{question_id}: 非法阻塞级别 {question.get('blocking_level')}")
    return errors


def section_has_content(text: str, heading: str) -> bool:
    pattern = re.compile(rf"^##\s+{re.escape(heading)}\s*$", re.MULTILINE)
    match = pattern.search(text)
    if not match:
        return False
    rest = text[match.end() :]
    next_heading = re.search(r"^##\s+", rest, re.MULTILINE)
    section = rest[: next_heading.start()] if next_heading else rest
    cleaned = "\n".join(
        line.strip()
        for line in section.splitlines()
        if line.strip() and "待补充" not in line and "待验证" not in line and line.strip() != "暂无。"
    )
    return bool(cleaned)


def cmd_validate(_args: argparse.Namespace) -> int:
    tasks = load_tasks()
    questions = load_questions()
    errors = validate_data(tasks, questions)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("OK: project system data is valid.")
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    tasks = load_tasks()
    questions = load_questions()
    counts = open_question_counts(questions)
    print("Tasks")
    for task in tasks.get("tasks", []):
        task_id = task.get("task_id", "")
        print(
            f"- {task_id}: {task.get('status')} "
            f"priority={task.get('priority')} blocked={counts.get(task_id, 0)}"
        )
    open_questions = [q for q in questions.get("questions", []) if q.get("status") == "open"]
    print(f"\nOpen questions: {len(open_questions)}")
    for question in open_questions:
        print(f"- {question.get('question_id')} [{question.get('task_id')}]: {question.get('question')}")
    return 0


def require_task(tasks: dict[str, Any], task_id: str) -> dict[str, Any]:
    task = task_by_id(tasks, task_id)
    if task is None:
        raise SystemExit(f"Unknown task_id: {task_id}")
    return task


def new_question_id(task_id: str, question: str) -> str:
    stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    return f"Q-{stamp}-{slugify(task_id, 24)}-{slugify(question, 24)}"


def cmd_ask(args: argparse.Namespace) -> int:
    tasks = load_tasks()
    questions = load_questions()
    task = require_task(tasks, args.task)
    question_id = args.question_id or new_question_id(args.task, args.question)
    if question_by_id(questions, question_id):
        raise SystemExit(f"Question already exists: {question_id}")

    question = {
        "question_id": question_id,
        "task_id": args.task,
        "status": "open",
        "blocking_level": args.blocking_level,
        "question": args.question,
        "context": args.context or "",
        "options": args.option or [],
        "recommended_option": args.recommended or "",
        "default_if_no_answer": args.default or "",
        "answer": "",
        "answered_at": "",
        "applied_at": "",
        "created_at": now_stamp(),
        "local_path": task.get("task_doc", ""),
    }
    questions.setdefault("questions", []).append(question)
    if args.blocking_level == "blocking":
        task["status"] = "blocked_user"
        task["current_next_action"] = f"等待回答 {question_id}"
    elif task.get("status") == "todo":
        task["status"] = "clarifying"
    task["updated_at"] = today()
    update_blocked_counts(tasks, questions)
    save_tasks(tasks)
    save_questions(questions)
    cmd_sync_index(args)

    if not args.no_lark:
        maybe_push_question(question)
    print(f"Created question: {question_id}")
    return 0


def cmd_answer_local(args: argparse.Namespace) -> int:
    questions = load_questions()
    question = question_by_id(questions, args.question_id)
    if question is None:
        raise SystemExit(f"Unknown question_id: {args.question_id}")
    question["answer"] = args.answer
    question["answered_at"] = now_stamp()
    question["status"] = "answered"
    save_questions(questions)
    cmd_sync_index(args)
    print(f"Answered locally: {args.question_id}")
    return 0


def ensure_decision_section(path: Path) -> str:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if "## 决策记录" not in text:
        if text and not text.endswith("\n"):
            text += "\n"
        text += "\n## 决策记录\n\n"
    return text


def append_decision(task: dict[str, Any], question: dict[str, Any]) -> bool:
    doc = task.get("task_doc", "")
    if not doc:
        return False
    path = ROOT / doc
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ensure_decision_section(path)
    question_id = question.get("question_id", "")
    if question_id in text:
        return False
    options = question.get("options") or []
    options_text = "；".join(options) if isinstance(options, list) else str(options)
    block = [
        f"### {today()} {question_id}",
        "",
        f"- 问题：{question.get('question', '')}",
        f"- 背景：{question.get('context', '') or '无'}",
        f"- 可选项：{options_text or '无'}",
        f"- 推荐：{question.get('recommended_option', '') or '无'}",
        f"- 回答：{question.get('answer', '')}",
        f"- 应用时间：{now_stamp()}",
        "",
    ]
    if not text.endswith("\n"):
        text += "\n"
    text += "\n".join(block)
    path.write_text(text, encoding="utf-8")
    return True


def cmd_apply_answers(args: argparse.Namespace) -> int:
    if not args.no_lark:
        pull_lark_answers()

    tasks = load_tasks()
    questions = load_questions()
    applied = 0
    for question in questions.get("questions", []):
        if question.get("status") != "answered" or question.get("applied_at"):
            continue
        task = task_by_id(tasks, question.get("task_id", ""))
        if task is None:
            continue
        append_decision(task, question)
        question["applied_at"] = now_stamp()
        question["status"] = "applied"
        task["updated_at"] = today()
        applied += 1
        if not args.no_lark:
            maybe_push_question(question)
    update_blocked_counts(tasks, questions)
    save_tasks(tasks)
    save_questions(questions)
    cmd_sync_index(args)
    print(f"Applied answers: {applied}")
    return 0


def cmd_new_task(args: argparse.Namespace) -> int:
    tasks = load_tasks()
    questions = load_questions()
    if task_by_id(tasks, args.task_id):
        raise SystemExit(f"Task already exists: {args.task_id}")
    doc = args.doc or f"{args.task_id}/README.md"
    task = {
        "task_id": args.task_id,
        "title": args.title,
        "status": args.status,
        "priority": args.priority,
        "task_doc": doc,
        "acceptance_criteria": args.acceptance or [],
        "current_next_action": args.next_action or "等待需求澄清或排期。",
        "blocked_question_count": 0,
        "created_at": today(),
        "updated_at": today(),
        "finish_evidence": [],
    }
    tasks.setdefault("tasks", []).append(task)
    path = ROOT / doc
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_task_doc(task), encoding="utf-8")
    save_tasks(tasks)
    update_blocked_counts(tasks, questions)
    save_tasks(tasks)
    cmd_sync_index(args)
    print(f"Created task: {args.task_id}")
    return 0


def render_task_doc(task: dict[str, Any]) -> str:
    criteria = task.get("acceptance_criteria") or []
    criteria_lines = "\n".join(f"- {item}" for item in criteria) if criteria else "- 待补充"
    return "\n".join(
        [
            f"# {task.get('title', task.get('task_id', 'Task'))}",
            "",
            "## 任务元信息",
            "",
            f"- 任务ID：{task.get('task_id', '')}",
            f"- 状态：{task.get('status', '')}",
            f"- 优先级：{task.get('priority', '')}",
            f"- 创建时间：{task.get('created_at', today())}",
            "",
            "## 目标",
            "",
            task.get("title", "待补充"),
            "",
            "## 验收标准",
            "",
            criteria_lines,
            "",
            "## 当前计划",
            "",
            f"- 下一步：{task.get('current_next_action', '待补充')}",
            "",
            "## 执行记录",
            "",
            "- 待记录",
            "",
            "## 验证结果",
            "",
            "- 待验证",
            "",
            "## 复现与交付物",
            "",
            "- 待补充",
            "",
            "## 完成总结",
            "",
            "- 待任务完成时补充",
            "",
            "## 决策记录",
            "",
            "暂无。",
            "",
            "## 遗留问题",
            "",
            "- 待补充",
            "",
        ]
    )


def cmd_finish_task(args: argparse.Namespace) -> int:
    tasks = load_tasks()
    questions = load_questions()
    task = require_task(tasks, args.task_id)
    doc = task.get("task_doc", "")
    if not doc:
        raise SystemExit(f"{args.task_id}: missing task_doc")
    doc_path = ROOT / doc
    if not doc_path.exists():
        raise SystemExit(f"{args.task_id}: task doc does not exist: {doc}")
    if args.doc_summary:
        append_completion_summary(doc_path, args.doc_summary)
    text = doc_path.read_text(encoding="utf-8")
    if not section_has_content(text, "完成总结"):
        raise SystemExit(
            f"{args.task_id}: finish-task requires a completed `## 完成总结` section. "
            "Use --doc-summary or edit the task doc first."
        )
    if not section_has_content(text, "验证结果"):
        raise SystemExit(f"{args.task_id}: finish-task requires a completed `## 验证结果` section.")
    if not args.evidence and not task.get("finish_evidence"):
        raise SystemExit(f"{args.task_id}: finish-task requires at least one --evidence item.")
    task["status"] = "finished"
    task["updated_at"] = today()
    if args.evidence:
        evidence = task.setdefault("finish_evidence", [])
        evidence.extend(args.evidence)
    update_blocked_counts(tasks, questions)
    save_tasks(tasks)
    cmd_sync_index(args)
    if not args.no_lark:
        maybe_push_task(task)
    print(f"Marked finished: {args.task_id}")
    return 0


def append_completion_summary(path: Path, summary: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if "## 完成总结" not in text:
        if text and not text.endswith("\n"):
            text += "\n"
        text += "\n## 完成总结\n\n"
    def replacement(match: re.Match[str]) -> str:
        return f"{match.group(1)}\n### {today()}\n\n{summary.strip()}\n\n"

    text = re.sub(r"(##\s+完成总结\s*\n)", replacement, text, count=1)
    path.write_text(text, encoding="utf-8")


def lark_enabled() -> bool:
    load_local_env()
    return bool(os.environ.get("PROJECT_LARK_BASE_TOKEN")) and bool(shutil.which("lark-cli"))


def lark_identity() -> str:
    load_local_env()
    identity = os.environ.get("PROJECT_LARK_IDENTITY", "").strip()
    if identity in {"", "auto"}:
        return ""
    if identity not in {"user", "bot"}:
        raise SystemExit("PROJECT_LARK_IDENTITY must be empty, auto, user, or bot.")
    return identity


def lark_base_token() -> str:
    load_local_env()
    token = os.environ.get("PROJECT_LARK_BASE_TOKEN", "")
    if not token:
        raise SystemExit(
            "PROJECT_LARK_BASE_TOKEN is not set. Copy .project-system/config.example.env "
            "to .project-system/project.env and fill it, or run setup-lark --create-base."
        )
    return token


def lark_tasks_table() -> str:
    load_local_env()
    return os.environ.get("PROJECT_LARK_TASKS_TABLE", TASKS_TABLE_DEFAULT)


def lark_questions_table() -> str:
    load_local_env()
    return os.environ.get("PROJECT_LARK_QUESTIONS_TABLE", QUESTIONS_TABLE_DEFAULT)


def persist_project_env(base_token: str) -> None:
    values = {
        "PROJECT_LARK_BASE_TOKEN": base_token,
        "PROJECT_LARK_TASKS_TABLE": os.environ.get("PROJECT_LARK_TASKS_TABLE", TASKS_TABLE_DEFAULT),
        "PROJECT_LARK_QUESTIONS_TABLE": os.environ.get("PROJECT_LARK_QUESTIONS_TABLE", QUESTIONS_TABLE_DEFAULT),
        "PROJECT_LARK_IDENTITY": os.environ.get("PROJECT_LARK_IDENTITY", "user"),
    }
    lines = [
        "# Local project automation config. Do not commit this file.",
        *[f"{key}={value}" for key, value in values.items()],
        "",
    ]
    LOCAL_ENV_PATH.write_text("\n".join(lines), encoding="utf-8")


def run_lark(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = ["lark-cli", "base", *args]
    identity = lark_identity()
    if identity:
        cmd.extend(["--as", identity])
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and proc.returncode != 0:
        print(proc.stdout, end="")
        print(proc.stderr, end="", file=sys.stderr)
        raise SystemExit(proc.returncode)
    return proc


def lark_json(args: list[str], check: bool = True) -> Any:
    proc = run_lark(args, check=check)
    output = proc.stdout.strip()
    if not output:
        return {}
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        return {"raw": output}


def iter_records(value: Any) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if isinstance(value, dict):
        if "record_id" in value and "fields" in value:
            records.append(value)
        for child in value.values():
            records.extend(iter_records(child))
    elif isinstance(value, list):
        for child in value:
            records.extend(iter_records(child))
    return records


def iter_tables(value: Any) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    if isinstance(value, dict):
        table_id = value.get("table_id") or value.get("id")
        table_name = value.get("table_name") or value.get("name")
        if table_id and table_name:
            tables.append({"table_id": table_id, "table_name": table_name, **value})
        for child in value.values():
            tables.extend(iter_tables(child))
    elif isinstance(value, list):
        for child in value:
            tables.extend(iter_tables(child))
    return tables


def iter_fields(value: Any) -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    if isinstance(value, dict):
        field_id = value.get("field_id") or value.get("id")
        field_name = value.get("field_name") or value.get("name")
        field_type = value.get("type")
        if field_id and field_name and field_type:
            fields.append({"field_id": field_id, "field_name": field_name, **value})
        for child in value.values():
            fields.extend(iter_fields(child))
    elif isinstance(value, list):
        for child in value:
            fields.extend(iter_fields(child))
    return fields


def cell_to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return "；".join(cell_to_text(item) for item in value if cell_to_text(item))
    if isinstance(value, dict):
        for key in ("text", "name", "value", "email"):
            if key in value:
                return cell_to_text(value[key])
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def lark_record_map(table_id: str, key_field: str, fields: list[str]) -> dict[str, dict[str, Any]]:
    data = lark_json(
        [
            "+record-list",
            "--base-token",
            lark_base_token(),
            "--table-id",
            table_id,
            "--limit",
            "200",
            "--format",
            "json",
            *sum([["--field-id", field] for field in fields], []),
        ],
        check=False,
    )
    mapping: dict[str, dict[str, Any]] = {}
    for record in iter_records(data):
        fields_map = record.get("fields", {})
        key = cell_to_text(fields_map.get(key_field))
        if key:
            mapping[key] = record
    return mapping


def options_to_text(options: Any) -> str:
    if isinstance(options, list):
        return "\n".join(f"- {item}" for item in options)
    return str(options or "")


def task_payload(task: dict[str, Any]) -> dict[str, Any]:
    criteria = task.get("acceptance_criteria") or []
    if isinstance(criteria, list):
        criteria = "\n".join(f"- {item}" for item in criteria)
    return {
        TASK_FIELDS["task_id"]: task.get("task_id", ""),
        TASK_FIELDS["title"]: task.get("title", ""),
        TASK_FIELDS["status"]: task.get("status", ""),
        TASK_FIELDS["priority"]: task.get("priority", ""),
        TASK_FIELDS["task_doc"]: task.get("task_doc", ""),
        TASK_FIELDS["acceptance_criteria"]: criteria,
        TASK_FIELDS["current_next_action"]: task.get("current_next_action", ""),
        TASK_FIELDS["blocked_question_count"]: task.get("blocked_question_count", 0),
        TASK_FIELDS["updated_at"]: task.get("updated_at", ""),
    }


def question_payload(question: dict[str, Any]) -> dict[str, Any]:
    return {
        QUESTION_FIELDS["question_id"]: question.get("question_id", ""),
        QUESTION_FIELDS["task_id"]: question.get("task_id", ""),
        QUESTION_FIELDS["status"]: question.get("status", ""),
        QUESTION_FIELDS["blocking_level"]: question.get("blocking_level", ""),
        QUESTION_FIELDS["question"]: question.get("question", ""),
        QUESTION_FIELDS["context"]: question.get("context", ""),
        QUESTION_FIELDS["options"]: options_to_text(question.get("options", [])),
        QUESTION_FIELDS["recommended_option"]: question.get("recommended_option", ""),
        QUESTION_FIELDS["default_if_no_answer"]: question.get("default_if_no_answer", ""),
        QUESTION_FIELDS["answer"]: question.get("answer", ""),
        QUESTION_FIELDS["answered_at"]: question.get("answered_at", ""),
        QUESTION_FIELDS["applied_at"]: question.get("applied_at", ""),
        QUESTION_FIELDS["local_path"]: question.get("local_path", ""),
    }


def maybe_push_task(task: dict[str, Any]) -> None:
    if not lark_enabled():
        return
    records = lark_record_map(
        lark_tasks_table(),
        TASK_FIELDS["task_id"],
        list(TASK_FIELDS.values()),
    )
    record_id = records.get(task.get("task_id", ""), {}).get("record_id")
    args = [
        "+record-upsert",
        "--base-token",
        lark_base_token(),
        "--table-id",
        lark_tasks_table(),
        "--json",
        json.dumps(task_payload(task), ensure_ascii=False),
    ]
    if record_id:
        args.extend(["--record-id", record_id])
    run_lark(args)


def maybe_push_question(question: dict[str, Any]) -> None:
    if not lark_enabled():
        return
    records = lark_record_map(
        lark_questions_table(),
        QUESTION_FIELDS["question_id"],
        list(QUESTION_FIELDS.values()),
    )
    record = records.get(question.get("question_id", ""))
    record_id = question.get("lark_record_id") or (record or {}).get("record_id")
    args = [
        "+record-upsert",
        "--base-token",
        lark_base_token(),
        "--table-id",
        lark_questions_table(),
        "--json",
        json.dumps(question_payload(question), ensure_ascii=False),
    ]
    if record_id:
        args.extend(["--record-id", record_id])
    result = lark_json(args, check=False)
    records_out = iter_records(result)
    if records_out:
        question["lark_record_id"] = records_out[0].get("record_id", record_id)
        data = load_questions()
        local = question_by_id(data, question.get("question_id", ""))
        if local is not None:
            local["lark_record_id"] = question.get("lark_record_id", "")
            save_questions(data)


def is_answered_status(status: str) -> bool:
    normalized = status.strip().lower()
    return normalized in {"answered", "已回答", "回答完成", "done"}


def pull_lark_answers() -> int:
    if not lark_enabled():
        return 0
    questions = load_questions()
    local_by_id = {q.get("question_id"): q for q in questions.get("questions", [])}
    data = lark_json(
        [
            "+record-list",
            "--base-token",
            lark_base_token(),
            "--table-id",
            lark_questions_table(),
            "--limit",
            "200",
            "--format",
            "json",
            "--field-id",
            QUESTION_FIELDS["question_id"],
            "--field-id",
            QUESTION_FIELDS["status"],
            "--field-id",
            QUESTION_FIELDS["answer"],
            "--field-id",
            QUESTION_FIELDS["answered_at"],
        ],
        check=False,
    )
    updated = 0
    for record in iter_records(data):
        fields = record.get("fields", {})
        question_id = cell_to_text(fields.get(QUESTION_FIELDS["question_id"]))
        if not question_id or question_id not in local_by_id:
            continue
        status = cell_to_text(fields.get(QUESTION_FIELDS["status"]))
        answer = cell_to_text(fields.get(QUESTION_FIELDS["answer"]))
        if not answer or not is_answered_status(status):
            continue
        question = local_by_id[question_id]
        question["answer"] = answer
        question["answered_at"] = cell_to_text(fields.get(QUESTION_FIELDS["answered_at"])) or now_stamp()
        question["status"] = "answered"
        question["lark_record_id"] = record.get("record_id", "")
        updated += 1
    if updated:
        save_questions(questions)
    return updated


def cmd_pull_answers(_args: argparse.Namespace) -> int:
    updated = pull_lark_answers()
    print(f"Pulled answered questions: {updated}")
    return 0


def select_field(name: str, options: list[str]) -> dict[str, Any]:
    hues = ["Blue", "Green", "Orange", "Red", "Purple", "Gray", "Wathet"]
    return {
        "name": name,
        "type": "select",
        "multiple": False,
        "options": [
            {"name": option, "hue": hues[index % len(hues)], "lightness": "Light"}
            for index, option in enumerate(options)
        ],
    }


def text_field(name: str) -> dict[str, Any]:
    return {"name": name, "type": "text"}


def number_field(name: str) -> dict[str, Any]:
    return {"name": name, "type": "number", "style": {"type": "plain", "precision": 0}}


def table_specs() -> dict[str, list[dict[str, Any]]]:
    return {
        TASKS_TABLE_DEFAULT: [
            text_field(TASK_FIELDS["task_id"]),
            text_field(TASK_FIELDS["title"]),
            select_field(TASK_FIELDS["status"], TASK_STATUSES),
            select_field(TASK_FIELDS["priority"], ["P0", "P1", "P2", "P3"]),
            text_field(TASK_FIELDS["task_doc"]),
            text_field(TASK_FIELDS["acceptance_criteria"]),
            text_field(TASK_FIELDS["current_next_action"]),
            number_field(TASK_FIELDS["blocked_question_count"]),
            text_field(TASK_FIELDS["updated_at"]),
        ],
        QUESTIONS_TABLE_DEFAULT: [
            text_field(QUESTION_FIELDS["question_id"]),
            text_field(QUESTION_FIELDS["task_id"]),
            select_field(QUESTION_FIELDS["status"], QUESTION_STATUSES + ["已回答"]),
            select_field(QUESTION_FIELDS["blocking_level"], BLOCKING_LEVELS),
            text_field(QUESTION_FIELDS["question"]),
            text_field(QUESTION_FIELDS["context"]),
            text_field(QUESTION_FIELDS["options"]),
            text_field(QUESTION_FIELDS["recommended_option"]),
            text_field(QUESTION_FIELDS["default_if_no_answer"]),
            text_field(QUESTION_FIELDS["answer"]),
            text_field(QUESTION_FIELDS["answered_at"]),
            text_field(QUESTION_FIELDS["applied_at"]),
            text_field(QUESTION_FIELDS["local_path"]),
        ],
    }


def cmd_setup_lark(args: argparse.Namespace) -> int:
    load_local_env()
    if args.create_base:
        create_args = ["+base-create", "--name", args.name, "--time-zone", "Asia/Shanghai"]
        if args.folder_token:
            create_args.extend(["--folder-token", args.folder_token])
        result = lark_json(create_args)
        token = find_base_token(result)
        if token:
            os.environ["PROJECT_LARK_BASE_TOKEN"] = token
            persist_project_env(token)
            url = find_base_url(result)
            print("Created Lark Base and saved token to .project-system/project.env.")
            if url:
                print(f"Base URL: {url}")
        else:
            print("Could not auto-detect base token. Put it in .project-system/project.env.")

    token = lark_base_token()
    existing = lark_json(
        ["+table-list", "--base-token", token, "--limit", "100"],
        check=False,
    )
    existing_names = {
        table.get("table_name") or table.get("name"): table for table in iter_tables(existing)
    }
    for table_name, fields in table_specs().items():
        if table_name in existing_names:
            print(f"Table exists: {table_name}")
            ensure_table_fields(table_name, fields)
            continue
        print(f"Creating table: {table_name}")
        run_lark(
            [
                "+table-create",
                "--base-token",
                token,
                "--name",
                table_name,
                "--fields",
                json.dumps(fields, ensure_ascii=False),
            ]
        )
        ensure_table_fields(table_name, fields)
    print("Lark Base setup finished. Run `python3 tools/projectctl.py sync-lark` next.")
    return 0


def ensure_table_fields(table_name: str, expected_fields: list[dict[str, Any]]) -> None:
    data = lark_json(
        [
            "+field-list",
            "--base-token",
            lark_base_token(),
            "--table-id",
            table_name,
            "--limit",
            "200",
        ],
        check=False,
    )
    existing_names = {
        field.get("field_name") or field.get("name") for field in iter_fields(data)
    }
    for field in expected_fields:
        name = field.get("name")
        if name in existing_names:
            continue
        print(f"Creating field: {table_name}.{name}")
        run_lark(
            [
                "+field-create",
                "--base-token",
                lark_base_token(),
                "--table-id",
                table_name,
                "--json",
                json.dumps(field, ensure_ascii=False),
            ]
        )


def find_base_token(value: Any) -> str:
    if isinstance(value, dict):
        for key in ("app_token", "base_token", "token"):
            if key in value and isinstance(value[key], str) and value[key]:
                return value[key]
        for child in value.values():
            token = find_base_token(child)
            if token:
                return token
    elif isinstance(value, list):
        for child in value:
            token = find_base_token(child)
            if token:
                return token
    return ""


def find_base_url(value: Any) -> str:
    if isinstance(value, dict):
        for key in ("url", "link"):
            if key in value and isinstance(value[key], str) and value[key].startswith("http"):
                return value[key]
        for child in value.values():
            url = find_base_url(child)
            if url:
                return url
    elif isinstance(value, list):
        for child in value:
            url = find_base_url(child)
            if url:
                return url
    return ""


def cmd_sync_lark(_args: argparse.Namespace) -> int:
    if not lark_enabled():
        raise SystemExit("Lark is not configured. Set PROJECT_LARK_BASE_TOKEN first.")
    tasks = load_tasks()
    questions = load_questions()
    update_blocked_counts(tasks, questions)
    save_tasks(tasks)
    pushed_tasks = 0
    for task in tasks.get("tasks", []):
        maybe_push_task(task)
        pushed_tasks += 1
    pushed_questions = 0
    for question in questions.get("questions", []):
        maybe_push_question(question)
        pushed_questions += 1
    print(f"Synced to Lark: tasks={pushed_tasks}, questions={pushed_questions}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="3DV project completion system")
    sub = parser.add_subparsers(dest="command", required=True)

    sync = sub.add_parser("sync-index", help="regenerate TODO.md and FINISH.md")
    sync.set_defaults(func=cmd_sync_index)

    validate = sub.add_parser("validate", help="validate local system data")
    validate.set_defaults(func=cmd_validate)

    status = sub.add_parser("status", help="print local task and question status")
    status.set_defaults(func=cmd_status)

    ask = sub.add_parser("ask", help="create a question for the user")
    ask.add_argument("--task", required=True, help="task_id")
    ask.add_argument("--question", required=True)
    ask.add_argument("--context", default="")
    ask.add_argument("--option", action="append", help="repeat for each option")
    ask.add_argument("--recommended", default="")
    ask.add_argument("--default", default="")
    ask.add_argument("--blocking-level", choices=BLOCKING_LEVELS, default="blocking")
    ask.add_argument("--question-id", default="")
    ask.add_argument("--no-lark", action="store_true")
    ask.set_defaults(func=cmd_ask)

    answer = sub.add_parser("answer-local", help="record an answer without Lark")
    answer.add_argument("--question-id", required=True)
    answer.add_argument("--answer", required=True)
    answer.set_defaults(func=cmd_answer_local)

    apply_answers = sub.add_parser("apply-answers", help="pull and apply answered questions")
    apply_answers.add_argument("--no-lark", action="store_true")
    apply_answers.set_defaults(func=cmd_apply_answers)

    pull = sub.add_parser("pull-answers", help="pull answered questions from Lark only")
    pull.set_defaults(func=cmd_pull_answers)

    new_task = sub.add_parser("new-task", help="create a task and task README")
    new_task.add_argument("--task-id", required=True)
    new_task.add_argument("--title", required=True)
    new_task.add_argument("--priority", default="P2")
    new_task.add_argument("--status", choices=TASK_STATUSES, default="todo")
    new_task.add_argument("--doc", default="")
    new_task.add_argument("--acceptance", action="append")
    new_task.add_argument("--next-action", default="")
    new_task.set_defaults(func=cmd_new_task)

    finish = sub.add_parser("finish-task", help="mark a task finished")
    finish.add_argument("--task-id", required=True)
    finish.add_argument("--evidence", action="append")
    finish.add_argument("--doc-summary", default="")
    finish.add_argument("--no-lark", action="store_true")
    finish.set_defaults(func=cmd_finish_task)

    setup_lark = sub.add_parser("setup-lark", help="create/verify Lark Base tables")
    setup_lark.add_argument("--create-base", action="store_true")
    setup_lark.add_argument("--name", default="3DV 项目完成系统")
    setup_lark.add_argument("--folder-token", default="")
    setup_lark.set_defaults(func=cmd_setup_lark)

    sync_lark = sub.add_parser("sync-lark", help="push local tasks/questions to Lark")
    sync_lark.set_defaults(func=cmd_sync_lark)

    return parser


def main() -> int:
    load_local_env()
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
