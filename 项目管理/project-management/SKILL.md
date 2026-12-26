---
name: project-management
description: 手动触发的项目管理约定。代码按功能建文件夹，任务按专业类别一条一页，进度只记一处，附一个检查任务页并生成总表的脚本。可选用 multica 做看板。
disable-model-invocation: true
---

# 项目管理

代码按**功能**放，任务按**专业类别**放，两者的交叉用**标签**，进度**只记一处**。
项目现有做法不一致时，指出来请负责人定，不自己改。

## 任务

一条任务一页，如 `docs/design/03-combat/C01-cancel-windup.md`：

```markdown
---
features: [对战]
crafts: [策划, 程序]
board: MUL-37
---
# C01 重招可以撤回

## 做完后能看到什么
```

改完任务页就运行，按报错改到通过：

```bash
python3 docs/design/tasks.py
```

它管格式、编号、标签、链接和总表，不用读源码，也不手改总表。开头的字段：

- **用看板**：条目建好前写 `priority: P1`；建好后把它填到看板上，这里换成 `board: MUL-37`。
- **不用看板**：写 `priority` 和 `status`，不写 `board`。
- **作废**：页不删，加 `retired: 原因`。

**由你判断：**

- **归类。** 一条只进一个类别；其实是几门手艺的事就拆成几条。先看最特别的类别，最宽的留到最后。
- **标签。** `features` 是用户会在哪里看到变化，`crafts` 是要谁动手。
- **优先级。** P0 不做则这一版的核心体验立不住，P1 明显变好，P2 可以等。先做哪条只看优先级。
- **验收。** “做完后能看到什么”写能亲眼核对的结果。

新编号取该类别最大的加一。合入主分支才算定，撞号时后合入的改；之后不改、不复用。

## 接入新项目

1. 把本 skill 的 `assets/design/` 整个复制成项目的 `docs/design/`，已有任务目录就复制进去，不覆盖原有 README。
2. 起草 `tasks.json`，**负责人点头后才写入**：
   - `features`：5 到 9 个用户认得的词，和代码的功能文件夹同名。
   - `crafts`：工种，如策划、美术、程序。
   - `categories`：按行业通行分工取 6 到 15 个，如 `{"letter": "C", "dir": "03-combat", "name": "战斗系统", "scope": "规则和数值；不放招式好不好看"}`。只在末尾加，不重排。
   - `board`：看板编号的前缀，如 `"MUL"`；不用看板写 `null`。
3. 把 `tasks.py --check` 接进提交前检查和 CI。
4. 在 `AGENTS.md` 加一行指向 `docs/design/README.md`。项目有 `CLAUDE.md` 时，确认它引入了 `@AGENTS.md`，否则 Claude 读不到。

## 文档

- `AGENTS.md` 只指路，加每次都要守的规矩。
- `docs/product/` 写产品是什么，`docs/design/` 放任务，`docs/design/decisions.md` 记定过什么和为什么，`docs/research/` 放查来的资料。
- 任务做完不挪目录，正文不写进度。

## 代码

- 每个功能一个文件夹，不带产品名。共用部分按层分（规则、画面、界面），不按文件类型分。
- 依赖只从功能指向共用，功能之间不互相引用。用现成 lint 守：JS 用 dependency-cruiser，Python 用 import-linter；已有的违规列为例外，只拦新增。

## 可选：multica 看板

multica 只做管理，不在里面跑 agent。

- **标题**从总表原样复制，如 `03 战斗系统 · C01 重招可以撤回`；描述只放任务页链接。
- **优先级和状态**只填在 multica：P0、P1、P2 对应 urgent、high、medium；等负责人看用 `in_review`，作废用 `cancelled`。
- **标签**和任务页同名。**分支**以看板编号开头，如 `mul-37-cancel-windup`。
- 条目只指派给人，不 @ agent，不建自动任务；改条目的命令带 `--no-start`。这些动作都可能启动 agent。
- 没登录时请负责人登录。
