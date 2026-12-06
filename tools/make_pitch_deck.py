#!/usr/bin/env python
"""生成「闲弈 Quiet Gomoku」参赛展示 PPT（10 页内，留真机照片占位）。

运行：
    python tools/make_pitch_deck.py
输出：
    dist/闲弈QuietGomoku-参赛展示.pptx
"""
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "screenshots")
OUT = os.path.join(ROOT, "dist", "闲弈QuietGomoku-参赛展示.pptx")

SW, SH = 13.333, 7.5
MARGIN = 0.62
PAPER = "F6F2E9"
INK = "2B2B2B"
SUB = "7A7164"
FAINT = "A79D8D"
WOOD = "E7CBA0"
WOOD_LINE = "C9A77C"
RED = "B4442F"
CARD = "FBF8F1"
LINE = "D9D2C4"
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def rgb(hexstr):
    return RGBColor.from_string(hexstr)


def style_run(run, size, bold=False, color=INK, name=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = name
    run.font.color.rgb = rgb(color)
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = rpr.makeelement(qn(tag), {})
            rpr.append(el)
        el.set("typeface", name)


def text_box(slide, left, top, width, height, paras, anchor=MSO_ANCHOR.TOP):
    """paras: list of dict(text, size, bold, color, align, space_after, line_spacing)"""
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, spec in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = spec.get("align", PP_ALIGN.LEFT)
        if spec.get("space_after") is not None:
            p.space_after = Pt(spec["space_after"])
        if spec.get("space_before") is not None:
            p.space_before = Pt(spec["space_before"])
        p.line_spacing = spec.get("line_spacing", 1.15)
        run = p.add_run()
        run.text = spec["text"]
        style_run(run, spec.get("size", 14), spec.get("bold", False), spec.get("color", INK))
    return box


def rect(slide, left, top, width, height, fill=CARD, line=LINE, radius=True, dash=None, line_width=1.0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if fill:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line)
        shp.line.width = Pt(line_width)
        if dash:
            shp.line.dash_style = dash
    else:
        shp.line.fill.background()
    if radius:
        try:
            shp.adjustments[0] = 0.06
        except Exception:  # noqa: BLE001
            pass
    return shp


def rule(slide, left, top, width, color=WOOD_LINE, weight=1.0):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Pt(weight))
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(color)
    shp.line.fill.background()
    return shp


def new_slide(bg=PAPER):
    slide = prs.slides.add_slide(BLANK)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(bg)
    return slide


def header(slide, kicker, title, sub=None):
    text_box(slide, MARGIN, 0.42, 8.5, 0.3,
             [{"text": kicker, "size": 11, "color": RED, "bold": True}])
    text_box(slide, MARGIN, 0.7, 11.6, 0.62,
             [{"text": title, "size": 27, "bold": True, "color": INK}])
    y = 1.32
    if sub:
        text_box(slide, MARGIN, 1.33, 11.8, 0.32,
                 [{"text": sub, "size": 12.5, "color": SUB}])
        y = 1.66
    rule(slide, MARGIN, y, SW - MARGIN * 2, WOOD_LINE, 1.4)
    return y + 0.16


def footer(slide, idx):
    text_box(slide, MARGIN, SH - 0.42, 6.5, 0.26,
             [{"text": "闲弈 Quiet Gomoku · 局域网双人五子棋", "size": 9, "color": FAINT}])
    text_box(slide, SW - MARGIN - 0.9, SH - 0.42, 0.9, 0.26,
             [{"text": "%02d / 10" % idx, "size": 9, "color": FAINT, "align": PP_ALIGN.RIGHT}])


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_picture_fit(slide, path, left, top, max_w, max_h):
    from PIL import Image
    with Image.open(path) as im:
        img_w, img_h = im.size
    scale = min(max_w / img_w, max_h / img_h)
    w, h = img_w * scale, img_h * scale
    slide.shapes.add_picture(path, Inches(left + (max_w - w) / 2), Inches(top + (max_h - h) / 2), Inches(w), Inches(h))
    return w, h


