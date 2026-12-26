"""Behavior tests for assets/design/tasks.py, run the way a project runs it."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "design"
CONFIG = {
    "board": "TRAIN",
    "features": ["对战", "地宫"],
    "crafts": ["策划", "程序"],
    "categories": [
        {"letter": "C", "dir": "03-combat", "name": "战斗系统", "scope": "规则和数值"},
        {"letter": "H", "dir": "08-art", "name": "美术", "scope": "场景和特效"},
    ],
}
PAGE = """---
features: [对战]
crafts: [策划, 程序]
board: TRAIN-37
---
# C01 重招可以撤回

## 做完后能看到什么

回放里能看到撤回。
"""


class TasksTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.design = Path(temp.name) / "design"
        shutil.copytree(TEMPLATE, self.design, ignore=shutil.ignore_patterns("__pycache__"))
        self.configure()
        self.write("03-combat/C01-cancel.md", PAGE)

    def configure(self, **changes):
        self.write("tasks.json", json.dumps({**CONFIG, **changes}, ensure_ascii=False))

    def write(self, path, text):
        target = self.design / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def run_tool(self, *args):
        done = subprocess.run(
            [sys.executable, str(self.design / "tasks.py"), *args], capture_output=True, text=True, encoding="utf-8"
        )
        self.assertNotIn("Traceback", done.stderr)
        return done.returncode, done.stdout + done.stderr

    def assert_fails(self, *fragments):
        code, output = self.run_tool()
        self.assertEqual(code, 1, output)
        for fragment in fragments:
            self.assertIn(fragment, output)

    def index(self):
        return (self.design / "README.md").read_text(encoding="utf-8")

    def test_template_passes_untouched(self):
        shutil.rmtree(self.design)
        shutil.copytree(TEMPLATE, self.design)
        self.assertEqual(self.run_tool("--check")[0], 0)

    def test_generates_index_with_full_title(self):
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("[03 战斗系统 · C01 重招可以撤回](03-combat/C01-cancel.md)", self.index())
        self.assertIn("TRAIN-37", self.index())
        self.assertEqual(self.run_tool("--check")[0], 0)

    def test_keeps_handwritten_readme_text(self):
        self.write("README.md", "前言\n<!-- tasks:start -->\n旧\n<!-- tasks:end -->\n后记\n")
        self.run_tool()
        self.assertTrue(self.index().startswith("前言\n"))
        self.assertTrue(self.index().endswith("\n后记\n"))
        self.assertNotIn("旧", self.index())

    def test_check_reports_stale_index_without_writing(self):
        before = self.index()
        code, output = self.run_tool("--check")
        self.assertEqual(code, 1)
        self.assertIn("总表", output)
        self.assertEqual(self.index(), before)

    def test_errors_leave_index_untouched(self):
        before = self.index()
        self.write("03-combat/C02-x.md", PAGE)
        self.run_tool()
        self.assertEqual(self.index(), before)

    def test_missing_markers(self):
        self.write("README.md", "没有标记\n")
        self.assert_fails("tasks:start")

    def test_duplicate_code(self):
        self.write("03-combat/C01-other.md", PAGE)
        self.assert_fails("C01", "C01-cancel.md", "C01-other.md")

    def test_retired_page_still_owns_its_code(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("board: TRAIN-37", "retired: 并入 C02"))
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("作废：并入 C02", self.index())
        self.write("03-combat/C01-again.md", PAGE)
        self.assert_fails("C01-again.md")

    def test_wrong_directory(self):
        self.write("08-art/C02-x.md", PAGE.replace("C01", "C02"))
        self.assert_fails("C02-x.md", "03-combat/")

    def test_bad_file_name(self):
        self.write("03-combat/notes.md", PAGE)
        self.assert_fails("notes.md")

    def test_category_readme_is_not_a_task(self):
        self.write("03-combat/README.md", "说明\n")
        self.assertEqual(self.run_tool()[0], 0)

    def test_unlisted_category_directory(self):
        self.write("09-sound/L01-x.md", PAGE.replace("C01", "L01"))
        self.assert_fails("09-sound", "tasks.json")

    def test_heading_must_match_file(self):
        self.write("03-combat/C02-x.md", PAGE)
        self.assert_fails("C02-x.md", "# C02")

    def test_title_rejects_priority_and_board_key(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("# C01 ", "# C01 P0 "))
        self.assert_fails("优先级")
        self.write("03-combat/C01-cancel.md", PAGE.replace("撤回\n\n##", "撤回 · TRAIN-37\n\n##"))
        self.assert_fails("TRAIN-37", "board")

    def test_title_allows_other_hyphenated_names(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("重招可以撤回", "接入 GPT-5"))
        self.assertEqual(self.run_tool()[0], 0)

    def test_unknown_tag_lists_allowed_words(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("[对战]", "[战斗]"))
        self.assert_fails("战斗", "对战、地宫")

    def test_feature_is_required_and_everything_is_allowed(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("[对战]", "[]"))
        self.assert_fails("features")
        self.write("03-combat/C01-cancel.md", PAGE.replace("[对战]", "[全部]"))
        self.assertEqual(self.run_tool()[0], 0)

    def test_board_owns_status_and_priority(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("board:", "status: done\nboard:"))
        self.assert_fails("status", "看板")

    def test_priority_waits_on_page_until_board_entry_exists(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("board: TRAIN-37", "priority: P1"))
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("P1，待建条目", self.index())
        self.write("03-combat/C01-cancel.md", PAGE.replace("board: TRAIN-37", "priority: 高"))
        self.assert_fails("高", "P0")
        self.write("03-combat/C01-cancel.md", PAGE.replace("board:", "priority: P1\nboard:"))
        self.assert_fails("priority", "看板")

    def test_without_board_page_owns_status_and_priority(self):
        self.configure(board=None)
        self.write("03-combat/C01-cancel.md", PAGE.replace("board: TRAIN-37", "priority: P1\nstatus: todo"))
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("P1", self.index())
        self.write("03-combat/C01-cancel.md", PAGE.replace("board: TRAIN-37", "priority: P1\nstatus: 快好了"))
        self.assert_fails("快好了", "in_progress")

    def test_board_key_format_and_uniqueness(self):
        self.write("03-combat/C02-x.md", PAGE.replace("C01", "C02"))
        self.assert_fails("TRAIN-37", "C01", "C02")
        self.write("03-combat/C02-x.md", PAGE.replace("C01", "C02").replace("TRAIN-37", "37"))
        self.assert_fails("TRAIN-")

    def test_unknown_field(self):
        self.write("03-combat/C01-cancel.md", PAGE.replace("board:", "owner: 我\nboard:"))
        self.assert_fails("owner")

    def test_missing_frontmatter(self):
        self.write("03-combat/C01-cancel.md", "# C01 重招可以撤回\n")
        self.assert_fails("C01-cancel.md", "---")

    def test_broken_relative_link(self):
        self.write("research/note.md", "[有](../03-combat/C01-cancel.md#x) `[码](no.md)` [网](https://a.b)\n")
        self.assertEqual(self.run_tool()[0], 0)
        self.write("research/note.md", "\n[无](missing.md)\n")
        self.assert_fails("research/note.md:2", "missing.md")

    def test_missing_done_section_only_warns(self):
        self.write("03-combat/C01-cancel.md", PAGE.split("\n## ")[0] + "\n")
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("做完后能看到什么", output)

    def test_bad_config(self):
        categories = [*CONFIG["categories"], {"letter": "C", "dir": "03-x", "name": "重复", "scope": ""}]
        self.configure(categories=categories)
        self.assert_fails("字母 C", "编号 03")
        self.write("tasks.json", "{")
        self.assert_fails("tasks.json")


if __name__ == "__main__":
    unittest.main()
