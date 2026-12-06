#!/usr/bin/env python
"""浏览器端到端验收：用真实 Edge（Playwright）跑完整局域网对局闭环。

说明：这是浏览器/桌面级验证，不等于两台真机在同一 Wi-Fi / 热点下的验收；
真机验收需要用户按 README 步骤自行完成。脚本会自动启动项目内的 harness
服务器（与 Android 端共用同一套 core 代码），全程只访问本机/局域网地址。
"""
import os
import re
import subprocess
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WWW = os.path.join(ROOT, "app", "src", "main", "assets", "www")
JAVA = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java.exe")
LIB_DIR = os.path.join(ROOT, "harness", "build", "install", "harness", "lib")
LOG_PATH = os.path.join(ROOT, "build", "logs", "e2e-harness.log")
SHOTS = os.path.join(ROOT, "screenshots")

CLICK_JS = """([x, y]) => {
  const canvas = document.getElementById('board');
  const rect = canvas.getBoundingClientRect();
  const size = canvas.clientWidth;
  const pad = Math.round(size * 0.055);
  const cell = (size - pad * 2) / 14;
  const cx = rect.left + pad + x * cell;
  const cy = rect.top + pad + y * cell;
  canvas.dispatchEvent(new MouseEvent('click', {bubbles: true, clientX: cx, clientY: cy}));
  return {cx, cy, size};
}"""

PROBE_JS = """([x, y]) => {
  const canvas = document.getElementById('board');
  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const size = canvas.clientWidth;
  const pad = Math.round(size * 0.055);
  const cell = (size - pad * 2) / 14;
  const px = Math.round((pad + x * cell + cell * 0.13) * dpr);
  const py = Math.round((pad + y * cell + cell * 0.13) * dpr);
  const d = ctx.getImageData(px, py, 1, 1).data;
  const lum = d[0] * 0.299 + d[1] * 0.587 + d[2] * 0.114;
  return {r: d[0], g: d[1], b: d[2], lum: lum,
          kind: lum < 90 ? 'black' : (lum > 228 ? 'white' : 'empty')};
}"""

CENTER_PROBE_JS = """([x, y]) => {
  const canvas = document.getElementById('board');
  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const size = canvas.clientWidth;
  const pad = Math.round(size * 0.055);
  const cell = (size - pad * 2) / 14;
  const px = Math.round((pad + x * cell) * dpr);
  const py = Math.round((pad + y * cell) * dpr);
  const d = ctx.getImageData(px, py, 1, 1).data;
  return {r: d[0], g: d[1], b: d[2]};
}"""

VIEWPORT = {"width": 390, "height": 844}


def wait_until(fn, desc, timeout=10.0):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            if fn():
                return
        except Exception as exc:  # noqa: BLE001
            last = exc
        time.sleep(0.15)
    raise AssertionError("等待超时: " + desc + (" / " + repr(last) if last else ""))


def start_server():
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    env = dict(os.environ)
    env["JAVA_HOME"] = os.path.join(ROOT, ".toolchain", "jdk")
    log_file = open(LOG_PATH, "w", encoding="utf-8")
    command = [
        JAVA,
        "-cp",
        os.path.join(LIB_DIR, "*"),
        "com.quietgomoku.harness.MainKt",
        WWW,
        "0",
    ]
    proc = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log_file, stderr=subprocess.STDOUT)
    info = {}
    deadline = time.time() + 40
    while time.time() < deadline:
        time.sleep(0.2)
        try:
            with open(LOG_PATH, encoding="utf-8", errors="replace") as handle:
                content = handle.read()
        except OSError:
            continue
        for key in ("HOST_URL", "INVITE_URL", "INVITE_TOKEN", "PORT"):
            match = re.search(key + r"=(.+)", content)
            if match:
                info[key] = match.group(1).strip()
        if all(key in info for key in ("HOST_URL", "INVITE_URL", "INVITE_TOKEN", "PORT")):
            return proc, info
    proc.terminate()
    raise RuntimeError("harness 未能在 40 秒内启动，见 " + LOG_PATH)


def lan_reachable(url):
    import requests

    try:
        response = requests.get(url + "/", timeout=4)
        return response.status_code == 200
    except Exception:  # noqa: BLE001
        return False


