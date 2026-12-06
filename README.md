# 闲弈 Quiet Gomoku

局域网里的双人五子棋：**主机手机开一局，好友用浏览器扫码加入**，不用装 App、不用注册、不联外网。

- 平台：Android（Kotlin + 原生 Activity + WebView + 内置轻量 HTTP 服务器）
- 棋盘：15×15，黑先，无禁手，五连及以上获胜，满盘和棋
- 网络：同一个 Wi-Fi，或主机开手机热点让好友连；全部资源打包进 APK，运行时不访问互联网

## 交付物

| 内容 | 位置 |
| --- | --- |
| 可安装 APK | `dist/QuietGomoku-1.0-debug.apk`（1,172,586 字节，SHA-256 `3C04873A28C8751FB86D4AF02F2C8902C48454A7348AC088A273CD61ABDA74A3`） |
| APK 构建产物 | `app/build/outputs/apk/debug/app-debug.apk` |
| 完整 Android 源码 | `app/`（界面/WebView）、`core/`（规则 + 服务器，纯 JVM）、`harness/`（桌面验收工具） |
| 截图 | `screenshots/`（主机等待页、双方对局、获胜、再来一局、断线提示、退出确认、认输确认） |
| 参赛展示 PPT | `dist/闲弈QuietGomoku-参赛展示.pptx`（10 页，第 5 页留真机照片占位）+ [`docs/参赛提交说明.md`](docs/参赛提交说明.md)（文案、视频分镜、检查清单） |
| 测试报告 | [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md) |
| 第三方组件 | [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) |

> APK 是 **debug 签名**（项目内自带调试密钥，`app/quietgomoku-debug.keystore`），
> 仅供本地安装验收，不能上架应用商店。安装时如提示“未知来源”，允许即可。
> 最低 Android 8.0（API 26），目标 API 34。

## 快速开始

### 1. 安装

用数据线或文件传输把 APK 拷到手机后安装，或手机已连电脑并开启 USB 调试时：

```powershell
D:\dsh测试工作区\QuietGomoku\.toolchain\sdk\platform-tools\adb.exe install -r D:\dsh测试工作区\QuietGomoku\dist\QuietGomoku-1.0-debug.apk
```

### 2. 开一局

**方式 A：同一个 Wi-Fi**

1. 主机打开「闲弈」→ 点「创建对局」，页面显示二维码和邀请链接。
2. 好友用手机相机/浏览器扫码，或手动输入链接，浏览器打开即加入，执白。
3. 主机执黑先下。

**方式 B：手机热点**

1. 主机打开手机热点（设置 → 个人热点），好友连接该热点。
2. 同样打开「闲弈」→「创建对局」→ 好友扫码加入。
3. 若好友连不上，页面底部有提示：**“无法连接？请尝试使用手机热点。”**

> 部分公共 Wi-Fi 开了“AP 隔离/客户端隔离”，设备之间互相不可见，此时请改用手机热点。
> 应用不申请定位、蓝牙、Wi-Fi 控制等权限，也不会自动开关 Wi-Fi/热点。

### 3. 对局操作

- 点棋盘交叉点落子；最后一手有红点标记，获胜后红线高亮五连。
- 顶部显示自己执黑/执白、轮到谁、连接状态。
- **悔棋**：发起后需对方在页面点「同意」；对方也可以「拒绝」。
- **认输**：点击后出现页面内确认框（确定/取消），确认后判对方胜。
- **再来一局**：一局结束后发起，对方同意后重开并交换黑白。
- **退出**：点击后出现页面内确认框。主机确认后本局立即结束，好友页面显示连接中断；好友确认后只是离开本局页面（主机对局仍在，好友刷新原页面可凭会话令牌回到该局；要换人则需主机退出后重新创建对局）。
- 好友刷新浏览器：凭 `sessionStorage` 中的随机令牌自动回到原对局。
- 主机按返回键会先确认是否退出对局；退出即销毁本局，服务器只存在于本次进程内。
- 认输/退出的确认框都是页面内元素，不依赖浏览器 `window.confirm`（Android WebView 默认会忽略该对话框）。

