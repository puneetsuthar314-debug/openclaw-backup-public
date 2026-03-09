# SECRETS.md - 隐私数据填写指南

本文档列出了部署 OpenClaw 时需要填入的所有隐私数据。公开仓库中的所有敏感信息已替换为 `<PLACEHOLDER>` 占位符，你需要在部署前将它们替换为你自己的真实数据。

---

## 快速替换命令

部署前，你可以使用以下命令批量替换所有占位符：

```bash
cd openclaw-backup

# 1. 替换 DashScope API Key（用于模型调用）
find . -type f \( -name "*.json" -o -name "*.env" \) -exec sed -i 's/<YOUR_DASHSCOPE_API_KEY>/你的真实Key/g' {} +

# 2. 替换百炼 API Key（用于 Embedding 和 MCP 工具）
find . -type f -name "*.json" -exec sed -i 's/<YOUR_BAILIAN_API_KEY>/你的真实Key/g' {} +

# 3. 替换 Moonshot/Kimi API Key
find . -type f -name "*.env" -exec sed -i 's/<YOUR_MOONSHOT_API_KEY>/你的真实Key/g' {} +
find . -type f -name "*.env" -exec sed -i 's/<YOUR_KIMI_API_KEY>/你的真实Key/g' {} +

# 4. 替换钉钉凭证
find . -type f -name "*.json" -exec sed -i 's/<YOUR_DINGTALK_CLIENT_ID>/你的ClientId/g' {} +
find . -type f -name "*.json" -exec sed -i 's/<YOUR_DINGTALK_CLIENT_SECRET>/你的ClientSecret/g' {} +

# 5. 替换 Gateway Token（可自行生成随机字符串）
find . -type f -name "*.json" -exec sed -i "s/<YOUR_GATEWAY_TOKEN>/$(openssl rand -hex 32)/g" {} +

# 6. 替换个人信息
find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.py" \) -exec sed -i 's/<YOUR_NAME>/你的名字/g' {} +
find . -type f \( -name "*.md" -o -name "*.json" \) -exec sed -i 's/<YOUR_DINGTALK_STAFF_ID>/你的staffId/g' {} +
find . -type f \( -name "*.md" -o -name "*.sh" \) -exec sed -i 's/<YOUR_SERVER_IP>/你的服务器IP/g' {} +
find . -type f -name "*.md" -exec sed -i 's/<YOUR_HOSTNAME>/你的主机名/g' {} +
find . -type f \( -name "*.md" -o -name "*.py" \) -exec sed -i 's/<YOUR_CAMPUS>/你的校区名/g' {} +
find . -type f -name "*.py" -exec sed -i 's/<TEACHER_NAME>/教师姓名/g' {} +
```

---

## 隐私数据详细清单

### 1. API Keys（必填）

这些是 OpenClaw 运行的核心凭证，缺少任何一个都会导致对应功能不可用。