class Runner:
    def __init__(self, info):
        self.info = info
        self.steps = []
        self.console_errors = []
        self.page_errors = []
        self.guest_url_mode = "unknown"

    def step(self, text):
        self.steps.append(text)
        print("[STEP] " + text, flush=True)

    def check(self, condition, message):
        if not condition:
            raise AssertionError(message)

    def cell_kind(self, page, x, y):
        return page.evaluate(PROBE_JS, [x, y])["kind"]

    def wait_kind(self, page, x, y, expected, desc):
        wait_until(lambda: self.cell_kind(page, x, y) == expected, desc)

    def click_cell(self, page, x, y):
        page.evaluate(CLICK_JS, [x, y])

    def shot(self, page, name):
        os.makedirs(SHOTS, exist_ok=True)
        path = os.path.join(SHOTS, name)
        page.screenshot(path=path)
        print("[SHOT] " + path, flush=True)

    def text(self, page, selector):
        return page.locator(selector).inner_text().strip()

    def wait_text(self, page, selector, expected, desc, timeout=10.0):
        wait_until(
            lambda: page.locator(selector).is_visible() and self.text(page, selector) == expected,
            desc + "（期望 " + expected + "）",
            timeout,
        )

    def visible(self, page, selector):
        return page.locator(selector).is_visible()

    def wait_visible(self, page, selector, desc, timeout=10.0):
        wait_until(lambda: page.locator(selector).is_visible(), desc, timeout)

    def wait_hidden(self, page, selector, desc, timeout=10.0):
        wait_until(lambda: not page.locator(selector).is_visible(), desc, timeout)


