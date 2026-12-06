# 测试报告 — 闲弈 Quiet Gomoku

日期：2026-12-06
环境：Windows 10/11 中文路径工作区 `D:\dsh测试工作区\QuietGomoku`，项目自带 Temurin JDK 17.0.21、Gradle 8.7、Android SDK Platform 34 / Build-Tools 34.0.0，无 Android 真机与模拟器。

## 1. 单元测试（33/33 通过）

执行方式：

```powershell
powershell -ExecutionPolicy Bypass -File tools\run_unit_tests.ps1
```

> Gradle 自带 Test Worker 在含中文的绝对路径下会 `ClassNotFoundException: worker.org.gradle.process.internal.worker.GradleWorkerMain`，因此脚本先用 `:core:testClasses` 编译，再用 JDK `JUnitCore` 直接执行，测试代码与断言完全一致。输出：`OK (33 tests)`。
> 另：本机系统临时目录不可写，脚本把 `TEMP`/`TMP` 指向 `build/tmp`，测试中的 `ImageIO` 也关闭了磁盘缓存，避免环境因素导致误报。

| 测试类 | 数量 | 覆盖点 |
| --- | ---: | --- |
| `GameRulesTest` | 7 | 横/竖/两种斜向五连、六连以上、棋盘四边、被对方隔断、四连不算胜 |
| `RoomFlowTest` | 11 | 加入分配白方、错误邀请 403、第三名玩家 409、越界 400、非本回合/过期版本/重复落子 409、横向五连结束且禁止继续落子、满盘和棋、悔棋申请-同意-恢复回合并禁止落子期间落子、拒绝悔棋、认输、再来一局交换黑白并清盘、仅主机可结束对局、版本号递增 |
| `HttpApiTest` | 10 | 静态页面/资源、`/j/<invite>`、404、`/api/info` 与二维码 PNG 签名、未授权 401、加入与第三名玩家 409、错误邀请 403、双方交替落子、过期版本/占位/非本回合 409、五连获胜、悔棋申请与确认、认输、再来一局换色、仅主机可 `close`（好友 403、关闭后加入 410）、非法 JSON 400 |
| `JsonTest` | 4 | 写出/解析对象、转义与负数、拒绝非法 JSON、Raw 片段 |
| `QrPngTest` | 1 | 二维码是合法 PNG（ImageIO 可解码、宽高相等、含黑白模块） |

其他静态校验：

- APK 元数据（`aapt2 dump badging`）：包名 `com.quietgomoku`，label `闲弈`，minSdk 26 / targetSdk 34，权限仅 `android.permission.INTERNET`，入口 `com.quietgomoku.app.MainActivity`。
- APK 签名（`apksigner verify --print-certs`）：`CN=QuietGomoku Debug, O=Local, C=CN`，SHA-256 `74CA26E67AB5D43A36D4137D0F7DC7E41D81D0D14EC17E205642B8B1176650FE`。
- APK 内容：`classes.dex` 2.9 MB，含 `assets/www/index.html`、`app.js`、`style.css`（离线可用，无 CDN 引用）；已核对 APK 内的 `app.js` 含页面内确认框代码（`confirm-resign` / `confirm-exit`），不含实际调用的 `window.confirm`。

## 2. 浏览器端到端验收（16 个场景全部通过）

执行方式（需要本机 Edge，Python Playwright；脚本会自动启动 `harness` 服务器，端口随机）：

```powershell
python tools\e2e_browser_test.py
```

脚本使用项目 `core` 模块与 `app/src/main/assets/www` 下的真实网页，启动与 Android 端完全相同的 HTTP 服务器；主机与好友各用一个独立的 Edge 上下文（390×844@2x，移动模拟），好友通过**局域网 IP 邀请链接**（本机 `192.168.220.1`）加入，走真实网卡路径而不是回环。

| # | 场景 | 断言要点 |
| --- | --- | --- |
| 1 | 主机创建对局 | 等待页出现、邀请二维码成功解码渲染（naturalWidth > 200）、邀请链接含 `/j/<邀请令牌>` |
| 2 | 好友扫码/浏览器加入 | 好友进入对局页、主机检测到加入、主机执黑 / 好友执白、黑先 |
| 3 | 主机落子同步 | 双方画布交叉点 (7,7) 均出现黑子，轮次正确翻转 |
| 4 | 点击已有棋子 | 好友端出现“这里已经有棋子”提示，棋盘不变 |
| 5 | 好友落子 | (8,8) 白子双方可见 |
| 6 | 悔棋 | 主机申请 → 好友出现确认框 → 同意后 (8,8) 清空、轮次回到白方 |
| 7 | 五连获胜 | 黑方连成 5 子后双方显示“你赢了/对方获胜”，获胜红线红色像素校验通过，禁止继续落子 |
| 8 | 再来一局 | 好友同意后双方黑白交换（主机执白/好友执黑），棋盘清空 |
| 9 | 好友刷新页面 | 凭 sessionStorage 令牌恢复原身份与棋局，落子仍同步 |
| 10 | **主机认输** | 点“认输”出现页面内确认框（“确定认输”、按钮“确定/取消”），确认后主机判负、好友显示“你赢了”，出现“再来一局” |
| 11 | 认输后再来一局 | 双方再次交换黑白，主机回到执黑 |
| 12 | **好友认输** | 好友点“认输”同样走页面内确认框，确认后判主机获胜 |
| 13 | 再次再来一局 | 为断网/退出测试准备进行中的对局（主机执白、好友执黑） |
| 14 | 好友短暂断网恢复 | 好友离线后主机显示“对方连接中断”，恢复后提示消失并可继续落子 |
| 15 | 第三名玩家 | 打开邀请链接显示“对局已满，无法加入。” |
| 16 | **主机退出** | 点“退出”出现页面内确认框（“退出后对局立即结束…”），确认后主机回到结束提示页、好友看到连接中断 |