def board_art(slide, left, top, side):
    step = side / 14
    # 竖线
    for i in range(15):
        off = i * step
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + off), Inches(top), Pt(0.9), Inches(side))
        line.fill.solid()
        line.fill.fore_color.rgb = rgb(WOOD_LINE)
        line.line.fill.background()
    # 横线
    for i in range(15):
        off = i * step
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + off), Inches(side), Pt(0.9))
        line.fill.solid()
        line.fill.fore_color.rgb = rgb(WOOD_LINE)
        line.line.fill.background()
    # 棋子
    stones = [(3, 3, "black"), (4, 4, "white"), (5, 5, "black"), (6, 7, "white"), (7, 7, "black"), (8, 8, "white")]
    for gx, gy, kind in stones:
        d = step * 0.92
        stone = slide.shapes.add_shape(
            MSO_SHAPE.OVAL,
            Inches(left + gx * step - d / 2), Inches(top + gy * step - d / 2), Inches(d), Inches(d))
        stone.fill.solid()
        stone.fill.fore_color.rgb = rgb("1E1E1E" if kind == "black" else "F3EFE6")
        stone.line.color.rgb = rgb("4A4136" if kind == "black" else "C9BFAE")
        stone.line.width = Pt(0.75)
    # 最后一手红点
    d = step * 0.22
    dot = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(left + 7 * step - d / 2), Inches(top + 7 * step - d / 2), Inches(d), Inches(d))
    dot.fill.solid()
    dot.fill.fore_color.rgb = rgb(RED)
    dot.line.fill.background()


# ------------------------------------------------------------------ 01 封面
s = new_slide()
text_box(s, MARGIN + 0.4, 1.25, 6.6, 0.35,
         [{"text": "参赛作品 · 移动应用", "size": 13, "color": RED, "bold": True}])
text_box(s, MARGIN + 0.4, 1.72, 7.4, 1.5,
         [{"text": "闲弈", "size": 64, "bold": True, "color": INK, "line_spacing": 1.0}])
text_box(s, MARGIN + 0.4, 3.02, 7.6, 0.6,
         [{"text": "Quiet Gomoku", "size": 26, "color": SUB}])
rule(s, MARGIN + 0.4, 3.78, 3.4, WOOD_LINE, 2.0)
text_box(s, MARGIN + 0.4, 3.98, 6.8, 1.15,
         [{"text": "一台手机开房间，两台手机下五子棋。", "size": 18, "bold": True, "color": INK, "space_after": 6},
          {"text": "好友用浏览器扫码即玩：不用装 App、不用注册、不联外网。", "size": 14, "color": SUB}])
text_box(s, MARGIN + 0.4, 5.6, 6.4, 1.1,
         [{"text": "作品名称：闲弈 Quiet Gomoku", "size": 12, "color": SUB, "space_after": 4},
          {"text": "作者：＿＿＿＿＿＿（请填写）    日期：2026 年 12 月", "size": 12, "color": SUB}])
board_art(s, 9.05, 1.75, 3.55)
text_box(s, 8.35, 5.55, 4.4, 0.3,
         [{"text": "15 × 15 · 黑先 · 五连即胜", "size": 11, "color": FAINT, "align": PP_ALIGN.CENTER}])
notes(s, "开场：先说明一句话定位——把「来一盘五子棋」变成一次扫码。"
         "强调不需要安装、不需要注册、不联外网，适合教室、宿舍、会议室这类临时凑两人的场景。"
         "时间控制在 20 秒内。")

# ------------------------------------------------------------------ 02 简介与场景
s = new_slide()
y = header(s, "01 / 作品简介", "一句话把「来一盘五子棋」变成一次扫码",
           "闲弈是一款把对局服务器装进手机的局域网双人五子棋：主机开房、好友扫码，没有账号、没有联网、没有多余的东西。")