| 占位符 | 说明 | 获取方式 | 涉及文件 |
|--------|------|---------|---------|
| `<YOUR_DASHSCOPE_API_KEY>` | 阿里云灵积 DashScope API Key，用于调用 Qwen 等模型 | [DashScope 控制台](https://dashscope.console.aliyun.com/) 创建 API Key | `config/openclaw.json` |
| `<YOUR_BAILIAN_API_KEY>` | 阿里云百炼 API Key，用于 Embedding 向量搜索和 MCP 工具（联网搜索、代码解释器、图像生成等） | [百炼控制台](https://bailian.console.aliyun.com/) 创建 API Key | `config/openclaw.json` |
| `<YOUR_MOONSHOT_API_KEY>` | Moonshot API Key（可选，如不使用 Kimi 模型可留空） | [Moonshot 开放平台](https://platform.moonshot.cn/) | `config/.env` |
| `<YOUR_KIMI_API_KEY>` | Kimi API Key（可选，如不使用 Kimi 模型可留空） | 同上 | `config/.env` |

### 2. 钉钉机器人凭证（如使用钉钉渠道则必填）

| 占位符 | 说明 | 获取方式 | 涉及文件 |
|--------|------|---------|---------|
| `<YOUR_DINGTALK_CLIENT_ID>` | 钉钉企业内部应用的 Client ID (AppKey) | [钉钉开放平台](https://open-dev.dingtalk.com/) → 应用开发 → 企业内部开发 → 创建应用 | `config/openclaw.json` |
| `<YOUR_DINGTALK_CLIENT_SECRET>` | 钉钉企业内部应用的 Client Secret (AppSecret) | 同上，在应用凭证页面获取 | `config/openclaw.json` |
| `<YOUR_DINGTALK_STAFF_ID>` | 你在钉钉组织中的 staffId，用于定时任务消息推送 | 钉钉管理后台 → 通讯录 → 查看员工详情中的 userId | `config/openclaw.json`、`cron/jobs.json`、多个 `.md` 文件 |

### 3. Gateway Token（必填）

| 占位符 | 说明 | 获取方式 | 涉及文件 |
|--------|------|---------|---------|
| `<YOUR_GATEWAY_TOKEN>` | OpenClaw Gateway 的访问令牌，用于 Web UI 和 API 认证 | 自行生成：`openssl rand -hex 32` | `config/openclaw.json` |

### 4. 个人信息（建议填写）

这些信息用于 OpenClaw 的身份系统和个性化交互，不影响核心功能，但会影响 Agent 的沟通体验。

| 占位符 | 说明 | 示例 | 涉及文件 |
|--------|------|------|---------|
| `<YOUR_NAME>` | 你的姓名或昵称，Agent 会用"主人"称呼你，但内部记录使用此名字 | `张三` | `workspace/SOUL.md`、`workspace/USER.md`、`workspace/MEMORY.md` 等多个文件 |
| `<YOUR_SERVER_IP>` | 服务器公网 IP 地址 | `1.2.3.4` | `workspace/memory/infra.md`、`README.md` |
| `<YOUR_HOSTNAME>` | 服务器主机名 | `my-ecs-server` | `workspace/docs/archive/AGENT-PROFILE.md`、`workspace/README.md` |

### 5. 课表数据（可选）

课程提醒脚本中的课表数据已脱敏，如需使用课程提醒功能，需要填入你自己的课表。

| 占位符 | 说明 | 涉及文件 |
|--------|------|---------|
| `<TEACHER_NAME>` | 课程教师姓名 | `workspace/scripts/course_reminder.py` |
| `<YOUR_CAMPUS>` | 校区名称 | `workspace/scripts/course_reminder.py`、相关 `.md` 文件 |

课表数据结构位于 `workspace/scripts/course_reminder.py` 中的 `COURSE_TABLE` 字典，你需要根据自己的课表修改课程名称、时间、地点、教师和周次。

---

## 已删除的个人数据

以下文件包含原用户的个人活动记录，已从公开版本中删除。新部署后 OpenClaw 会自动创建这些文件：

| 文件 | 说明 |
|------|------|
| `workspace/memory/2026-03-*.md` | 每日活动日志 |
| `workspace/memory/历史对话压缩-*.md` | 会话压缩记录 |
| `workspace/备份整理报告-*.md` | 备份整理报告 |
| `workspace/files/pdf/*.pdf` | 课表 PDF 等个人文件 |
| `workspace/files/reports/*.md` | 个人股票分析报告 |
| `workspace/tasks/archive/2026-03.md` | 个人任务月度记录 |
| `workspace/tasks/archive/global-todo-*.md` | 个人全局待办 |

项目目录（`workspace/projects/`）中的具体分析数据已清除，仅保留目录结构作为示例。

---

## 安全提示

1. **永远不要将填入真实数据后的文件提交到公开仓库**。建议 fork 本仓库为私密仓库后再填入数据。

2. 如果你不小心将 API Key 提交到了公开仓库，请立即：
   - 在对应平台（DashScope/百炼/钉钉）重新生成 Key
   - 使用 `git filter-branch` 或 BFG Repo-Cleaner 从 Git 历史中清除

3. 建议将 `config/.env` 和 `config/openclaw.json` 加入 `.gitignore`，避免后续误提交。
