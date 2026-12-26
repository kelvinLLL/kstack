# kstack

自制的轻技能，一个技能一个文件夹，放在 `skills/` 下。

## 收录标准

三条都满足才收：

- **自制。** 不导入外部技能，也不放外部技能的副本。
- **轻。** 以一份 `SKILL.md` 为主，讲清一种做法或判断，不带重流程和工具链。
- **不随模型变强而过时。** 它补的是模型无从得知的东西，比如个人的规矩、取舍和提问方式，而不是模型暂时做不好的事。

参照是 [pstack](https://github.com/cursor/plugins/tree/main/pstack) 里的 `reframe`：十几行，换再强的模型也用得上。

## 技能

| 技能 | 做什么 | 触发 |
| --- | --- | --- |
| [project-management](skills/project-management/SKILL.md) | 功能建目录，专业分任务，进度只记一处 | 手动 `/project-management` |

## 安装

把技能文件夹链接到 agent 的技能目录，仓库里改了立即生效：

```bash
ln -s "$PWD/skills/project-management" ~/.claude/skills/project-management
```

Codex 等读取 `~/.agents/skills` 的工具，把目标目录换成它即可。
