# WorkBuddy 可选适配

仅在需要 WorkBuddy 对话入口时执行。核心运行与检查无需本步骤。原有用户环境不会随仓库更新而改变。

编排适配器 `/full-company-analysis-workbuddy` 读取当前仓库的 [通用编排流程](../skills/company-analysis.md)，启动时指定 `--platform workbuddy`。请确保执行端能读取该仓库。使用本机已有的外部同步器前，先核对 `REPO_ROOT`、目标目录、符号链接和同名自定义技能，按需备份。下面第二条命令会写入用户级目录。

```bash
python3 ~/.workbuddy/berkshire-skill-sync/sync.py --list
python3 ~/.workbuddy/berkshire-skill-sync/sync.py
python3 ~/.workbuddy/berkshire-skill-sync/sync.py --check
```

**无同步器时可手动恢复**。将需要的 `skills/<name>.md` 复制到 `~/.workbuddy/skills/<name>/SKILL.md`，目录名使用源文件头部的 `name`。编排 Skill 必须逐字复制，其余副本保留头部 `name` 和 `description`，将正文的 `$ARGUMENTS` 替换为「用户在本次对话中提出的标的/主题/请求」，在正文开头注明实际仓库根目录、运行工具前切换到该目录、按同名 Skill 解释斜杠引用。手动副本需自行跟进源文件变更。可让 WorkBuddy 只列出可用的研究 Skill，检查发现结果。

仓库内的 `python3 scripts/sync-workbuddy-skills.py --check` 只检查编排镜像。迁移时单独备份和恢复私有的 `local/`，克隆不会带回报告与复盘记录。