## 构建

项目自带完整工具链（`.toolchain/`：Temurin JDK 17、Gradle 8.7、Android SDK 34），依赖已缓存在 `.gradle-home/`，因此本机重新构建不需要再联网。

```powershell
cd D:\dsh测试工作区\QuietGomoku
powershell -ExecutionPolicy Bypass -File tools\build_apk.ps1
```

脚本会构建并复制 APK 到 `dist/`。手动构建等价于：

```powershell
$env:JAVA_HOME="D:\dsh测试工作区\QuietGomoku\.toolchain\jdk"
$env:ANDROID_HOME="D:\dsh测试工作区\QuietGomoku\.toolchain\sdk"
$env:ANDROID_SDK_ROOT=$env:ANDROID_HOME
$env:GRADLE_USER_HOME="D:\dsh测试工作区\QuietGomoku\.gradle-home"
.\.toolchain\gradle\bin\gradle.bat :app:assembleDebug --no-daemon -p .
```

本项目构建环境有两个已知的本地适配（都已在配置里处理，换机器时注意）：

1. **项目路径含中文**：`gradle.properties` 里设置了 `android.overridePathCheck=true`，否则 AGP 会直接拒绝构建。
2. **不使用 `~/.android/debug.keystore`**：`app/build.gradle.kts` 里配置了项目内调试签名（`signingConfigs.localDebug`），因为本机沙箱不允许写用户目录。
3. Gradle 自带 Test Worker 在中文路径下会报 `ClassNotFoundException: GradleWorkerMain`，所以单元测试用 `tools/run_unit_tests.ps1`：先 Gradle 编译测试类，再用 JDK 的 `JUnitCore` 执行。
4. 本机系统临时目录不可写，`tools/` 下的两个脚本会把 `TEMP`/`TMP` 指向项目内 `build/tmp` 后再构建。

换一台电脑构建需要：JDK 17、Android SDK Platform 34、Build-Tools 34.0.0、Gradle 8.7（项目也生成了 `gradlew`，在有网的机器上可直接用 `.\gradlew :app:assembleDebug`）。

## 项目结构

```
QuietGomoku/
├─ app/                          Android 应用（唯一 Activity + WebView + 打包的网页）
│  ├─ src/main/java/.../MainActivity.kt
│  ├─ src/main/assets/www/       网页界面（index.html / style.css / app.js）
│  └─ src/main/res/              字符串、主题、自适应图标
├─ core/                         纯 Kotlin/JVM，无 Android 依赖
│  ├─ Game.kt                    棋盘规则、对局状态机（主机权威、版本号、悔棋/认输/重开）
│  ├─ Net.kt                     手写轻量 HTTP/1.1 服务器（仅局域网来源）
│  ├─ Api.kt                     /api/* 路由、令牌鉴权、状态 JSON
│  ├─ Qr.kt + Png.kt             ZXing 生成二维码矩阵 + 自带灰度 PNG 编码
│  ├─ Lan.kt / Tokens.kt         局域网地址探测、SecureRandom 令牌
│  └─ src/test/kotlin/           33 个单元测试（规则 + HTTP 接口）
├─ harness/                      桌面验收工具：用同一套 core + 网页启动对局
├─ tools/
│  ├─ build_apk.ps1              构建 APK
│  ├─ run_unit_tests.ps1         运行单元测试
│  ├─ e2e_browser_test.py        两个浏览器窗口跑完整联机流程（Playwright + Edge）
│  └─ check_screenshots.py       对截图做像素级校验（棋子数、获胜红线、二维码）
├─ screenshots/                  真实浏览器截图（390×844@2x）
└─ docs/TEST_REPORT.md
```

## 技术要点