body = [
    {"text": "主机手机内部启动一个轻量 HTTP 服务器，对局状态只保存在内存里；好友用任意浏览器打开邀请链接即可加入。",
     "size": 13, "color": INK, "space_after": 8},
    {"text": "15×15 标准棋盘、黑先、无禁手、五连及以上获胜、满盘和棋；悔棋需对方同意，支持认输与再来一局换色。",
     "size": 13, "color": INK, "space_after": 8},
    {"text": "全部网页资源打包进 APK，运行时无任何外网请求；对局数据不落盘，进程结束即消失。",
     "size": 13, "color": INK},
]
text_box(s, MARGIN, 1.86, 5.55, 2.0, body)

scenarios = [
    ("教室 / 宿舍", "两台手机连同一个 Wi-Fi，课间、熄灯前随时来一盘。"),
    ("会议室 / 团建", "免安装、免注册：把二维码投到屏幕上，谁想玩谁扫码。"),
    ("无外网环境", "开热点直连，数据不出局域网；不依赖任何云服务。"),
]
cx = MARGIN
for title_, desc in scenarios:
    card = rect(s, cx, 4.35, 3.85, 2.05)
    text_box(s, cx + 0.28, 4.58, 3.3, 0.4, [{"text": title_, "size": 15, "bold": True, "color": INK}])
    text_box(s, cx + 0.28, 5.05, 3.3, 1.1, [{"text": desc, "size": 12, "color": SUB, "line_spacing": 1.3}])
    cx += 3.85 + 0.27

footer(s, 2)
notes(s, "用一句话讲清产品定位，再快速举三个使用场景。"
         "强调「临时性」：两个人需要立刻下一盘，但不值得装 App、注册账号、连外网。")

# ------------------------------------------------------------------ 03 核心功能
s = new_slide()
y = header(s, "02 / 核心功能", "核心功能：只保留一局棋真正需要的东西",
           "规则、操作、联机三块，全部围绕「两个人、一局棋」，刻意不做任何额外功能。")
groups = [
    ("规则与判定", ["15×15 标准棋盘，黑先", "无禁手，五连及以上获胜", "满盘无五连判和棋", "胜负、轮次、合法性全部由主机判定"]),
    ("对局操作", ["二维码 / 链接邀请好友", "点击交叉点落子，最后一手红点标记", "获胜五连红线高亮", "悔棋申请需对方同意", "认输 / 再来一局（自动换色）/ 退出"]),
    ("联机与健壮性", ["32 字节随机令牌鉴权", "版本号防止重复与过期落子", "第三名玩家直接拒绝", "断线提示，恢复后可继续", "刷新页面凭会话令牌回到原局"]),
]
cx = MARGIN
for title_, items in groups:
    rect(s, cx, 1.95, 3.85, 3.85)
    text_box(s, cx + 0.3, 2.2, 3.25, 0.45, [{"text": title_, "size": 16, "bold": True, "color": INK}])
    rule(s, cx + 0.3, 2.72, 0.7, RED, 2.0)
    paras = []
    for i, item in enumerate(items):
        paras.append({"text": "· " + item, "size": 11.5, "color": SUB, "space_after": 7, "line_spacing": 1.2})
    text_box(s, cx + 0.3, 2.92, 3.25, 2.7, paras)
    cx += 3.85 + 0.27

text_box(s, MARGIN, 6.15, SW - MARGIN * 2, 0.5,
         [{"text": "刻意不做：AI 对手、棋谱回放、公开匹配、排行榜、聊天、登录、云同步、广告与统计。",
           "size": 11.5, "color": RED}])
footer(s, 3)
notes(s, "功能页不要逐条念。先讲三块划分，再各点一条最有代表性的："
         "规则由服务端权威判定、悔棋需要对方同意、版本号防重复落子。最后主动说「刻意不做」清单，体现克制。")

