#!/usr/bin/env python
"""校验参赛 PPT：页数、标题、图片、占位框、备注，以及文本框是否溢出。

运行：
    python tools/check_pitch_deck.py
"""
import os
import sys

from PIL import ImageFont
from pptx import Presentation
from pptx.util import Emu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECK = os.path.join(ROOT, "dist", "闲弈QuietGomoku-参赛展示.pptx")
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
DPI = 96.0


def text_shapes(slide):
    return [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]


def estimate_overflow(shape):
    """粗略估算文本框需要的行高，返回 (需要的px, 可用的px)。"""
    box_w = shape.width / 914400 * DPI
    box_h = shape.height / 914400 * DPI
    need = 0.0
    for para in shape.text_frame.paragraphs:
        text = "".join(run.text for run in para.runs)
        if not text:
            continue
        sizes = [run.font.size.pt if run.font.size else 14 for run in para.runs]
        pt = max(sizes)
        px = pt * DPI / 72.0
        font = ImageFont.truetype(FONT_PATH, max(6, int(round(px))))
        line_h = px * 1.22 * (para.line_spacing or 1.0)
        # 贪心按宽度折行
        lines, current = 1, ""
        for ch in text:
            trial = current + ch
            if font.getlength(trial) > box_w and current:
                lines += 1
                current = ch
            else:
                current = trial
        need += lines * line_h
        if para.space_after is not None:
            need += para.space_after.pt * DPI / 72.0
        if para.space_before is not None:
            need += para.space_before.pt * DPI / 72.0
    return need, box_h


def main():
    prs = Presentation(DECK)
    problems = []
    print("slides:", len(prs.slides))
    if len(prs.slides) > 10:
        problems.append("页数超过 10 页")

    for idx, slide in enumerate(prs.slides, 1):
        pictures = [sh for sh in slide.shapes if sh.shape_type == 13]
        dashed = []
        for sh in slide.shapes:
            try:
                if sh.line.dash_style is not None:
                    dashed.append(sh)
            except Exception:  # noqa: BLE001
                pass
        texts = text_shapes(slide)
        first = texts[0].text_frame.text.replace("\n", " / ")[:48] if texts else "(无文本)"
        notes_txt = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        print("S%02d  shapes=%-3d text=%-2d pics=%d dashed=%d notes=%d  | %s" % (
            idx, len(slide.shapes), len(texts), len(pictures), len(dashed), len(notes_txt), first))
        if not texts:
            problems.append("第 %d 页没有任何文本" % idx)
        if not notes_txt.strip():
            problems.append("第 %d 页缺少演讲备注" % idx)
        if idx == 4 and len(pictures) != 3:
            problems.append("第 4 页应有 3 张运行截图，实际 %d" % len(pictures))
        if idx == 5 and len(dashed) != 3:
            problems.append("第 5 页应有 3 个虚线占位框，实际 %d" % len(dashed))

        for sh in texts:
            need, avail = estimate_overflow(sh)
            if need > avail * 1.06:
                preview = sh.text_frame.text.replace("\n", " / ")[:40]
                problems.append("第 %d 页文本可能溢出: %.0f > %.0f px | %s" % (idx, need, avail, preview))

    if problems:
        print("DECK_FAIL")
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print("DECK_PASS")


if __name__ == "__main__":
    main()