- **主机权威**：棋盘、轮次、合法性、胜负全部在主机内存里判定；好友端只负责发送请求和渲染。
- **接口**：HTTP + JSON，无 WebSocket。好友端每 400 ms 轮询 `/api/state`。
- **鉴权**：主机令牌/好友令牌均为 32 字节 `SecureRandom` 十六进制；邀请令牌单次使用，第三名玩家返回 409。
- **防重复/过期落子**：状态带单调递增版本号 `v`，落子要带上当前版本；重复落子、过期版本、非本回合一律拒绝。
- **网络安全**：服务器只接受本机/局域网来源（回环、`10/8`、`172.16/12`、`192.168/16`、IPv6 ULA），拒绝公网地址；不申请端口转发、不做内网穿透；WebView 只允许打开 `http://127.0.0.1:<本局端口>/` 页面。
- **明文 HTTP**：局域网内只传输低敏感的对局数据（棋盘、轮次、令牌），最短路径、无证书依赖；令牌不出局域网。
- **运行时无外网**：网页不引用任何 CDN，二维码在本地由 ZXing 生成并编码成 PNG。

### HTTP 接口简表

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/`、`/j/<邀请令牌>` | 主机/好友页面 |
| GET | `/api/state?t=<令牌>` | 拉取对局状态（含棋盘 225 字符、轮次、胜负、`v`） |
| GET | `/api/info?t=<主机令牌>` | 主机查看邀请链接/局域网地址 |
| GET | `/api/qr.png?t=<主机令牌>` | 邀请二维码 PNG |
| POST | `/api/join` | `{invite}` 加入，返回 `{token,color}` |
| POST | `/api/move` | `{t,x,y,v}` 落子 |
| POST | `/api/undo` | `{t,action:request/accept/reject}` 悔棋 |
| POST | `/api/resign` | `{t}` 认输 |
| POST | `/api/restart` | `{t,action:request/accept/reject}` 再来一局 |
| POST | `/api/close` | `{t}` 仅主机：结束对局 |

## 测试

```powershell
# 单元测试（33 个：规则、HTTP 接口、JSON、二维码 PNG）
powershell -ExecutionPolicy Bypass -File tools\run_unit_tests.ps1

# 浏览器端到端验收（需要 Playwright + 本机 Edge，会自己启动 harness 服务器）
python tools\e2e_browser_test.py
python tools\check_screenshots.py
```

最近一次结果：**单元测试 33/33 通过；浏览器 E2E 16 个场景全部通过**（含加入、落子、占位拒绝、悔棋、五连获胜、再来一局换色、刷新重连、主机认输、好友认输、断网恢复、第三名玩家被拒、主机退出确认）。详细结果与已知限制见 [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md)。

**重要说明**：以上浏览器测试是桌面 Edge 上跑的同一套网页 + 同一套 core 代码，**不等于两台真机在同一 Wi-Fi/热点下的验收**。真机安装、Android WebView 渲染、真实 Wi-Fi 与热点连通性仍需用户用两台手机验证（当前环境没有 Android 设备/模拟器可用）。

## 已知限制

- 没有 AI 对手、分析、棋谱/回放、公开匹配、排行、聊天、登录、云同步、观战、统计（均非本期范围）。
- 对局只存在于主机进程内存中：不写数据库、不写文件、没有棋谱/回放/统计，所以不会随对局次数增长占用手机存储。主机退出对局、App 进程被杀或手机重启后对局即结束，不支持恢复；主机只是断网时对局暂时留在内存里、好友连不上（恢复同一网络且进程未被杀时可继续）。
- 服务器绑定全部网卡（`0.0.0.0`）但仅接受局域网来源；不提供公网访问，也不做端口映射。
- 端口每局随机，好友需扫码或复制链接；主机锁屏/切后台时间过长可能被系统回收。
- 仅竖屏；平板/大屏未做专门适配（画布最大宽度 520 px）。
- 声音/振动默认关闭且未提供开关（本期范围外）。
- 中文路径构建适配、Gradle Test Worker 绕过方式见上文“构建”。

## 第三方

- ZXing core 3.5.3（二维码矩阵，Apache-2.0）
- Kotlin 标准库（Apache-2.0）
- 详见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)

## 状态

本地交付：源码 + 可安装 APK + 文档 + 截图。未上架应用商店、未做公网部署、未推送远程仓库。