# ------------------------------------------------------------------ 04 运行效果（截图）
s = new_slide()
y = header(s, "03 / 运行效果", "运行效果：真实页面截图",
           "下面是实际运行的网页界面（Edge 移动模拟 390×844@2x），与 APK 内是同一套 HTML/CSS/JS。")
shots = [
    ("host-waiting.png", "主机创建对局：二维码 + 邀请链接，底部提示「无法连接？请尝试使用手机热点」。"),
    ("guest-win.png", "好友浏览器加入并获胜：执白、最后一手红点、五连红线高亮。"),
    ("host-resign-confirm.png", "主机认输：页面内确认框（确定 / 取消），兼容 Android WebView。"),
]
cx = MARGIN + 0.25
for name, caption in shots:
    rect(s, cx, 1.9, 3.7, 4.95)
    add_picture_fit(s, os.path.join(SHOTS, name), cx + 0.26, 2.06, 3.18, 3.95)
    text_box(s, cx + 0.26, 6.08, 3.18, 0.66, [{"text": caption, "size": 9.5, "color": SUB, "line_spacing": 1.2}])
    cx += 3.7 + 0.28

text_box(s, MARGIN, 6.95, SW - MARGIN * 2, 0.3,
         [{"text": "真机实拍照片见下一页（已留占位，提交前替换）。", "size": 10, "color": FAINT}])
footer(s, 4)
notes(s, "这一页展示实际界面，讲三个画面：开房等待页（二维码是核心入口）、好友获胜页（红点与红线）、"
         "主机认输页（这是真机反馈后补的页面内确认框）。说明截图来自真实运行页面，不是设计稿。")

# ------------------------------------------------------------------ 05 真机实测（占位）
s = new_slide()
y = header(s, "04 / 真机实测", "真机实测：两台手机、一次真实对局",
           "本页照片位置留空，提交前请用真机实拍替换；建议竖拍 9:16、屏幕内容清晰、避免反光。")
placeholders = [
    ("照片 1", "主机手机：创建对局，屏幕显示二维码与邀请链接"),
    ("照片 2", "好友手机：浏览器扫码加入后的对局画面"),
    ("照片 3", "两台手机同框：同一 Wi-Fi 或主机热点下的对局"),
]
cx = MARGIN + 0.25
for title_, desc in placeholders:
    rect(s, cx, 1.95, 3.7, 3.55, fill="F1EBDE", line=FAINT, dash=MSO_LINE.DASH, line_width=1.5)
    text_box(s, cx + 0.3, 2.55, 3.1, 0.4,
             [{"text": "【请插入真机照片】", "size": 13, "bold": True, "color": FAINT, "align": PP_ALIGN.CENTER}])
    text_box(s, cx + 0.3, 3.0, 3.1, 1.2,
             [{"text": title_, "size": 11, "bold": True, "color": SUB, "align": PP_ALIGN.CENTER, "space_after": 6},
              {"text": desc, "size": 10.5, "color": SUB, "align": PP_ALIGN.CENTER, "line_spacing": 1.25}])
    cx += 3.7 + 0.28

text_box(s, MARGIN, 5.72, 11.9, 0.4,
         [{"text": "建议验收清单（拍完照逐项打勾）", "size": 12, "bold": True, "color": INK}])
checks = ["同 Wi-Fi 联机", "手机热点联机", "悔棋需同意", "认输", "再来一局换色", "刷新回局", "断网重连", "第三人被拒", "主机退出"]
cx = MARGIN
row = 0
for i, item in enumerate(checks):
    if i == 5:
        row = 1
        cx = MARGIN
        y2 = 6.55
    else:
        y2 = 6.12
    text_box(s, cx, y2, 1.95, 0.3, [{"text": "□  " + item, "size": 10.5, "color": SUB}])
    cx += 1.98
footer(s, 5)
notes(s, "这一页是给评委看的「确实在真机上跑过」的证据页，现在照片是空的，"
         "请在提交前补三张：主机开房、好友加入、两台手机同框。下方是建议的验收清单，可按实际打勾。")

