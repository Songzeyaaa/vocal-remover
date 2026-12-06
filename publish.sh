#!/usr/bin/env bash
# publish.sh — 一键把本目录发布到 GitHub
#
# 前提：
#   1. 已安装 Xcode 命令行工具（含 git）：
#        xcode-select --install
#   2. 已配置 SSH 密钥并添加到 GitHub（推荐），或设置 GITHUB_TOKEN
#      SSH 配置：https://github.com/settings/ssh/new
#   3. 已在 GitHub 上创建仓库（可用 API + Token，或网页端手动建）
#
# 用法（SSH，推荐）：
#   bash publish.sh Songzeyaaa/vocal-remover
#
# 用法（HTTPS + Token，仅在 SSH 不可用时）：
#   export GITHUB_TOKEN=ghp_xxxxxxxxxxxx
#   bash publish.sh Songzeyaaa/vocal-remover --https

set -euo pipefail

REPO="${1:-Songzeyaaa/vocal-remover}"
MODE="${2:-ssh}"
TOKEN="${GITHUB_TOKEN:-}"

if ! command -v git >/dev/null 2>&1; then
  echo "错误：未找到 git。请先运行 xcode-select --install" >&2
  exit 1
fi

cd "$(dirname "$0")"

# 若网络屏蔽 22 端口，SSH 需走 443。检查 ~/.ssh/config 是否已配置
if [ "$MODE" != "--https" ]; then
  if ! grep -q "ssh.github.com" ~/.ssh/config 2>/dev/null; then
    echo "提示：未检测到 SSH 443 端口配置。若 github.com 22 端口不通，请追加："
    echo ""
    echo "  Host github.com"
    echo "      HostName ssh.github.com"
    echo "      Port 443"
    echo "      User git"
    echo "      IdentityFile ~/.ssh/id_ed25519"
    echo ""
    read -r -p "是否自动写入 ~/.ssh/config？[y/N] " ans
    if [ "${ans:-N}" = "y" ] || [ "${ans:-N}" = "Y" ]; then
      mkdir -p ~/.ssh
      cat >> ~/.ssh/config <<'SSHCONF'
Host github.com
    HostName ssh.github.com
    Port 443
    User git
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes
SSHCONF
      chmod 600 ~/.ssh/config
      echo "已写入 ~/.ssh/config"
    fi
  fi
fi

echo "==> 检查 git 身份配置"
git config user.name  >/dev/null 2>&1 || git config user.name  "$(basename "$REPO" | cut -d/ -f1)"
git config user.email >/dev/null 2>&1 || git config user.email "noreply@github.com"

if [ ! -d .git ]; then
  echo "==> 初始化 git 仓库"
  git init -q -b main
fi

echo "==> 添加文件"
git add -A

if git diff --cached --quiet; then
  echo "==> 没有变更，跳过提交"
else
  echo "==> 提交"
  git commit -q -m "feat: Vocal Remover — AI 伴奏提取工具

从音乐分享链接直取原始音频，AI 分离人声与伴奏。
支持 Demucs htdemucs_ft 模型、Apple Silicon 加速、多格式导出。"
fi

if [ "$MODE" = "--https" ]; then
  if [ -z "$TOKEN" ]; then
    echo "错误：HTTPS 模式需要设置 GITHUB_TOKEN" >&2
    exit 1
  fi
  URL="https://github.com/${REPO}.git"
  PUSH_URL="https://x-access-token:${TOKEN}@github.com/${REPO}.git"
  echo "==> 设置远程仓库（HTTPS）"
  git remote remove origin 2>/dev/null || true
  git remote add origin "$URL"
  echo "==> 推送（注意：含 .github/workflows 的仓库需要 Token 具备 workflow 权限）"
  git push -u "$PUSH_URL" main
else
  echo "==> 设置远程仓库（SSH）"
  git remote remove origin 2>/dev/null || true
  git remote add origin "git@github.com:${REPO}.git"
  echo "==> 推送"
  GIT_TERMINAL_PROMPT=0 git push -u origin main
fi

echo ""
echo "完成 ✅  https://github.com/${REPO}"
