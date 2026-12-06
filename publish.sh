#!/usr/bin/env bash
# publish.sh — 一键把本目录发布到 GitHub
#
# 前提：
#   1. 已安装 Xcode 命令行工具（含 git）：
#        xcode-select --install
#   2. 已在 https://github.com/settings/tokens 生成 Personal Access Token
#      （勾选 repo 权限），并设置环境变量 GITHUB_TOKEN
#   3. 已在 GitHub 网页端新建一个空仓库（不要勾选 README/LICENSE/.gitignore）
#
# 用法：
#   export GITHUB_TOKEN=ghp_xxxxxxxxxxxx
#   bash publish.sh Songzeyaaa/vocal-remover

set -euo pipefail

REPO="${1:-Songzeyaaa/vocal-remover}"
TOKEN="${GITHUB_TOKEN:-}"

if [ -z "$TOKEN" ]; then
  echo "错误：请先设置 GITHUB_TOKEN 环境变量" >&2
  echo "  export GITHUB_TOKEN=ghp_xxxxxxxxxxxx" >&2
  exit 1
fi

if ! command -v git >/dev/null 2>&1; then
  echo "错误：未找到 git。请先运行 xcode-select --install" >&2
  exit 1
fi

cd "$(dirname "$0")"

echo "==> 检查仓库配置"
git config user.name  >/dev/null 2>&1 || git config user.name  "Songzeyaaa"
git config user.email >/dev/null 2>&1 || git config user.email "$(git config user.email 2>/dev/null || echo 'songzeyaaa@users.noreply.github.com')"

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
  git commit -q -m "feat: Vocal Remover - AI 伴奏提取工具

从音乐分享链接直取原始音频，AI 分离人声与伴奏。
支持 Demucs htdemucs_ft 模型、Apple Silicon 加速、多格式导出。" \
                -m "Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
fi

echo "==> 设置远程仓库"
git remote remove origin 2>/dev/null || true
git remote add origin "https://github.com/${REPO}.git"

echo "==> 推送到 $REPO"
git push -u origin main

echo ""
echo "完成 ✅  https://github.com/${REPO}"