# ------------------------------------------------------------------ 06 技术架构
s = new_slide()
y = header(s, "05 / 技术架构", "技术架构：把复杂度留在该留的地方",
           "Kotlin + 原生 Activity + WebView + 手写轻量 HTTP 服务器；无第三方服务端框架、无数据库、无外网依赖。")
rect(s, MARGIN, 1.95, 5.1, 2.25)
text_box(s, MARGIN + 0.3, 2.15, 4.5, 0.4, [{"text": "主机手机（Android）", "size": 15, "bold": True, "color": INK}])
text_box(s, MARGIN + 0.3, 2.62, 4.5, 1.45, [
    {"text": "· 原生 Activity：首页 / 创建对局", "size": 11, "color": SUB, "space_after": 4},
    {"text": "· WebView：加载本机 127.0.0.1 页面", "size": 11, "color": SUB, "space_after": 4},
    {"text": "· 内置 HTTP 服务器（ServerSocket 手写）", "size": 11, "color": SUB, "space_after": 4},
    {"text": "· 内存对局状态：棋盘 225 格 / 轮次 / 版本号 / 双令牌", "size": 11, "color": SUB},
])
text_box(s, 6.02, 2.35, 1.3, 1.3, [
    {"text": "⇄", "size": 30, "color": RED, "align": PP_ALIGN.CENTER, "space_after": 2},
    {"text": "HTTP / JSON", "size": 9.5, "color": SUB, "align": PP_ALIGN.CENTER},
])
rect(s, 7.35, 1.95, 5.1, 2.25)
text_box(s, 7.65, 2.15, 4.5, 0.4, [{"text": "好友手机（任意浏览器）", "size": 15, "bold": True, "color": INK}])
text_box(s, 7.65, 2.62, 4.5, 1.45, [
    {"text": "· 扫码 / 打开邀请链接", "size": 11, "color": SUB, "space_after": 4},
    {"text": "· 400 ms 轮询 /api/state 拉取状态", "size": 11, "color": SUB, "space_after": 4},
    {"text": "· 普通 HTML + CSS + Canvas，无框架", "size": 11, "color": SUB, "space_after": 4},
    {"text": "· 无需安装、无需注册，关页即走", "size": 11, "color": SUB},
])
text_box(s, 6.0, 3.45, 1.35, 0.3, [{"text": "状态快照", "size": 9.5, "color": SUB, "align": PP_ALIGN.CENTER}])