结果：`E2E_PASS`，16 步全过；页面无 JS 异常，控制台仅有断网/主机退出/第三名玩家 409 这些**预期内**的网络错误（已白名单）。

## 3. 截图校验（程序化像素检查）

模型不直接看图，因此 `tools/check_screenshots.py` 从截图中定位木色棋盘（714×715 px），在 225 个交叉点采样棋子颜色，并统计获胜红线像素（排除木板棕色纹理的干扰）：

| 截图 | 黑子 | 白子 | 红色像素 | 期望 |
| --- | ---: | ---: | ---: | --- |
| `host-turn.png` / `guest-turn.png` | 0 | 0 | 0 | 空棋盘 ✔ |
| `host-win.png` / `guest-win.png` | 6 | 5 | 191 | 6 黑 + 5 白 + 获胜红线 ✔ |
| `host-restart.png` | 0 | 0 | 0 | 新局空棋盘 ✔ |
| `host-playing-white.png` | 0 | 0 | 0 | 换色后新局空棋盘 ✔ |
| `host-resign-confirm.png` | 1 | 1 | 12 | 认输确认框出现时的棋盘（1 黑 1 白） ✔ |
| `host-resigned.png` | 1 | 1 | 12 | 认输后结算画面（1 黑 1 白） ✔ |
| `host-opponent-offline.png` | 0 | 0 | 0 | 断线瞬间空棋盘 ✔ |
| `guest-host-exited.png` | 1 | 1 | 12 | 退出前最后一手棋（1 黑 1 白） ✔ |
| `host-waiting.png` | — | — | — | 二维码黑色模块 15945 px，邀请页正常 ✔ |
| `host-exited.png` | — | — | — | 已回到结束提示页、无棋盘 ✔ |

结果：`SCREENSHOT_PASS`。

## 4. 未验证 / 需要用户完成的部分

1. **两台真机在同一 Wi-Fi 下**的对局（本机无 Android 设备、无模拟器，无法安装 APK）。
2. **两台真机在主机热点下**的对局，以及不同路由器“AP 隔离”环境。
3. **Android WebView** 上的实际渲染、触控映射与系统返回键行为（网页逻辑已在 Edge 移动模拟下验证）。
4. Android 8/9/10/12/13/14 各版本、不同厂商 ROM 的权限与后台行为差异。
5. 手机锁屏/切后台较久后，系统回收进程对主机服务器的影响。
6. 长时间对局的内存/发热/耗电表现。

建议验收路径：主机手机装 APK → 创建对局 → 好友手机扫码 → 按 README“对局操作”逐项走悔棋、认输、再来一局、刷新、退出；再切换到手机热点重复一遍。

## 5. 复现命令

```powershell
cd D:\dsh测试工作区\QuietGomoku

# 单元测试
powershell -ExecutionPolicy Bypass -File tools\run_unit_tests.ps1

# 浏览器 E2E + 截图校验（需要 Playwright 与本机 Edge）
python tools\e2e_browser_test.py
python tools\check_screenshots.py

# 重新构建 APK（输出到 dist/）
powershell -ExecutionPolicy Bypass -File tools\build_apk.ps1
```

## 6. 修复记录

### 2026-12-06：主机（WebView 内）无法认输/退出

- **现象**：主机手机（APK，WebView 页面）点“认输”“退出”没有反应；好友用浏览器则一切正常。
- **根因**：旧版页面用 `window.confirm()` 做二次确认。Android WebView 对未定制 `WebChromeClient` 的 `confirm()` 对话框默认不显示、直接返回 `false`，因此确认分支永远不执行；普通浏览器里 `confirm()` 正常，所以好友端没这个问题。
- **修复**：
  1. 认输/退出改为页面内确认框（复用 `#prompt`：文案 + “确定/取消”），完全去掉对 `window.confirm` 的依赖；
  2. “退出对局”按钮对主机和好友都显示：主机退出 = 立即结束对局，好友退出 = 离开本局页面；
  3. `MainActivity` 增加 `WebChromeClient`，把 JS 控制台日志转发到 logcat，便于以后排查网页问题。
- **验证**：E2E 从 12 步扩展到 16 步，新增主机认输、好友认输、主机退出三处页面内确认框的完整断言；截图新增 `host-resign-confirm.png`、`host-resigned.png`、`host-playing-white.png`，全部通过像素校验；APK 已重新构建，SHA-256 `3C04873A28C8751FB86D4AF02F2C8902C48454A7348AC088A273CD61ABDA74A3`。
