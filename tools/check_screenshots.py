#!/usr/bin/env python
"""对截图做程序化校验：棋盘木色区域、交叉点棋子数量、获胜红线、二维码黑白像素。

模型无法直接看图，因此用像素统计确认截图确实渲染了对应状态，而不是空白页。
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "screenshots")

SIZE = 15


def wood_bounds(image):
    """棋盘木色 = 大面积连续的 #e7cba0 区域；用行/列投影排除零散的同色像素。"""
    pixels = image.convert("RGB").load()
    width, height = image.size

    def is_wood(r, g, b):
        return r >= 218 and 185 <= g <= 222 and 140 <= b <= 180

    row_counts = []
    for y in range(height):
        count = 0
        for x in range(0, width, 2):
            r, g, b = pixels[x, y]
            if is_wood(r, g, b):
                count += 1
        row_counts.append(count)
    row_threshold = width // 8
    rows = [y for y, count in enumerate(row_counts) if count > row_threshold]
    if not rows:
        return 0, 0, -1, -1
    y0, y1 = rows[0], rows[-1]

    col_counts = []
    for x in range(0, width, 2):
        count = 0
        for y in range(y0, y1 + 1, 2):
            r, g, b = pixels[x, y]
            if is_wood(r, g, b):
                count += 1
        col_counts.append(count)
    col_threshold = (y1 - y0 + 1) // 8
    cols = [x * 2 for x, count in enumerate(col_counts) if count > col_threshold]
    if not cols:
        return 0, 0, -1, -1
    return cols[0], y0, cols[-1], y1


def classify(pixels, px, py):
    samples = [(px, py), (px + 1, py), (px, py + 1), (px + 2, py + 2)]
    lums = []
    for sx, sy in samples:
        r, g, b = pixels[sx, sy]
        lums.append(0.299 * r + 0.587 * g + 0.114 * b)
    best = max(lums)
    darkest = min(lums)
    if best > 226:
        return "white"
    if darkest < 85:
        return "black"
    return "empty"


def analyze(name):
    path = os.path.join(SHOTS, name)
    image = Image.open(path).convert("RGB")
    pixels = image.load()
    width, height = image.size
    min_x, min_y, max_x, max_y = wood_bounds(image)
    result = {"file": name, "size": (width, height), "wood": (min_x, min_y, max_x, max_y)}
    if max_x <= min_x:
        result["board"] = None
        return result
    board_w = max_x - min_x
    board_h = max_y - min_y
    pad = round(board_w * 0.055)
    cell = (board_w - pad * 2) / (SIZE - 1)
    grid = {"black": 0, "white": 0}
    offset = cell * 0.13
    for gy in range(SIZE):
        for gx in range(SIZE):
            # 采样点朝棋盘内侧偏移，避免落在棋盘外的纸色背景上
            ox = -offset if gx >= SIZE - 1 else offset
            oy = -offset if gy >= SIZE - 1 else offset
            cx = int(round(min_x + pad + gx * cell + ox))
            cy = int(round(min_y + pad + gy * cell + oy))
            if 0 <= cx < width - 2 and 0 <= cy < height - 2:
                kind = classify(pixels, cx, cy)
                if kind in grid:
                    grid[kind] += 1
    red = 0
    for y in range(min_y, max_y, 2):
        for x in range(min_x, max_x, 2):
            r, g, b = pixels[x, y]
            # 获胜红线（约 rgb(161,66,48)）；排除木板纹理的棕色 (140,108,70)
            if r > 150 and g < 100 and b < 90 and r - g > 70:
                red += 1
    result["board"] = {"width": board_w, "height": board_h, "black": grid["black"], "white": grid["white"], "red": red}
    return result


def qr_pixels(name):
    path = os.path.join(SHOTS, name)
    image = Image.open(path).convert("L")
    pixels = image.load()
    width, height = image.size
    dark = 0
    for y in range(0, height, 2):
        for x in range(0, width, 2):
            if pixels[x, y] < 60:
                dark += 1
    return dark


def main():
    expectations = {
        "host-waiting.png": {"board": False},
        "host-turn.png": {"black": 0, "white": 0, "red": 0},
        "guest-turn.png": {"black": 0, "white": 0, "red": 0},
        "host-win.png": {"black": 6, "white": 5, "red_positive": True},
        "guest-win.png": {"black": 6, "white": 5, "red_positive": True},
        "host-restart.png": {"black": 0, "white": 0},
        "host-playing-white.png": {"black": 0, "white": 0},
        "host-resign-confirm.png": {"black": 1, "white": 1},
        "host-resigned.png": {"black": 1, "white": 1},
        "host-opponent-offline.png": {"black": 0, "white": 0},
        "guest-host-exited.png": {"black": 1, "white": 1},
        "host-exited.png": {"board": False},
    }
    failures = []
    for name, expected in expectations.items():
        if not os.path.exists(os.path.join(SHOTS, name)):
            failures.append(name + ": 文件不存在")
            continue
        info = analyze(name)
        print(repr(info), flush=True)
        board = info["board"]
        if "board" in expected:
            if expected["board"] and board is None:
                failures.append(name + ": 未找到棋盘木色区域")
            continue
        if board is None:
            failures.append(name + ": 未找到棋盘木色区域")
            continue
        if not (board["width"] > 400 and board["height"] > 400):
            failures.append(name + ": 棋盘过小 " + str(board))
        for color in ("black", "white"):
            if color in expected and board[color] != expected[color]:
                failures.append(name + ": " + color + " 棋子数 " + str(board[color]) + " != " + str(expected[color]))
        if expected.get("red_positive") and board["red"] < 150:
            failures.append(name + ": 未检测到获胜红线")
        if expected.get("red") == 0 and board["red"] > 30:
            failures.append(name + ": 不应出现红色连线")

    dark = qr_pixels("host-waiting.png")
    print("host-waiting dark pixels:", dark, flush=True)
    if dark < 3000:
        failures.append("host-waiting: 二维码黑色模块不足，可能未渲染")

    if failures:
        print("SCREENSHOT_FAIL")
        for item in failures:
            print(" - " + item)
        sys.exit(1)
    print("SCREENSHOT_PASS")


if __name__ == "__main__":
    main()
