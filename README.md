# OpenClaw 备份与部署（公开版）

本仓库包含 OpenClaw v2026.3.7 的完整配置备份模板，用于在新服务器上快速部署 OpenClaw 环境。所有隐私数据已替换为占位符，部署前请参考 **[SECRETS.md](./SECRETS.md)** 填入你自己的凭证和个人信息。

基于版本：**OpenClaw v2026.3.7**

---

## 仓库结构

```
openclaw-backup/
├── deploy.sh                    # 一键部署恢复脚本
├── openclaw_installer.sh        # OpenClaw 官方安装脚本备份
├── README.md                    # 本文档
│
├── config/                      # 核心配置文件
│   ├── openclaw.json            # 主配置（模型、Agent、渠道、网关）
│   ├── .env                     # 环境变量（API Key）
│   └── mcp.json                 # MCP 服务器配置
│
├── systemd/                     # 系统服务
│   └── openclaw-gateway.service # systemd 服务文件
│
├── scripts/                     # 全局脚本（/usr/local/bin/）
│   ├── image_search.py          # 图片搜索脚本
│   ├── openclaw-cleanup.sh      # 清理脚本
│   └── openclaw-health-check.sh # 健康检查脚本
│
├── cron/                        # 定时任务
│   └── jobs.json                # OpenClaw 内置定时任务配置
│
├── dotfiles/                    # Shell 配置
│   ├── .bashrc                  # Bash 配置
│   ├── .condarc                 # Conda 镜像源配置
│   └── .npmrc                   # npm 镜像源配置
│
├── workspace/                   # 主 Agent 工作区（丫丫-主控）
│   ├── SOUL.md                  # 身份与原则
│   ├── AGENTS.md                # 行为准则
│   ├── STYLE.md                 # 沟通风格
│   ├── TOOLS.md                 # 工具能力索引
│   ├── USER.md                  # 用户画像
│   ├── MEMORY.md                # 长期记忆索引
│   ├── IDENTITY.md              # 身份信息
│   ├── HEARTBEAT.md             # 心跳检查
│   ├── PROJECTS.md              # 项目索引
│   ├── memory/                  # 记忆系统（日志、经验、知识）
│   ├── skills/                  # 31 个自定义技能
│   ├── scripts/                 # 7 个自动化脚本
│   ├── projects/                # 项目目录（5 个项目）
│   ├── tasks/                   # 任务管理
│   ├── templates/               # 模板文件
│   ├── files/                   # 工作文件
│   └── ...
│
├── workspace-coding/            # 编码 Agent 工作区（丫丫-编码）
│   ├── AGENTS.md
│   ├── SOUL.md
│   ├── STYLE.md
│   ├── TOOLS.md
│   └── USER.md
│
└── workspace-researcher/        # 研究 Agent 工作区（丫丫-研究）
    ├── AGENTS.md
    ├── SOUL.md
    ├── STYLE.md
    ├── TOOLS.md
    └── USER.md
```

---

## 快速部署（一键脚本）

```bash
# 1. 在新服务器上克隆仓库
git clone https://github.com/<your-username>/openclaw-backup-public.git
cd openclaw-backup-public

# 2. 填入你的隐私数据（参考 SECRETS.md）
# 编辑 config/openclaw.json 和 config/.env 填入 API Key

# 3. 运行一键部署脚本
chmod +x deploy.sh
sudo bash deploy.sh

# 4. 按提示检查 API Key，然后启动服务
sudo systemctl start openclaw-gateway
sudo systemctl status openclaw-gateway
```

---

## 手动部署步骤

如果你更倾向于手动操作，以下是详细步骤：

### 1. 安装 Node.js v22+

```bash
# CentOS / Alibaba Cloud Linux
curl -fsSL https://rpm.nodesource.com/setup_22.x | sudo bash -
sudo yum install -y nodejs

# Ubuntu / Debian
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo bash -
sudo apt-get install -y nodejs
```

### 2. 配置 npm 镜像源

```bash
cp dotfiles/.npmrc /root/.npmrc
```

### 3. 安装 OpenClaw

```bash
# 方法 A：使用官方安装脚本
curl -fsSL --proto '=https' --tlsv1.2 https://openclaw.ai/install.sh | bash

# 方法 B：使用 npm 直接安装
npm install -g openclaw@2026.3.7

# 安装钉钉插件
npm install -g clawdbot-dingtalk

# 安装 ClawHub
npm install -g clawhub
```

### 4. 恢复配置文件

