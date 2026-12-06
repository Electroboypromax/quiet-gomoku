# 第三方组件声明

本项目在运行时与构建时使用了以下第三方组件。所有运行时组件均已打包进 APK，应用运行时不需要访问互联网获取任何资源。

## 运行时依赖

### ZXing core 3.5.3

- 用途：在本地把邀请链接编码为二维码矩阵（`core/src/main/kotlin/com/quietgomoku/core/Qr.kt`）。
- 许可证：Apache License 2.0
- 项目主页：https://github.com/zxing/zxing
- 许可证全文：https://www.apache.org/licenses/LICENSE-2.0
- 说明：仅使用 `core` 模块的纯 Java 编码逻辑；PNG 编码为本项目自写（`Png.kt`，java.util.zip + CRC32），未使用 ZXing 的 JavaSE/AWT 相关模块。

### Kotlin 标准库 2.0.21

- 用途：Kotlin 运行时标准库。
- 许可证：Apache License 2.0
- 项目主页：https://kotlinlang.org/
- 许可证全文：https://www.apache.org/licenses/LICENSE-2.0

## 构建期工具（不随 APK 分发）

- Android Gradle Plugin 8.5.2、Gradle 8.7、Android SDK Platform 34、Build-Tools 34.0.0 — Apache License 2.0 / Android SDK 许可
- Temurin JDK 17（Eclipse Temurin）— GPLv2 with Classpath Exception
- JUnit 4.13.2（仅测试）— Eclipse Public License 1.0
- Hamcrest core 1.3（仅测试）— BSD 许可证

## 本项目原创部分

- 棋盘规则与胜负判定、对局状态机、HTTP 服务器、JSON 读写、PNG 编码、二维码渲染流程、网页界面、Android 外壳代码均为本项目原创。
- 应用图标为项目内自行绘制的矢量图形（`app/src/main/res/drawable/ic_launcher_*.xml`），未使用第三方素材。
- 调试签名密钥 `app/quietgomoku-debug.keystore` 为本项目现场生成，仅用于本地安装验收，不是发布密钥。
