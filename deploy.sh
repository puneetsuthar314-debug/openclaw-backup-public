#!/bin/bash
# ============================================================
# OpenClaw 一键部署恢复脚本
# 用途：在新服务器上快速部署与原服务器完全相同的 OpenClaw 环境
# 使用方法：
#   1. git clone 本仓库到新服务器
#   2. cd openclaw-backup
#   3. chmod +x deploy.sh
#   4. sudo bash deploy.sh
# ============================================================

set -euo pipefail

BOLD='\033[1m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log_info()  { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }
log_step()  { echo -e "\n${BOLD}=== $1 ===${NC}"; }

# 检查是否以 root 运行
if [ "$(id -u)" -ne 0 ]; then
    log_error "请使用 root 用户或 sudo 运行此脚本"
    exit 1
fi

# ============================================================
# 检查是否已填入隐私数据
log_step "Step 0: 检查隐私数据配置"
if grep -q '<YOUR_DASHSCOPE_API_KEY>' "$SCRIPT_DIR/config/openclaw.json" 2>/dev/null; then
    log_error "检测到配置文件中仍包含占位符！"
    log_error "请先参考 SECRETS.md 填入你的 API Key 和个人信息"
    log_error "示例：sed -i 's/<YOUR_DASHSCOPE_API_KEY>/你的真实Key/g' config/openclaw.json"
    echo ""
    read -p "是否继续部署（部署后手动修改配置）？(y/N): " CONTINUE
    if [[ ! "$CONTINUE" =~ ^[Yy]$ ]]; then
        log_info "已取消。请填入隐私数据后重新运行 deploy.sh"
        exit 0
    fi
fi

log_step "Step 1/8: 系统环境检查"
log_info "检测操作系统..."
if [ -f /etc/os-release ]; then
    . /etc/os-release
    log_info "操作系统: $PRETTY_NAME"
else
    log_warn "无法检测操作系统版本"
fi

# ============================================================
log_step "Step 2/8: 安装 Node.js v22"
if command -v node &>/dev/null; then
    NODE_VER=$(node --version)
    log_info "Node.js 已安装: $NODE_VER"
    NODE_MAJOR=$(echo "$NODE_VER" | sed 's/v//' | cut -d. -f1)
    if [ "$NODE_MAJOR" -lt 22 ]; then
        log_warn "Node.js 版本过低 ($NODE_VER)，需要 v22+，正在升级..."
        curl -fsSL https://rpm.nodesource.com/setup_22.x | bash - 2>/dev/null || \
        curl -fsSL https://deb.nodesource.com/setup_22.x | bash - 2>/dev/null
        if command -v yum &>/dev/null; then
            yum install -y nodejs
        elif command -v apt-get &>/dev/null; then
            apt-get install -y nodejs
        fi
    fi
else
    log_info "安装 Node.js v22..."
    curl -fsSL https://rpm.nodesource.com/setup_22.x | bash - 2>/dev/null || \
    curl -fsSL https://deb.nodesource.com/setup_22.x | bash - 2>/dev/null
    if command -v yum &>/dev/null; then
        yum install -y nodejs
    elif command -v apt-get &>/dev/null; then
        apt-get install -y nodejs
    fi
fi
log_info "Node.js: $(node --version)"
log_info "npm: $(npm --version)"

# ============================================================
log_step "Step 3/8: 配置 npm 镜像源"
if [ -f "$SCRIPT_DIR/dotfiles/.npmrc" ]; then
    cp "$SCRIPT_DIR/dotfiles/.npmrc" /root/.npmrc
    log_info "已配置 npm 镜像源 (npmmirror.com)"
fi

# ============================================================
log_step "Step 4/8: 安装 OpenClaw 及插件"
log_info "安装 OpenClaw..."
if command -v openclaw &>/dev/null; then
    CURRENT_VER=$(openclaw --version 2>/dev/null || echo "unknown")
    log_info "OpenClaw 已安装: v$CURRENT_VER"
    read -p "是否重新安装? (y/N): " REINSTALL
    if [[ "$REINSTALL" =~ ^[Yy]$ ]]; then
        npm install -g openclaw@latest
    fi
else
    # 使用官方安装脚本
    if [ -f "$SCRIPT_DIR/openclaw_installer.sh" ]; then
        log_info "使用备份的安装脚本..."
        bash "$SCRIPT_DIR/openclaw_installer.sh"
    else
        log_info "使用在线安装..."
        curl -fsSL --proto '=https' --tlsv1.2 https://openclaw.ai/install.sh | bash
    fi
fi

log_info "安装 clawdbot-dingtalk 插件..."
if npm list -g clawdbot-dingtalk &>/dev/null; then
    log_info "clawdbot-dingtalk 已安装"
else
    npm install -g clawdbot-dingtalk
fi

log_info "安装 clawhub..."
if npm list -g clawhub &>/dev/null; then
    log_info "clawhub 已安装"
else
    npm install -g clawhub
fi

# ============================================================
log_step "Step 5/8: 恢复 OpenClaw 配置"
OPENCLAW_DIR="/root/.openclaw"
mkdir -p "$OPENCLAW_DIR"

log_info "恢复核心配置文件..."
cp "$SCRIPT_DIR/config/openclaw.json" "$OPENCLAW_DIR/openclaw.json"
cp "$SCRIPT_DIR/config/.env" "$OPENCLAW_DIR/.env"
cp "$SCRIPT_DIR/config/mcp.json" "$OPENCLAW_DIR/mcp.json"

