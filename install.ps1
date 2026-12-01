# eia 一行安装（docs/specs/onboarding.md 第 3 节）：
#   powershell -c "irm https://raw.githubusercontent.com/CaoLongyang/everything-in-ai/main/install.ps1 | iex"
# 做四件事：没有 uv 就装 uv → 用 uv 装 eia → 在桌面和开始菜单放「eia」→ 打开 eia 的网页。
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Package = $env:EIA_PACKAGE
if (-not $Package) {
    $Package = "everything-in-ai[llm,news] @ https://github.com/CaoLongyang/everything-in-ai/archive/refs/heads/main.zip"
}

Write-Host "1/4 检查 uv（它会自动准备 Python，不用你装）……"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "    没有 uv，正在从 astral.sh 安装……"
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

Write-Host "2/4 安装 eia（第一次要下载，可能一两分钟）……"
uv tool install --reinstall $Package
if ($LASTEXITCODE -ne 0) { throw "eia 没装上，看上面的报错" }
$env:Path = "$(uv tool dir --bin);$env:Path"

Write-Host "3/4 在桌面和开始菜单放一个「eia」，以后双击它就能打开……"
eia app --install-shortcut

Write-Host "4/4 打开 eia 的网页（关掉这个窗口 eia 就停了）……"
eia app
