# 上传到 GitHub 与评委访问指南

目标仓库：**<https://github.com/Electroboypromax/quiet-gomoku>**（Public）。

本地仓库已经准备好：分支已改为 `main`，`origin` 已指向上面的地址，视频已加入 `.gitignore`，README 已改为面向评审查阅的版本。
你只需要在 GitHub 上建好空仓库，然后在**你自己的终端**里执行一次 `git push`（首次推送会弹出 GitHub 登录，需要你本人点授权）。

## 一、在 GitHub 上创建空仓库（1 分钟）

1. 打开 <https://github.com/new>。
2. **Repository name** 填 `quiet-gomoku`。
3. **Description** 填：`局域网双人五子棋 Android 应用：主机开房，好友浏览器扫码即玩，无需安装与注册`。
4. 选择 **Public**。
5. **不要**勾选 “Add a README file”“Add .gitignore”“Choose a license”（否则远端会有提交，首推会冲突）。
6. 点 **Create repository**。

## 二、推送（在你自己的 PowerShell 里执行）

```powershell
cd D:\dsh测试工作区\QuietGomoku
git push -u origin main
```

首次推送会弹出 **Git Credential Manager** 窗口：

- 选 **Sign in with your browser** → 浏览器里登录 GitHub → 授权；
- 成功后回到终端，应看到 `main -> main` 的推送结果。

如果弹的是账号密码框（老版本 Git），**密码位置填 Personal Access Token**，不是 GitHub 登录密码：
GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token，
勾选 `repo` 权限，生成后复制（只显示一次），粘贴到密码框。

如果卡在连接阶段（本机有系统代理 127.0.0.1:7897 时可选用）：

```powershell
git config --global http.proxy http://127.0.0.1:7897
# 推送成功后如需取消代理：
# git config --global --unset http.proxy
```

## 三、推送后 5 项检查

1. 浏览器打开 <https://github.com/Electroboypromax/quiet-gomoku>，确认文件树里有 `README.md`、`app/`、`core/`、`docs/`、`dist/`、`screenshots/`。
2. 确认 **没有** `screenshots/闲弈_演示视频.mp4`、`.toolchain/`、`.gradle-home/`、`build/`。
3. README 里的截图能正常显示（`screenshots/*.png` 是相对路径）。
4. 用**无痕窗口**再打开一次，确认未登录也能看（Public 验证）；把链接发给朋友试一次。
5. 点开 `docs/TEST_REPORT.md`、`dist/` 里的 APK 链接，确认能查看 / 下载。

## 四、创建 Release（推荐，评委下载 APK 最方便）

仓库页右侧 **Releases** → **Create a new release**：

- **Choose a tag**：输入 `v1.0.0` → **Create new tag on publish**；
- **Release title**：`闲弈 Quiet Gomoku v1.0`；
- 描述可填：`首个可安装版本：局域网双人五子棋，debug 签名，仅用于评审安装体验。`
- 附件上传：`dist/QuietGomoku-1.0-debug.apk`（1.17 MB），可选再传 `dist/闲弈QuietGomoku-参赛展示.pptx`；
- 点 **Publish release**。

之后 README 里的 APK 位置就可以改为 Release 下载链接（可选，非必须）。

> 演示视频 140 MB，**不要上传到仓库**（GitHub 普通文件单文件上限 100 MB）。按比赛要求随平台提交即可；
> 如果平台对上传体积有限制，可用下面的命令压出一个约 20–30 MB 的版本（保留原文件）：
>
> ```powershell
> ffmpeg -i "screenshots\闲弈_演示视频.mp4" -c:v libx264 -crf 24 -preset medium -c:a aac -b:a 128k -movflags +faststart "screenshots\闲弈_演示视频_压缩.mp4"
> ```

## 五、仓库展示优化（可选，3 分钟）

仓库页右上 **About**（齿轮图标）：

- **Description**：`局域网双人五子棋 Android 应用：主机开房，好友浏览器扫码即玩，无需安装与注册`
- **Website**：留空，或填比赛作品页（如有）
- **Topics**：`android` `kotlin` `gomoku` `five-in-a-row` `lan` `webview` `offline` `http-server` `p2p`

## 六、常见问题

| 现象 | 原因 / 处理 |
| --- | --- |
| `remote: Repository not found` | 仓库还没创建，或名称/用户名拼错；确认是 `Electroboypromax/quiet-gomoku` |
| `src refspec main does not match any` | 本地分支没改名；执行 `git branch -M main` 后再推 |
| `Authentication failed` | 用 PAT 代替密码；或 `git credential-manager configure` 后重试，让 GCM 弹浏览器登录 |
| `error: RPC failed; HTTP 443` / 超时 | 网络问题；配代理（见上文）或换网络重试 |
| 误把视频 `git add` 了 | `git reset screenshots/闲弈_演示视频.mp4` 即可（`.gitignore` 已加 `*.mp4`，正常不会再被跟踪） |
| 推送后才发现要改历史/删大文件 | 在**推送前**处理最简单；已推送且视频未入库的话无需处理 |
| 想改 commit 作者名 | 目前提交作者是 `QuietGomoku <quietgomoku@local>`（本地工具身份）。本地已把后续提交配置为 `Electroboypromax`；如需改写历史作者，可先在本地执行 `git filter-branch`，再 `git push --force`（仅在自己仓库、未公开前做） |

## 七、隐私与合规检查（提交前过一遍）

- [ ] 仓库里没有演示视频（`*.mp4` 已被忽略）
- [ ] 没有 `.toolchain/`、`.gradle-home/`、`build/`、`local.properties`
- [ ] 没有 API Key、密码、个人手机号、家庭 Wi-Fi 名称等敏感信息
- [ ] `app/quietgomoku-debug.keystore` 是**调试签名**，仅用于本地安装（README 已注明，不是发布密钥）
- [ ] 截图与视频里若出现个人信息（通知横幅、头像、手机号、定位），已打码或避开
- [ ] 比赛规则若要求“作品在评审期间保持可访问”，评审结束前不要删仓库或改私有

## 八、评委访问方式（可直接写进提交材料）

- 源码与文档：<https://github.com/Electroboypromax/quiet-gomoku>
- APK 下载：仓库 `dist/QuietGomoku-1.0-debug.apk`，或 Releases 页的 `v1.0` 附件
- 演示视频：随比赛平台提交（≤3 分钟）
- 快速了解：README 顶部的「评审快速查看」与 `docs/TEST_REPORT.md`