log_info "恢复工作区..."
if [ -d "$OPENCLAW_DIR/workspace" ]; then
    log_warn "workspace 目录已存在，备份为 workspace.bak.$(date +%Y%m%d%H%M%S)"
    mv "$OPENCLAW_DIR/workspace" "$OPENCLAW_DIR/workspace.bak.$(date +%Y%m%d%H%M%S)"
fi
cp -r "$SCRIPT_DIR/workspace" "$OPENCLAW_DIR/workspace"

log_info "恢复子 Agent 工作区..."
mkdir -p "$OPENCLAW_DIR/workspace-coding" "$OPENCLAW_DIR/workspace-researcher"
cp -r "$SCRIPT_DIR/workspace-coding/"* "$OPENCLAW_DIR/workspace-coding/"
cp -r "$SCRIPT_DIR/workspace-researcher/"* "$OPENCLAW_DIR/workspace-researcher/"

log_info "恢复定时任务配置..."
mkdir -p "$OPENCLAW_DIR/cron"
cp "$SCRIPT_DIR/cron/jobs.json" "$OPENCLAW_DIR/cron/jobs.json"

log_info "设置权限..."
chmod 600 "$OPENCLAW_DIR/.env"
chmod 600 "$OPENCLAW_DIR/openclaw.json"
chmod 600 "$OPENCLAW_DIR/cron/jobs.json"

# ============================================================
log_step "Step 6/8: 安装全局脚本"
log_info "复制脚本到 /usr/local/bin/..."
cp "$SCRIPT_DIR/scripts/image_search.py" /usr/local/bin/image_search.py
cp "$SCRIPT_DIR/scripts/openclaw-cleanup.sh" /usr/local/bin/openclaw-cleanup.sh
cp "$SCRIPT_DIR/scripts/openclaw-health-check.sh" /usr/local/bin/openclaw-health-check.sh
chmod +x /usr/local/bin/image_search.py
chmod +x /usr/local/bin/openclaw-cleanup.sh
chmod +x /usr/local/bin/openclaw-health-check.sh
log_info "全局脚本已安装"

# ============================================================
log_step "Step 7/8: 配置 systemd 服务"
log_info "安装 systemd 服务文件..."
cp "$SCRIPT_DIR/systemd/openclaw-gateway.service" /etc/systemd/system/openclaw-gateway.service
systemctl daemon-reload
systemctl enable openclaw-gateway
log_info "systemd 服务已配置并启用开机自启"

# 配置 crontab
log_info "配置系统 crontab..."
(crontab -l 2>/dev/null | grep -v openclaw; echo "30 3 * * 0 /usr/local/bin/openclaw-cleanup.sh"; echo "0 * * * * /usr/local/bin/openclaw-health-check.sh") | sort -u | crontab -
log_info "crontab 已配置"

# ============================================================
log_step "Step 8/8: 安装 Python 环境 (Anaconda)"
if [ -d "/root/anaconda3" ]; then
    log_info "Anaconda 已安装: $(/root/anaconda3/bin/python3 --version 2>/dev/null)"
else
    log_warn "Anaconda 未安装。OpenClaw 的自定义脚本需要 Python 3.12+"
    log_info "你可以手动安装 Anaconda："
    echo "  wget https://repo.anaconda.com/archive/Anaconda3-2024.10-1-Linux-x86_64.sh"
    echo "  bash Anaconda3-2024.10-1-Linux-x86_64.sh -b -p /root/anaconda3"
    echo "  /root/anaconda3/bin/conda init bash"
fi

# 恢复 dotfiles
if [ -f "$SCRIPT_DIR/dotfiles/.bashrc" ]; then
    log_info "恢复 .bashrc..."
    cp "$SCRIPT_DIR/dotfiles/.bashrc" /root/.bashrc
fi
if [ -f "$SCRIPT_DIR/dotfiles/.condarc" ]; then
    log_info "恢复 .condarc..."
    cp "$SCRIPT_DIR/dotfiles/.condarc" /root/.condarc
fi

# ============================================================
echo ""
echo -e "${BOLD}============================================================${NC}"
echo -e "${GREEN}${BOLD}  OpenClaw 部署完成！${NC}"
echo -e "${BOLD}============================================================${NC}"
echo ""
echo -e "  ${BOLD}版本信息:${NC}"
echo -e "    OpenClaw:  $(openclaw --version 2>/dev/null || echo '未安装')"
echo -e "    Node.js:   $(node --version)"
echo -e "    npm:       $(npm --version)"
echo ""
echo -e "  ${BOLD}下一步操作:${NC}"
echo ""
echo -e "  ${YELLOW}1. 检查并修改 API Key（如果需要）:${NC}"
echo -e "     vi /root/.openclaw/openclaw.json"
echo -e "     vi /root/.openclaw/.env"
echo ""
echo -e "  ${YELLOW}2. 如果新服务器 IP 不同，更新钉钉机器人配置${NC}"
echo ""
echo -e "  ${YELLOW}3. 启动 OpenClaw 服务:${NC}"
echo -e "     systemctl start openclaw-gateway"
echo -e "     systemctl status openclaw-gateway"
echo ""
echo -e "  ${YELLOW}4. 查看日志:${NC}"
echo -e "     journalctl -u openclaw-gateway -f"
echo ""
echo -e "  ${YELLOW}5. 如果未安装 Anaconda，请手动安装:${NC}"
echo -e "     wget https://repo.anaconda.com/archive/Anaconda3-2024.10-1-Linux-x86_64.sh"
echo -e "     bash Anaconda3-2024.10-1-Linux-x86_64.sh -b -p /root/anaconda3"
echo -e "     /root/anaconda3/bin/conda init bash"
echo -e "     source /root/.bashrc"
echo ""
echo -e "${BOLD}============================================================${NC}"