```bash
# 核心配置
cp config/openclaw.json /root/.openclaw/openclaw.json
cp config/.env /root/.openclaw/.env
cp config/mcp.json /root/.openclaw/mcp.json

# 设置安全权限
chmod 600 /root/.openclaw/.env
chmod 600 /root/.openclaw/openclaw.json
```

### 5. 恢复工作区

```bash
# 主工作区
cp -r workspace/ /root/.openclaw/workspace/

# 子 Agent 工作区
cp -r workspace-coding/ /root/.openclaw/workspace-coding/
cp -r workspace-researcher/ /root/.openclaw/workspace-researcher/

# 定时任务
mkdir -p /root/.openclaw/cron
cp cron/jobs.json /root/.openclaw/cron/jobs.json
```

### 6. 安装全局脚本

```bash
cp scripts/* /usr/local/bin/
chmod +x /usr/local/bin/image_search.py
chmod +x /usr/local/bin/openclaw-cleanup.sh
chmod +x /usr/local/bin/openclaw-health-check.sh
```

### 7. 配置 systemd 服务

```bash
cp systemd/openclaw-gateway.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable openclaw-gateway
systemctl start openclaw-gateway
```

### 8. 配置 crontab

```bash
crontab -e
# 添加以下两行：
# 30 3 * * 0 /usr/local/bin/openclaw-cleanup.sh
# 0 * * * * /usr/local/bin/openclaw-health-check.sh
```

### 9. 安装 Anaconda（可选，脚本运行需要）

```bash
wget https://repo.anaconda.com/archive/Anaconda3-2024.10-1-Linux-x86_64.sh
bash Anaconda3-2024.10-1-Linux-x86_64.sh -b -p /root/anaconda3
/root/anaconda3/bin/conda init bash
source /root/.bashrc

# 恢复 Conda 镜像源配置
cp dotfiles/.condarc /root/.condarc
```

---

## 部署后检查清单

| 检查项 | 命令 | 预期结果 |
|--------|------|---------|
| OpenClaw 版本 | `openclaw --version` | 2026.3.7 |
| Node.js 版本 | `node --version` | v22.x.x |
| 服务状态 | `systemctl status openclaw-gateway` | active (running) |
| 端口监听 | `ss -tlnp \| grep 18789` | 127.0.0.1:18789 |
| 配置文件 | `ls /root/.openclaw/openclaw.json` | 文件存在 |
| 工作区 | `ls /root/.openclaw/workspace/SOUL.md` | 文件存在 |
| 定时任务 | `crontab -l` | 两条 openclaw 任务 |

---

## 环境依赖汇总

| 组件 | 版本 | 安装方式 |
|------|------|---------|
| Node.js | v22.22.1 | nodesource |
| npm | v10.9.4 | 随 Node.js |
| OpenClaw | 2026.3.7 | `npm install -g openclaw` |
| clawdbot-dingtalk | 0.4.6 | `npm install -g clawdbot-dingtalk` |
| clawhub | 0.7.0 | `npm install -g clawhub` |
| Anaconda | Python 3.12.7 | 官方安装脚本 |
| Go | (可选) | `/usr/local/go/bin` |

---

## 模型配置

当前配置的 AI 模型（通过阿里云灵积 DashScope）：

| 模型 ID | 名称 | 用途 |
|---------|------|------|
| qwen3.5-plus | Qwen3.5 Plus | 默认模型，日常对话 |
| qwen3-max-2026-01-23 | Qwen3 Max Thinking | 复杂推理 |
| qwen3-coder-next | Qwen3 Coder Next | 代码生成 |
| qwen3-coder-plus | Qwen3 Coder Plus | 代码审查 |
| MiniMax-M2.5 | MiniMax-M2.5 | 长文写作 |
| glm-5 | GLM-5 | 中文理解 |
| glm-4.7 | GLM-4.7 | 知识问答 |
| kimi-k2.5 | Kimi K2.5 | 多模态 |

---

## 注意事项

1. **隐私数据**：本仓库为公开版本，所有 API Key、Token、个人信息均已替换为 `<PLACEHOLDER>` 占位符。部署前请参考 [SECRETS.md](./SECRETS.md) 填入真实数据。**填入后切勿提交到公开仓库。**

2. **钉钉机器人**：如果新服务器 IP 变更，需要在钉钉开放平台更新机器人的服务器出口 IP 白名单。

3. **会话历史**：本备份不包含会话历史（`agents/` 目录），新部署将以全新会话开始，但所有记忆、技能和配置都会保留。

4. **浏览器数据**：本备份不包含浏览器 profile 数据（`browser/` 目录），OpenClaw 会在首次启动时自动创建。

5. **备份更新**：建议定期从服务器拉取最新配置到本仓库，保持备份同步。