def run():
    proc, info = start_server()
    print("[INFO] " + repr(info), flush=True)
    host_url = info["HOST_URL"]
    token = info["INVITE_TOKEN"]
    loopback_invite = "http://127.0.0.1:" + info["PORT"] + "/j/" + token
    lan_invite = info["INVITE_URL"]

    from playwright.sync_api import sync_playwright

    runner = Runner(info)
    screenshots = []
    try:
        with sync_playwright() as p:
            launch_args = [
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
                "--disable-backgrounding-occluded-windows",
            ]
            browser_host = p.chromium.launch(channel="msedge", headless=True, args=launch_args)
            browser_guest = p.chromium.launch(channel="msedge", headless=True, args=launch_args)

            host_ctx = browser_host.new_context(viewport=VIEWPORT, device_scale_factor=2, is_mobile=True, has_touch=True)
            guest_ctx = browser_guest.new_context(viewport=VIEWPORT, device_scale_factor=2, is_mobile=True, has_touch=True)
            host = host_ctx.new_page()
            guest = guest_ctx.new_page()

            def collect(page, label):
                page.on("pageerror", lambda exc, lb=label: runner.page_errors.append(lb + ": " + str(exc)))
                page.on(
                    "console",
                    lambda msg, lb=label: runner.console_errors.append(lb + ": " + msg.text)
                    if msg.type == "error"
                    else None,
                )

            collect(host, "host")
            collect(guest, "guest")
            host.on("dialog", lambda dialog: dialog.accept())

            # 1. 主机创建对局：等待页、二维码、邀请链接
            runner.step("主机打开本机页面并显示邀请二维码")
            host.goto(host_url)
            runner.wait_visible(host, "#waitView", "主机等待页可见")
            wait_until(lambda: host.evaluate("document.getElementById('qrImg').naturalWidth") > 0, "二维码图片加载")
            wait_until(lambda: host.evaluate("document.getElementById('qrImg').naturalWidth") > 200, "二维码图片尺寸合理")
            invite_link = host.locator("#inviteLink").input_value()
            runner.check(invite_link.endswith("/j/" + token), "邀请链接应包含邀请令牌: " + invite_link)
            runner.shot(host, "host-waiting.png")
            screenshots.append("host-waiting.png")

            # 2. 好友用浏览器打开邀请链接（优先走局域网地址，失败则回环地址）
            runner.step("好友通过浏览器打开邀请链接加入对局")
            if lan_reachable(lan_invite):
                guest_url = lan_invite
                runner.guest_url_mode = "lan"
            else:
                guest_url = loopback_invite
                runner.guest_url_mode = "loopback"
            print("[INFO] 好友入口=" + guest_url, flush=True)
            guest.goto(guest_url)
            runner.wait_visible(guest, "#gameView", "好友进入对局页")
            runner.wait_visible(host, "#gameView", "主机检测到好友加入并进入对局页")
            runner.wait_text(host, "#colorChip", "执黑", "主机执黑")
            runner.wait_text(guest, "#colorChip", "执白", "好友执白")
            runner.wait_text(host, "#turnText", "轮到你落子", "开局轮到黑方")
            runner.shot(host, "host-turn.png")
            runner.shot(guest, "guest-turn.png")
            screenshots += ["host-turn.png", "guest-turn.png"]

            # 3. 主机落子，双方看到同一枚棋子
            runner.step("主机在 (7,7) 落黑子，双方同步")
            runner.click_cell(host, 7, 7)
            runner.wait_text(host, "#turnText", "等待对方落子", "主机等待白方")
            runner.wait_text(guest, "#turnText", "轮到你落子", "好友轮到落子")
            runner.wait_kind(host, 7, 7, "black", "主机端 (7,7) 显示黑子")
            runner.wait_kind(guest, 7, 7, "black", "好友端 (7,7) 显示黑子")

            # 4. 点击已有棋子的位置被拒绝
            runner.step("好友点击已有棋子位置，界面给出提示且不改变棋局")
            runner.click_cell(guest, 7, 7)
            wait_until(lambda: guest.locator("#toast").is_visible(), "出现占用提示")
            runner.check("已经有棋子" in runner.text(guest, "#toast"), "提示文案应说明位置已被占用")
            runner.check(runner.cell_kind(guest, 7, 7) == "black", "占用点击不应改变棋盘")

            # 5. 好友落子
            runner.step("好友在 (8,8) 落白子")
            runner.click_cell(guest, 8, 8)
            runner.wait_text(guest, "#turnText", "等待对方落子", "好友等待黑方")
            runner.wait_text(host, "#turnText", "轮到你落子", "主机轮到落子")
            runner.wait_kind(host, 8, 8, "white", "主机端 (8,8) 显示白子")

            # 6. 悔棋：申请 + 对方同意
            runner.step("主机申请悔棋，好友同意，双方回退到落子前")
            host.locator("#undoBtn").click()
            runner.wait_text(host, "#turnText", "等待对方确认悔棋", "主机等待悔棋确认")
            runner.wait_visible(guest, "#prompt", "好友收到悔棋确认框")
            runner.check("悔棋" in runner.text(guest, "#promptText"), "确认框应说明悔棋")
            guest.locator("#promptYes").click()
            runner.wait_hidden(guest, "#prompt", "确认框关闭")
            runner.wait_kind(host, 8, 8, "empty", "悔棋后 (8,8) 清空")
            runner.wait_text(guest, "#turnText", "轮到你落子", "悔棋后仍由白方落子")

            # 7. 下到黑方五连获胜
            runner.step("双方交替落子直至黑方五连获胜")
            black_row = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)]
            white_row = [(0, 5), (1, 5), (2, 5), (3, 5), (10, 10)]
            for index, cell in enumerate(black_row):
                # 悔棋后停在白方回合，所以每轮先让白方落子
                runner.wait_text(guest, "#turnText", "轮到你落子", "轮到白方第 " + str(index + 1) + " 手")
                runner.click_cell(guest, white_row[index][0], white_row[index][1])
                runner.wait_kind(host, white_row[index][0], white_row[index][1], "white", "主机端看到白子 " + str(white_row[index]))

                runner.wait_text(host, "#turnText", "轮到你落子", "轮到黑方第 " + str(index + 1) + " 手")
                runner.click_cell(host, cell[0], cell[1])
                if index < len(black_row) - 1:
                    runner.wait_kind(guest, cell[0], cell[1], "black", "好友端看到黑子 " + str(cell))

            runner.wait_text(host, "#turnText", "你赢了", "主机判定获胜")
            runner.wait_text(guest, "#turnText", "对方获胜", "好友判定对方获胜")
            runner.wait_text(host, "#banner", "你赢了", "主机结算横幅")
            runner.wait_visible(host, "#restartBtn", "出现再来一局按钮")
            center = host.evaluate(CENTER_PROBE_JS, [1, 0])
            runner.check(center["r"] > center["g"] + 30 and center["r"] > center["b"] + 30, "获胜连线应有红色高亮")
            runner.check(not runner.visible(host, "#resignBtn"), "对局结束后不再显示认输按钮")
            runner.shot(host, "host-win.png")
            runner.shot(guest, "guest-win.png")
            screenshots += ["host-win.png", "guest-win.png"]

            # 8. 再来一局：交换黑白
            runner.step("再来一局，双方黑白交换")
            host.locator("#restartBtn").click()
            runner.wait_visible(guest, "#prompt", "好友收到再来一局确认框")
            guest.locator("#promptYes").click()
            runner.wait_text(host, "#colorChip", "执白", "再来一局后主机执白")
            runner.wait_text(guest, "#colorChip", "执黑", "再来一局后好友执黑")
            runner.wait_hidden(host, "#banner", "结算横幅消失")
            runner.wait_kind(host, 0, 0, "empty", "新对局棋盘已清空")
            runner.wait_text(guest, "#turnText", "轮到你落子", "新对局黑方先手")
            runner.shot(host, "host-restart.png")
            screenshots.append("host-restart.png")

            # 9. 好友刷新页面后凭会话令牌恢复身份与棋局
            runner.step("好友刷新页面，凭 sessionStorage 令牌自动恢复对局")
            guest.reload()
            runner.wait_visible(guest, "#gameView", "刷新后仍在同一局中")
            runner.wait_text(guest, "#colorChip", "执黑", "刷新后身份保持执黑")
            runner.click_cell(guest, 7, 7)
            runner.wait_kind(host, 7, 7, "black", "刷新后好友的落子同步给主机")
            runner.wait_text(host, "#turnText", "轮到你落子", "主机轮到落子")
            runner.click_cell(host, 8, 8)
            runner.wait_kind(guest, 8, 8, "white", "主机的落子同步给刷新后的好友")

            # 10. 主机认输（页面内确认框，兼容 Android WebView）
            runner.step("主机认输：页面内确认框生效并判好友获胜")
            host.locator("#resignBtn").click()
            runner.wait_visible(host, "#prompt", "主机出现认输确认框")
            runner.check("确定认输" in runner.text(host, "#promptText"), "主机认输确认框文案")
            runner.check(runner.text(host, "#promptYes") == "确定", "确认按钮文案应为“确定”")
            runner.shot(host, "host-resign-confirm.png")
            screenshots.append("host-resign-confirm.png")
            host.locator("#promptYes").click()
            runner.wait_text(host, "#turnText", "对方获胜", "主机认输后判负")
            runner.wait_text(guest, "#turnText", "你赢了", "好友看到自己获胜")
            runner.wait_text(host, "#banner", "对方获胜", "主机结算横幅")
            runner.wait_visible(host, "#restartBtn", "认输后出现再来一局按钮")
            runner.shot(host, "host-resigned.png")
            screenshots.append("host-resigned.png")

            # 11. 再来一局：再次交换黑白
            runner.step("认输后再来一局，双方再次交换黑白")
            host.locator("#restartBtn").click()
            runner.wait_visible(guest, "#prompt", "好友收到再来一局确认框")
            guest.locator("#promptYes").click()
            runner.wait_text(host, "#colorChip", "执黑", "重新开局后主机执黑")
            runner.wait_text(guest, "#colorChip", "执白", "重新开局后好友执白")
            runner.wait_hidden(host, "#banner", "结算横幅消失")

            # 12. 好友认输
            runner.step("好友认输：页面内确认框生效并判主机获胜")
            guest.locator("#resignBtn").click()
            runner.wait_visible(guest, "#prompt", "好友出现认输确认框")
            runner.check("确定认输" in runner.text(guest, "#promptText"), "好友认输确认框文案")
            guest.locator("#promptYes").click()
            runner.wait_text(host, "#turnText", "你赢了", "好友认输后主机获胜")
            runner.wait_text(guest, "#turnText", "对方获胜", "好友看到自己认输")
            runner.wait_visible(host, "#restartBtn", "好友认输后出现再来一局按钮")

            # 13. 再来一局：为断网与退出测试准备进行中的对局
            runner.step("再次再来一局，为断网与退出测试准备进行中的对局")
            host.locator("#restartBtn").click()
            runner.wait_visible(guest, "#prompt", "好友收到再来一局确认框")
            guest.locator("#promptYes").click()
            runner.wait_text(host, "#colorChip", "执白", "新对局主机执白")
            runner.wait_text(guest, "#colorChip", "执黑", "新对局好友执黑")
            runner.wait_kind(host, 0, 0, "empty", "新对局棋盘已清空")
            runner.shot(host, "host-playing-white.png")
            screenshots.append("host-playing-white.png")

            # 14. 好友短暂断网再恢复
            runner.step("好友短暂断网，主机显示对方连接中断；恢复后继续对局")
            guest_ctx.set_offline(True)
            wait_until(
                lambda: runner.visible(host, "#banner") and "连接中断" in runner.text(host, "#banner"),
                "主机提示对方连接中断",
                timeout=12.0,
            )
            runner.shot(host, "host-opponent-offline.png")
            screenshots.append("host-opponent-offline.png")
            guest_ctx.set_offline(False)
            runner.wait_hidden(host, "#banner", "好友恢复后主机提示消失", timeout=12.0)
            runner.wait_text(guest, "#turnText", "轮到你落子", "好友恢复后仍可落子")
            runner.click_cell(guest, 7, 7)
            runner.wait_kind(host, 7, 7, "black", "恢复后好友落子同步给主机")
            runner.wait_text(host, "#turnText", "轮到你落子", "主机轮到落子")
            runner.click_cell(host, 8, 8)
            runner.wait_kind(guest, 8, 8, "white", "主机的落子同步给好友")

            # 15. 第三名玩家被拒绝
            runner.step("第三名玩家打开邀请链接被拒绝")
            third_ctx = browser_guest.new_context(viewport=VIEWPORT, is_mobile=True, has_touch=True)
            third = third_ctx.new_page()
            collect(third, "third")
            third.goto(loopback_invite)
            runner.wait_visible(third, "#joinView", "第三名玩家停留在加入页")
            runner.wait_text(third, "#joinStatus", "对局已满，无法加入。", "第三名玩家看到对局已满")
            third_ctx.close()

            # 16. 主机退出对局（页面内确认框）
            runner.step("主机退出对局：页面内确认后双方都有明确提示")
            host.locator("#exitBtn").click()
            runner.wait_visible(host, "#prompt", "主机出现退出确认框")
            runner.check("退出" in runner.text(host, "#promptText"), "退出确认框文案")
            host.locator("#promptYes").click()
            runner.wait_visible(host, "#joinView", "主机回到结束提示页")
            runner.wait_text(host, "#joinStatus", "对局已结束。请返回首页重新创建对局。", "主机看到对局结束提示")
            wait_until(
                lambda: runner.visible(guest, "#banner") and "连接中断" in runner.text(guest, "#banner"),
                "好友看到连接中断提示",
                timeout=15.0,
            )
            runner.shot(host, "host-exited.png")
            runner.shot(guest, "guest-host-exited.png")
            screenshots += ["host-exited.png", "guest-host-exited.png"]

            browser_host.close()
            browser_guest.close()
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=8)
        except Exception:  # noqa: BLE001
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass

    allowed = (
        "ERR_INTERNET_DISCONNECTED",
        "ERR_CONNECTION_REFUSED",
        "ERR_CONNECTION_RESET",
        "Failed to fetch",
        "net::",
        # 第三名玩家加入被服务端以 409 拒绝，浏览器会记录一条资源加载失败日志
        "status of 409",
    )
    unexpected = [item for item in runner.console_errors if not any(marker in item for marker in allowed)]
    print("E2E_CONSOLE_ERRORS_ALLOWED=" + str(len(runner.console_errors) - len(unexpected)), flush=True)
    runner.check(not runner.page_errors, "页面脚本异常: " + repr(runner.page_errors))
    runner.check(not unexpected, "出现非预期控制台错误: " + repr(unexpected))
    print("E2E_STEPS=" + str(len(runner.steps)), flush=True)
    print("E2E_GUEST_URL_MODE=" + runner.guest_url_mode, flush=True)
    print("E2E_SHOTS=" + ",".join(screenshots), flush=True)
    print("E2E_PASS", flush=True)


if __name__ == "__main__":
    try:
        run()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        print("E2E_FAIL", flush=True)
        sys.exit(1)
