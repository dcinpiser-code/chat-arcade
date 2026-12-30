param(
    [ValidateSet("oss", "custom")]
    [string]$Edition = "oss",
    [string]$ThemePack = "",
    [string]$Version = "12.0.0"
)

$ErrorActionPreference = "Stop"

$Root = Resolve-Path "$PSScriptRoot\.."
$Suffix = if ($Edition -eq "custom" -and $ThemePack) {
    $cap = $ThemePack.Substring(0,1).ToUpper() + $ThemePack.Substring(1)
    "$cap-Edition"
} else {
    "OSS"
}
$OutName = "ChatArcade-$Suffix-win64-v$Version"
$DistDir = Join-Path $Root "dist"
$StageDir = Join-Path $DistDir $OutName
$ZipPath = Join-Path $DistDir "$OutName.zip"

Write-Host "==> 1/5 构建 Vue 3 前端..." -ForegroundColor Cyan
Push-Location (Join-Path $Root "web")
try {
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw "前端构建失败" }
} finally {
    Pop-Location
}

Write-Host "==> 2/5 清理目标打包目录 ($OutName)..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force $DistDir | Out-Null
if (Test-Path $StageDir) { Remove-Item -Recurse -Force $StageDir }
if (Test-Path $ZipPath) { Remove-Item -Force $ZipPath }
if (Test-Path (Join-Path $Root "build")) { Remove-Item -Recurse -Force (Join-Path $Root "build") }

Write-Host "==> 3/5 使用 PyInstaller 构建 Windows 免安装可执行文件..." -ForegroundColor Cyan
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { throw "未找到 .venv\Scripts\python.exe" }

& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --noconsole `
    --icon (Join-Path $Root "server\assets\app.ico") `
    --name "ChatArcade" `
    --distpath $DistDir `
    --workpath (Join-Path $Root "build\pyinstaller") `
    --specpath (Join-Path $Root "build") `
    --paths $Root `
    --hidden-import "server.vendor.blivedm_pinned.blivedm" `
    --hidden-import "server.vendor.blivedm_pinned.blivedm.clients.web" `
    --hidden-import "server.vendor.blivedm_pinned.blivedm.clients.open_live" `
    --hidden-import "brotli" `
    --hidden-import "pure_protobuf" `
    --hidden-import "qrcode" `
    --hidden-import "PIL" `
    --hidden-import "clr_loader" `
    --hidden-import "pythonnet" `
    --collect-all "webview" `
    --collect-submodules "pystray" `
    --collect-submodules "server.vendor.blivedm_pinned" `
    --collect-submodules "server.core" `
    --collect-submodules "server.modules" `
    --collect-submodules "server.integrations" `
    (Join-Path $Root "server\main.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller 打包失败" }

Rename-Item -Path (Join-Path $DistDir "ChatArcade") -NewName $OutName

Write-Host "==> 4/5 复制前端、13款游戏、主题包 ($Edition) 与文档..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force (Join-Path $StageDir "web") | Out-Null
Copy-Item -Recurse -Force (Join-Path $Root "web\dist") (Join-Path $StageDir "web\dist")
Copy-Item -Recurse -Force (Join-Path $Root "games") (Join-Path $StageDir "games")
Copy-Item -Recurse -Force (Join-Path $Root "bridges") (Join-Path $StageDir "bridges")
New-Item -ItemType Directory -Force (Join-Path $StageDir "server\assets") | Out-Null
Copy-Item -Force (Join-Path $Root "server\assets\app.ico") (Join-Path $StageDir "server\assets\app.ico")

$StageThemes = Join-Path $StageDir "themes"
New-Item -ItemType Directory -Force $StageThemes | Out-Null
foreach ($t in @("default", "aurora", "_example_pack")) {
    $srcT = Join-Path $Root "themes\$t"
    if (Test-Path $srcT) { Copy-Item -Recurse -Force $srcT (Join-Path $StageThemes $t) }
}
if ($Edition -eq "custom" -and $ThemePack) {
    $srcCustom = Join-Path $Root "themes\$ThemePack"
    if (-not (Test-Path $srcCustom)) { throw "未找到指定主题包：themes\$ThemePack" }
    Copy-Item -Recurse -Force $srcCustom (Join-Path $StageThemes $ThemePack)
}

$StageDocs = Join-Path $StageDir "docs"
New-Item -ItemType Directory -Force $StageDocs | Out-Null
Get-ChildItem (Join-Path $Root "docs") -File | Where-Object {
    if ($_.Name -eq "Chat_Arcade_软件详细介绍.pdf") { return $false }
    return $true
} | ForEach-Object { Copy-Item -Force $_.FullName (Join-Path $StageDocs $_.Name) }

foreach ($f in @("README.md","LICENSE","THIRD_PARTY_NOTICES.md","CHANGELOG.md")) {
    Copy-Item -Force (Join-Path $Root $f) (Join-Path $StageDir $f)
}
New-Item -ItemType Directory -Force (Join-Path $StageDir "data\media") | Out-Null

$CmdContent = @"
@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动 Chat Arcade（弹幕游乐场）...
start "" "%~dp0ChatArcade.exe"
"@
[System.IO.File]::WriteAllText((Join-Path $StageDir "Start-ChatArcade.cmd"), $CmdContent, (New-Object System.Text.UTF8Encoding($false)))

Write-Host "==> 4.5/5 执行隐私与开源合规门禁检查..." -ForegroundColor Cyan
$BadSecret = Get-ChildItem -Recurse $StageDir -Filter "secrets.json" -ErrorAction SilentlyContinue
if ($BadSecret) { throw "严重安全错误：发布包中检测到 secrets.json！" }

if ($Edition -eq "oss") {
    if (Test-Path (Join-Path $StageDir "themes\izumi")) { throw "开源门禁拦截：OSS 包中不得包含 themes\izumi！" }
    $LeakHits = Get-ChildItem -Recurse $StageDir -File |
        Where-Object { $_.Extension -notin @(".exe", ".dll", ".pyd", ".zip", ".png", ".jpg", ".wav", ".ico", ".vrm", ".gif", ".webp") } |
        Select-String -Pattern "星间泉|25481267|1688280199|哈基泉|恒星制梦馆|小棉花|织梦|izumi" -ErrorAction SilentlyContinue
    if ($LeakHits) {
        $LeakHits | Select-Object -First 5 | ForEach-Object { Write-Host "LEAK: $($_.Path):$($_.LineNumber)" -ForegroundColor Red }
        throw "开源门禁拦截：OSS 发布包中检测到私有 IP/人设标识！"
    }
}

Write-Host "==> 5/5 生成 Release ZIP 压缩包..." -ForegroundColor Cyan
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($StageDir, $ZipPath)

$SizeMB = [Math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
Write-Host "==> 打包完成！输出：$ZipPath ($SizeMB MB)" -ForegroundColor Green
