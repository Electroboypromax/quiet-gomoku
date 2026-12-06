param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

# 编译并运行 core 模块的全部单元测试。
# 说明：本机项目路径含中文，Gradle 自带的 Test Worker 在此路径下会报
# ClassNotFoundException（Gradle worker 类路径处理问题），因此这里先用
# Gradle 编译测试类，再直接用 JDK 的 JUnitCore 运行，结果等价。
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

Write-Host "[1/2] 编译测试类..."
& (Join-Path $ProjectRoot ".toolchain\gradle\bin\gradle.bat") ":core:testClasses" "--no-daemon" "--console=plain" "-p" $ProjectRoot
if ($LASTEXITCODE -ne 0) { throw "Gradle 编译失败" }

$cache = Join-Path $env:GRADLE_USER_HOME "caches\modules-2\files-2.1"
function Find-Jar([string]$name) {
    $jar = Get-ChildItem $cache -Recurse -Filter $name -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $jar) { throw "找不到依赖 $name，请先运行一次构建以下载依赖" }
    return $jar.FullName
}

$classpath = @(
    (Join-Path $ProjectRoot "core\build\classes\kotlin\main"),
    (Join-Path $ProjectRoot "core\build\classes\kotlin\test"),
    (Find-Jar "junit-4.13.2.jar"),
    (Find-Jar "hamcrest-core-1.3.jar"),
    (Find-Jar "core-3.5.3.jar"),
    (Find-Jar "kotlin-stdlib-2.0.21.jar")
) -join ";"

$testClasses = @(
    "com.quietgomoku.core.JsonTest",
    "com.quietgomoku.core.GameRulesTest",
    "com.quietgomoku.core.RoomFlowTest",
    "com.quietgomoku.core.HttpApiTest",
    "com.quietgomoku.core.QrPngTest"
)

Write-Host "[2/2] 运行单元测试..."
& (Join-Path $env:JAVA_HOME "bin\java.exe") "-Dfile.encoding=UTF-8" "-cp" $classpath org.junit.runner.JUnitCore @testClasses
exit $LASTEXITCODE
