# APL Stack

APL Stack 是 [AI-Pilot-Lab](https://github.com/AI-Pilot-Lab) 的自制轻技能库。每个技能写清团队在实际项目中反复使用的一种做法或判断。

## 目录约定

技能路径统一为 `<专业领域>/<skill-name>/SKILL.md`。

```text
项目管理/
└── project-management/
    ├── SKILL.md
    ├── agents/openai.yaml
    ├── assets/design/      复制进项目的模板和检查脚本
    └── tests/
```

- 第一层用中文专业名。新领域有了第一个技能再建目录，例如 `前端设计/`、`视频制作/`。
- 第二层是可独立安装的技能。目录名用小写英文，单词之间用连字符，与 `SKILL.md` 中的 `name` 一致，全仓唯一。
- 跨领域技能按主要用途归到一处。其他领域可以在下方索引中链接到它。
- 每个技能至少有一份 `SKILL.md`。工具专属配置、脚本和测试随技能放在同一目录内。

## 收录标准

收录前先问一句，模型更强以后，我们还会特意要求它这样做吗？

APL Stack 收录设计取舍、团队约定和提问方式。比如“进度只记一处”是团队的选择，模型再强也需要知道这条约定。

写法参考 [pstack](https://github.com/cursor/plugins/tree/main/pstack) 的 `reframe`，用短指令说清做法。不导入或复制外部技能，不引入重流程。

机器能判断或生成的交给脚本，正文只写需要取舍的部分。脚本保持单文件、无第三方依赖，报错写明怎么改。

## 技能索引

| 专业领域 | 技能 | 做什么 | 手动触发 |
| --- | --- | --- | --- |
| 项目管理 | [project-management](项目管理/project-management/SKILL.md) | 功能建目录，专业分任务，进度只记一处，脚本检查并生成总表 | Codex `$project-management`、Claude Code `/project-management` |

## 安装

在仓库根目录运行对应的命令，链接单个技能目录。以 `project-management` 为例。

```bash
# Codex
mkdir -p ~/.agents/skills
ln -s "$PWD/项目管理/project-management" ~/.agents/skills/project-management

# Claude Code
mkdir -p ~/.claude/skills
ln -s "$PWD/项目管理/project-management" ~/.claude/skills/project-management
```

如果已有同名链接，先用 `readlink` 检查目标。技能移动后，更新指向旧路径的链接。
