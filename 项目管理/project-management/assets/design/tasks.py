#!/usr/bin/env python3
"""检查本目录的任务页，并生成 README.md 里的总表。

用法：
  python3 tasks.py           检查，通过后更新总表
  python3 tasks.py --check   只检查不写文件，给提交前检查和 CI 用

有错误时退出码是 1，每条报错都写明怎么改。类别、标签和看板前缀在 tasks.json。
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
START, END = "<!-- tasks:start -->", "<!-- tasks:end -->"
EVERY_FEATURE = "全部"
PRIORITIES = ["P0", "P1", "P2"]
STATUSES = ["todo", "in_progress", "in_review", "blocked", "done"]
FIELDS = {"features", "crafts", "board", "priority", "status", "retired"}
DONE_HEADING = "## 做完后能看到什么"

PAGE_NAME = re.compile(r"([A-Z]\d{2,})-[a-z0-9-]+\.md")
FRONTMATTER = re.compile(r"---\n(.*?)\n---\n(.*)", re.DOTALL)
CODE = re.compile(r"^```.*?^```|`[^`\n]*`", re.DOTALL | re.MULTILINE)
LINK = re.compile(r"\]\(<?([^)>\s]+)")


class Invalid(Exception):
    """A file that cannot be read well enough to check further."""


@dataclass
class Task:
    path: Path
    code: str
    title: str
    category: Dict[str, str]
    meta: Dict[str, Any]
    body: str

    @property
    def where(self) -> str:
        return self.path.relative_to(ROOT).as_posix()

    @property
    def full_title(self) -> str:
        return f"{self.category['dir'][:2]} {self.category['name']} · {self.code} {self.title}"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def repeated(values: List[str]) -> List[str]:
    return sorted({value for value in values if values.count(value) > 1})


def load_config() -> Dict[str, Any]:
    try:
        config = json.loads(read(ROOT / "tasks.json"))
        categories = config["categories"]
        letters = [c["letter"] for c in categories]
        numbers = [c["dir"][:2] for c in categories]
        bad = [c["dir"] for c in categories if not (c["name"] and re.fullmatch(r"\d\d-[a-z0-9-]+", c["dir"]))]
        bad += [letter for letter in letters if not re.fullmatch(r"[A-HJ-NP-Z]", letter)]
        config["board"], config["features"], config["crafts"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Invalid(f"tasks.json：读不了或缺字段（{error!r}）") from error
    problems = [f"字母 {x} 用了两次" for x in repeated(letters)] + [f"编号 {x} 用了两次" for x in repeated(numbers)]
    problems += [f"“{x}”不合格式：目录写成 03-combat，字母用 I、O 以外的一个大写字母" for x in bad]
    if problems:
        raise Invalid("tasks.json：" + "；".join(problems))
    return config


def parse_meta(block: str) -> Dict[str, Any]:
    """Parses the `key: value` and `key: [a, b]` subset of YAML used by task pages."""
    meta: Dict[str, Any] = {}
    for line in filter(str.strip, block.splitlines()):
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith("["):
            meta[key.strip()] = [item.strip() for item in value.strip("[]").split(",") if item.strip()]
        else:
            meta[key.strip()] = value
    return meta


def load_task(path: Path, category: Dict[str, str]) -> Task:
    where = path.relative_to(ROOT).as_posix()
    name = PAGE_NAME.fullmatch(path.name)
    if not name:
        raise Invalid(f"{where}：文件名要写成 {category['letter']}01-short-name.md")
    code = name.group(1)
    page = FRONTMATTER.fullmatch(read(path))
    if not page:
        raise Invalid(f"{where}：开头缺少用 --- 包住的 features、crafts 等字段")
    body = page.group(2).lstrip("\n")
    heading = re.match(rf"# {code} (\S.*)", body)
    if not heading:
        raise Invalid(f"{where}：第一行标题要写成“# {code} 一句话说清要改什么”")
    return Task(path, code, heading.group(1).strip(), category, parse_meta(page.group(1)), body)


def check_task(task: Task, config: Dict[str, Any], by_letter: Dict[str, str]) -> List[str]:
    board, meta, problems = config["board"], task.meta, []
    if task.code[0] != task.category["letter"]:
        home = by_letter.get(task.code[0])
        problems.append(f"应放在 {home}/" if home else f"字母 {task.code[0]} 不在 tasks.json 的类别里")
    if re.match(r"P\d\b", task.title):
        problems.append("标题里去掉优先级，它会变")
    stray = re.search(rf"\b{board}-\d+", task.title) if board else None
    if stray:
        problems.append(f"标题里去掉 {stray.group()}，写到 board 字段")

    for key in sorted(set(meta) - FIELDS):
        problems.append(f"不认识的字段 {key}，可用：{'、'.join(sorted(FIELDS))}")
    for key, extra in (("features", [EVERY_FEATURE]), ("crafts", [])):
        words = meta.get(key) or []
        if not isinstance(words, list):
            problems.append(f"{key} 要写成 [词, 词]")
            continue
        for word in words:
            if word not in config[key] + extra:
                problems.append(f"{key} 里的“{word}”不在固定用词里：{'、'.join(config[key] + extra)}")
    if not meta.get("features"):
        problems.append("features 至少写一个")

    if "retired" in meta:
        return problems + ([] if meta["retired"] else ["retired 要写作废原因"])
    if board:
        # Until the board entry exists, the page is the only place that can hold the priority.
        moved = ("priority", "status") if meta.get("board") else ("status",)
        problems += [f"去掉 {key}，它只记在看板上" for key in moved if key in meta]
        if "priority" in meta and meta["priority"] not in PRIORITIES:
            problems.append(f"priority 现在是“{meta['priority']}”，只能是 {'、'.join(PRIORITIES)}")
        if meta.get("board") and not re.fullmatch(rf"{board}-\d+", str(meta["board"])):
            problems.append(f"board 要写成 {board}-数字")
    else:
        for key, allowed in (("priority", PRIORITIES), ("status", STATUSES)):
            if meta.get(key) not in allowed:
                problems.append(f"{key} 现在是“{meta.get(key, '空')}”，只能是 {'、'.join(allowed)}")
    return problems


def check_unique(tasks: List[Task]) -> List[str]:
    problems = []
    for label, key in (("编号", lambda t: t.code), ("看板编号", lambda t: t.meta.get("board"))):
        for value in repeated([key(t) for t in tasks if key(t)]):
            owners = "、".join(t.where for t in tasks if key(t) == value)
            problems.append(f"{label} {value} 被用了多次：{owners}。后加的那条换一个")
    return problems


def check_links() -> List[str]:
    problems = []
    for path in sorted(ROOT.rglob("*.md")):
        text = CODE.sub(lambda code: "\n" * code.group().count("\n"), read(path))
        for number, line in enumerate(text.splitlines(), 1):
            for target in LINK.findall(line):
                if re.match(r"[a-zA-Z][\w+.-]*:|[#/]", target):
                    continue
                if not (path.parent / unquote(target.split("#")[0])).exists():
                    problems.append(f"{path.relative_to(ROOT).as_posix()}:{number}：链接的文件不存在：{target}")
    return problems


def render(tasks: List[Task], config: Dict[str, Any]) -> str:
    def row(*cells: str) -> str:
        return "| " + " | ".join(cell.replace("|", "\\|") or "—" for cell in cells) + " |"

    def progress(task: Task) -> str:
        if "retired" in task.meta:
            return f"作废：{task.meta['retired']}"
        if not config["board"]:
            return f"{task.meta['priority']} {task.meta['status']}"
        return task.meta.get("board") or (f"{task.meta['priority']}，待建条目" if "priority" in task.meta else "")

    lines = ["由 `tasks.py` 生成，不要手改。", "", row("类别", "字母", "目录", "放什么", "条数"), row(*["---"] * 5)]
    for c in config["categories"]:
        count = sum(t.category is c and "retired" not in t.meta for t in tasks)
        lines.append(row(f"{c['dir'][:2]} {c['name']}", c["letter"], f"`{c['dir']}/`", c.get("scope", ""), str(count)))
    lines += ["", row("任务", "功能", "工种", "看板" if config["board"] else "进度"), row(*["---"] * 4)]
    for t in tasks:
        tags = ("、".join(t.meta.get(key) or []) for key in ("features", "crafts"))
        lines.append(row(f"[{t.full_title}]({t.where})", *tags, progress(t)))
    return "\n".join(lines)


def updated_readme(readme: str, index: str) -> Optional[str]:
    """Returns the README with a fresh index, or None when the markers are missing."""
    before, start, rest = readme.partition(START)
    _, end, after = rest.partition(END)
    return f"{before}{START}\n{index}\n{END}{after}" if start and end else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="只检查，不写文件")
    check_only = parser.parse_args().check
    try:
        config = load_config()
    except Invalid as error:
        print(error)
        return 1

    errors: List[str] = []
    tasks: List[Task] = []
    by_dir = {c["dir"]: c for c in config["categories"]}
    by_letter = {c["letter"]: c["dir"] for c in config["categories"]}
    for folder in sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"\d\d-", p.name)):
        if folder.name not in by_dir:
            errors.append(f"{folder.name}/：不在 tasks.json 的类别里")
            continue
        for path in sorted(p for p in folder.glob("*.md") if p.name != "README.md"):
            try:
                tasks.append(load_task(path, by_dir[folder.name]))
            except Invalid as error:
                errors.append(str(error))

    for task in tasks:
        errors += [f"{task.where}：{problem}" for problem in check_task(task, config, by_letter)]
        if "retired" not in task.meta and DONE_HEADING not in task.body:
            print(f"提醒 {task.where}：没有“{DONE_HEADING}”一节")
    errors += check_unique(tasks) + check_links()

    readme = ROOT / "README.md"
    if not errors:
        current = read(readme) if readme.exists() else ""
        fresh = updated_readme(current, render(tasks, config))
        if fresh is None:
            errors.append(f"README.md：放总表的位置要有 {START} 和 {END} 两行")
        elif fresh != current and check_only:
            errors.append("README.md：总表过期了，运行不带参数的 tasks.py 更新")
        elif fresh != current:
            readme.write_text(fresh, encoding="utf-8")
    if errors:
        print("\n".join(errors))
        print(f"共 {len(errors)} 处要改")
        return 1
    print(f"通过：{len(tasks)} 条任务")
    return 0


if __name__ == "__main__":
    sys.exit(main())