bullets = [
    ("主机权威", "身份、轮次、合法性、胜负、和棋全部在主机内存判定，网页只负责渲染与发请求。"),
    ("最小网络面", "只有 HTTP/JSON；令牌鉴权、版本号防重复；第三名玩家拒绝；局域网来源白名单。"),
    ("最小权限", "APK 只申请 INTERNET 权限；明文 HTTP 仅承载低敏感对局数据，且不出局域网。"),
    ("全离线资源", "网页、二维码 PNG 全部本地生成与打包，运行时零外网请求、零 CDN。"),
]
cx = MARGIN
for i, (t, d) in enumerate(bullets):
    x = MARGIN + (i % 2) * 6.0
    y2 = 4.55 + (i // 2) * 1.15
    text_box(s, x, y2, 5.6, 0.32, [{"text": t, "size": 12.5, "bold": True, "color": RED}])
    text_box(s, x, y2 + 0.33, 5.6, 0.72, [{"text": d, "size": 10.5, "color": SUB, "line_spacing": 1.25}])
footer(s, 6)
notes(s, "技术页讲取舍：为什么手写 HTTP 而不用现成框架？因为需求只有 10 个接口，自己写更可控、零依赖；"
         "为什么不用 WebSocket？400ms 轮询对棋类足够，省掉协议复杂度与保活。强调「权限只有 INTERNET」这一点。")

# ------------------------------------------------------------------ 07 个人贡献
s = new_slide()
y = header(s, "06 / 个人贡献", "个人贡献：从 0 到可安装 APK 的独立完成",
           "需求、架构、规则、网络、前端、构建、测试与文档全部由本人完成；环境搭建与排错占了不少时间。")
items = [
    ("需求与范围", "把「极简局域网五子棋」拆成规则 / 网络 / 界面 / 体验四块，并明确提出「不做清单」，控制范围。"),
    ("工程与构建", "在无 Android Studio 的环境里落地 Kotlin + Gradle 多模块工程；解决中文路径、调试签名、测试 Worker 等构建问题。"),
    ("核心实现", "规则与状态机、手写 HTTP 服务器、令牌与版本校验、二维码生成、PNG 编码、WebView 安全边界。"),
    ("前端与体验", "15×15 Canvas、交叉点触控映射、木纹视觉、等待 / 对局 / 结算三态、断线与确认框交互。"),
    ("质量与交付", "33 个单元测试、16 步浏览器端到端测试、截图像素校验、APK 与构建 / 联机文档。"),
]
y2 = 1.9
for t, d in items:
    text_box(s, MARGIN, y2, 1.65, 0.32, [{"text": t, "size": 11.5, "bold": True, "color": RED}])
    text_box(s, MARGIN + 1.75, y2 - 0.02, 5.05, 0.75, [{"text": d, "size": 10.5, "color": SUB, "line_spacing": 1.25}])
    y2 += 0.93

stats = [("11", "个 Kotlin 源文件"), ("1252", "行 Kotlin 主代码"), ("868", "行网页代码"), ("33", "个单元测试"), ("16", "步端到端测试"), ("1", "个可安装 APK")]
sx, sy = 7.45, 1.95
for i, (num, label) in enumerate(stats):
    x = sx + (i % 2) * 2.62
    y3 = sy + (i // 2) * 1.35
    rect(s, x, y3, 2.45, 1.15)
    text_box(s, x + 0.22, y3 + 0.12, 2.0, 0.55, [{"text": num, "size": 26, "bold": True, "color": INK}])
    text_box(s, x + 0.22, y3 + 0.7, 2.0, 0.35, [{"text": label, "size": 10, "color": SUB}])
footer(s, 7)
notes(s, "个人贡献要说清楚「我做了哪些判断和哪些手工活」，而不是罗列代码量。"
         "可以补充：环境核查、工具链本地化、构建排错都是自己解决的；数字来自仓库统计。")

# ------------------------------------------------------------------ 08 AI 使用方式
s = new_slide()
y = header(s, "07 / AI 使用方式", "AI 使用方式：把 AI 当结对工程师，人负责验收",
           "AI 参与需求拆解、代码、测试与排错；所有对外行为由本人审查、测试与真机复验。")
rect(s, MARGIN, 1.95, 5.55, 3.1)
text_box(s, MARGIN + 0.3, 2.15, 4.9, 0.4, [{"text": "AI 承担（效率提升）", "size": 15, "bold": True, "color": INK}])
ai_items = ["需求澄清与边界拆解、方案对比", "代码骨架与算法实现（规则、服务器、前端）", "测试用例、E2E 脚本与截图像素校验", "构建排错（中文路径、签名、临时目录）", "文档整理与界面文案"]
text_box(s, MARGIN + 0.3, 2.65, 4.9, 2.2, [
    {"text": "· " + it, "size": 11, "color": SUB, "space_after": 6, "line_spacing": 1.2} for it in ai_items])
rect(s, 6.55, 1.95, 5.55, 3.1)
text_box(s, 6.85, 2.15, 4.9, 0.4, [{"text": "本人把守（不可外包）", "size": 15, "bold": True, "color": INK}])
human_items = ["技术选型与范围裁定（做 / 不做）", "逐段审查代码与网络 / 权限边界", "规则正确性与异常流程测试设计", "真机安装、两台手机联机验收", "最终取舍、演示与文案把关"]
text_box(s, 6.85, 2.65, 4.9, 2.2, [
    {"text": "· " + it, "size": 11, "color": SUB, "space_after": 6, "line_spacing": 1.2} for it in human_items])

rect(s, MARGIN, 5.28, 11.9, 1.25, fill="F1EBDE", line=WOOD_LINE)
text_box(s, MARGIN + 0.35, 5.43, 11.2, 0.95, [
    {"text": "真实案例：真机反馈「主机点认输 / 退出没反应」", "size": 12, "bold": True, "color": RED, "space_after": 4},
    {"text": "AI 定位到 Android WebView 会忽略 window.confirm 并返回 false；改为页面内确认框后，E2E 从 12 步扩到 16 步覆盖主机 / 好友认输与退出。",
     "size": 10.5, "color": SUB, "line_spacing": 1.2},
])
footer(s, 8)
notes(s, "这页要诚实、具体：AI 做了什么、人必须做什么。用「WebView 确认框」这个真实案例说明 AI 能定位根因，"
         "但结论要靠测试和真机复验。避免笼统说「用 AI 提效」。")

# ------------------------------------------------------------------ 09 开发迭代
s = new_slide()
y = header(s, "08 / 开发迭代", "开发迭代：从环境核查到交付，再按真机反馈修一轮",
           "一次完整的开发闭环：先跑通最小闭环，再补验收证据，最后依据真机反馈迭代。")
stages = [
    ("① 环境核查", "JDK 17 / Gradle 8.7 / SDK 34；工具链本地化，构建可复现"),
    ("② 规则与状态机", "15×15、黑先、悔棋 / 认输 / 重开；版本号与令牌"),
    ("③ 网络与页面", "HTTP 服务器、二维码、三态界面、400ms 轮询"),
    ("④ 构建 APK", "调试签名、权限最小化、离线资源、可安装"),
    ("⑤ 验收", "33 个单元测试、12 步 E2E、截图像素校验"),
    ("⑥ 真机迭代", "修复 WebView 确认框问题；E2E 扩到 16 步"),
]
cx = MARGIN
for i, (t, d) in enumerate(stages):
    x = MARGIN + i * 2.02
    rect(s, x, 2.05, 1.86, 0.52)
    text_box(s, x + 0.1, 2.14, 1.66, 0.34, [{"text": t, "size": 11.5, "bold": True, "color": INK, "align": PP_ALIGN.CENTER}])
    if i < len(stages) - 1:
        text_box(s, x + 1.86, 2.1, 0.18, 0.4, [{"text": "→", "size": 13, "color": FAINT, "align": PP_ALIGN.CENTER}])
    text_box(s, x + 0.05, 2.72, 1.78, 1.5, [{"text": d, "size": 9.5, "color": SUB, "line_spacing": 1.25}])

text_box(s, MARGIN, 4.28, 5.9, 0.35, [{"text": "迭代方法", "size": 13, "bold": True, "color": INK}])
text_box(s, MARGIN, 4.66, 5.9, 1.7, [
    {"text": "· 每个改动都配可复现的验证：单元测试 / E2E / 截图", "size": 10.5, "color": SUB, "space_after": 5},
    {"text": "· 先保证「两台手机能下完一局」，再补视觉与文案", "size": 10.5, "color": SUB, "space_after": 5},
    {"text": "· 真机发现的问题必须补进自动化测试，防止回归", "size": 10.5, "color": SUB},
])
text_box(s, 6.85, 4.28, 5.2, 0.35, [{"text": "这一版改了什么", "size": 13, "bold": True, "color": INK}])
text_box(s, 6.85, 4.66, 5.2, 1.7, [
    {"text": "· 认输 / 退出改为页面内确认框，兼容 WebView", "size": 10.5, "color": SUB, "space_after": 5},
    {"text": "· 退出按钮对主机与好友都开放", "size": 10.5, "color": SUB, "space_after": 5},
    {"text": "· 新增主机 / 好友认输、主机退出的测试与截图", "size": 10.5, "color": SUB},
])
text_box(s, MARGIN, 6.55, 11.9, 0.35,
         [{"text": "交付物：可安装 APK（1.17 MB，仅 INTERNET 权限）+ 源码 + 构建 / 联机文档 + 测试报告 + 截图。",
           "size": 10.5, "color": RED}])
footer(s, 9)
notes(s, "按时间线讲，但不要念每一条：重点说 ⑤ 验收和 ⑥ 真机迭代——第一版在浏览器里全绿，"
         "真机才发现 WebView 的 confirm 问题，这正是「AI 写完必须真机验收」的例子。")

# ------------------------------------------------------------------ 10 提交与演示
s = new_slide()
y = header(s, "09 / 提交信息", "提交信息与 3 分钟演示脚本",
           "下面文字可直接复制到提交页；视频按 6 段拍，每段时间写死在脚本里，后期按秒对齐。")
text_box(s, MARGIN, 1.95, 5.6, 0.35, [{"text": "作品名称与简介（可直接复制）", "size": 13, "bold": True, "color": INK}])
rect(s, MARGIN, 2.36, 5.55, 2.9, fill="F1EBDE", line=WOOD_LINE)
text_box(s, MARGIN + 0.28, 2.52, 5.0, 2.6, [
    {"text": "名称：闲弈 Quiet Gomoku", "size": 11, "bold": True, "color": INK, "space_after": 6},
    {"text": "简介：一款无需安装、扫码即玩的局域网双人五子棋 Android 应用。主机开启房间后，好友用手机浏览器扫码加入；"
             "15×15 自由规则，支持悔棋、认输、再来一局换色；对局数据只在主机内存中、只走局域网，不依赖任何云服务与账号。",
     "size": 9.5, "color": SUB, "line_spacing": 1.3, "space_after": 6},
    {"text": "关键词：Android · 局域网 · 零安装 · 极简 · 离线可用", "size": 9, "color": FAINT},
])
text_box(s, 6.75, 1.95, 5.4, 0.35, [{"text": "3 分钟视频分镜", "size": 13, "bold": True, "color": INK}])
script = [
    ("0:00–0:20", "开场：两台手机、一次扫码，「不用装 App」"),
    ("0:20–0:50", "主机创建房间，好友扫码加入"),
    ("0:50–1:40", "落子、悔棋、五连获胜"),
    ("1:40–2:10", "再来一局换色、刷新回局"),
    ("2:10–2:40", "断网重连、第三人被拒、主机退出"),
    ("2:40–3:00", "收尾：技术一句话 + 使用场景"),
]
y2 = 2.4
for t, d in script:
    text_box(s, 6.75, y2, 1.1, 0.3, [{"text": t, "size": 10, "bold": True, "color": RED}])
    text_box(s, 7.9, y2 - 0.02, 4.25, 0.5, [{"text": d, "size": 10, "color": SUB, "line_spacing": 1.2}])
    y2 += 0.5

text_box(s, MARGIN, 5.5, 11.9, 0.32, [{"text": "提交前检查清单", "size": 12, "bold": True, "color": INK}])
checks = ["PPT ≤ 10 页（本文件 10 页）", "MP4 ≤ 3 分钟", "作品名称 / 简介已填", "第 5 页真机照片已替换",
          "作者姓名已填", "APK 可选附件（1.17 MB）"]
cx = MARGIN
for i, item in enumerate(checks):
    if i == 3:
        cx = MARGIN
        y3 = 6.35
    else:
        y3 = 5.9
    text_box(s, cx, y3, 3.9, 0.3, [{"text": "□  " + item, "size": 10, "color": SUB}])
    cx += 3.95
footer(s, 10)
notes(s, "最后一页是给提交者用的操作页：左边文案可直接复制；右边是视频分镜，每段都有时间点，"
         "按这个拍基本不会超 3 分钟。强调提交前替换第 5 页照片、填写作者姓名。")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print("saved:", OUT, "slides:", len(prs.slides))
