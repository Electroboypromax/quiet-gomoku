param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

# 构建可安装的 debug APK（已用项目内自带调试签名，无需 ~/.android/debug.keystore）。
$ErrorActionPreference = "Stop"

$env:JAVA_HOME = Join-Path $ProjectRoot ".toolchain\jdk"
$env:ANDROID_HOME = Join-Path $ProjectRoot ".toolchain\sdk"
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
$env:GRADLE_USER_HOME = Join-Path $ProjectRoot ".gradle-home"
$env:PATH = "$env:JAVA_HOME\bin;$env:PATH"
# 系统 Temp 目录在当前环境不可写，统一把临时目录放到项目内
$tmp = Join-Path $ProjectRoot "build\tmp"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$env:TEMP = $tmp
$env:TMP = $tmp

& (Join-Path $ProjectRoot ".toolchain\gradle\bin\gradle.bat") ":app:assembleDebug" "--no-daemon" "--console=plain" "-p" $ProjectRoot
if ($LASTEXITCODE -ne 0) { throw "APK 构建失败" }

$apk = Join-Path $ProjectRoot "app\build\outputs\apk\debug\app-debug.apk"
if (-not (Test-Path $apk)) { throw "未找到 APK: $apk" }

$distDir = Join-Path $ProjectRoot "dist"
New-Item -ItemType Directory -Force -Path $distDir | Out-Null
$target = Join-Path $distDir "QuietGomoku-1.0-debug.apk"
Copy-Item $apk $target -Force
Write-Host ""
Write-Host "APK: $target"
Write-Host "大小: $((Get-Item $target).Length) 字节"
