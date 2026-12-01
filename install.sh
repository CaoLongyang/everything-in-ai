#!/bin/sh
# eia 一行安装（docs/specs/onboarding.md 第 3 节）：
#   curl -LsSf https://raw.githubusercontent.com/CaoLongyang/everything-in-ai/main/install.sh | sh
# 做四件事：没有 uv 就装 uv → 用 uv 装 eia → 在桌面放「eia」→ 打开 eia 的网页。
set -eu

PACKAGE="${EIA_PACKAGE:-everything-in-ai[llm,news] @ https://github.com/CaoLongyang/everything-in-ai/archive/refs/heads/main.zip}"

echo "1/4 检查 uv（它会自动准备 Python，不用你装）……"
if ! command -v uv >/dev/null 2>&1; then
  echo "    没有 uv，正在从 astral.sh 安装……"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  PATH="$HOME/.local/bin:$PATH"
  export PATH
fi

echo "2/4 安装 eia（第一次要下载，可能一两分钟）……"
uv tool install --reinstall "$PACKAGE"
PATH="$(uv tool dir --bin):$PATH"
export PATH

echo "3/4 在桌面放一个「eia」，以后双击它就能打开……"
eia app --install-shortcut

echo "4/4 打开 eia 的网页（关掉这个窗口 eia 就停了）……"
exec eia app
