# -*- coding: utf-8 -*-
"""脉冲电源站图片资产合成（全部基于用户提供的能华实拍图，不使用 AI 生成图）：
- p/<sid>.webp   900x675 浅色产品卡图（列表/首页卡片/og）
- b/<sid>.webp   900x675 深蓝工业风 banner 图（栏目页/内容页右上）
- hero-hall.webp 1600x1200 首页 Hero 主视觉（车间实拍 banner + 大功率整流柜）
- hall-line.webp 1600x1200 关于页/技术页车间图
机柜合适位置加「能华机电」铭牌：白柜用深蓝底白字铭牌，深色柜用白底蓝字铭牌。
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
CUT = os.path.join(BASE, "assets", "img", "cut")
SRC = "/home/user/.doubao/agent_mode/workspace/.sessions/38462048338718466/dj_work/docx_media"
OUTP = os.path.join(BASE, "assets", "img", "p")
OUTB = os.path.join(BASE, "assets", "img", "b")
OUTI = os.path.join(BASE, "assets", "img")
for d in (OUTP, OUTB, OUTI):
    os.makedirs(d, exist_ok=True)

CARD_W, CARD_H = 900, 675
FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_PATH_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def font(size, bold=True):
    try:
        return ImageFont.truetype(FONT_PATH if bold else FONT_PATH_R, size)
    except Exception:
        return ImageFont.load_default()


def cut(name):
    return Image.open(os.path.join(CUT, name + ".webp")).convert("RGBA")


def vgrad(size, top, bottom):
    w, h = size
    t = np.linspace(0, 1, h)[:, None]
    arr = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        arr[:, :, i] = top[i] + (bottom[i] - top[i]) * t
    return Image.fromarray(arr.astype(np.uint8))


def radial(size, center, radius, color, strength=1.0):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    layer = np.zeros((h, w, 4), np.uint8)
    layer[:, :, 0], layer[:, :, 1], layer[:, :, 2] = color
    layer[:, :, 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(layer, "RGBA")


def fit(im, bw, bh):
    s = min(bw / im.width, bh / im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def shadow(size, box, blur=26, alpha=110):
    w, h = size
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse(box, fill=alpha)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new("RGBA", (w, h), (20, 35, 55, 0))
    sh.putalpha(m)
    return sh


def mean_lum(im):
    a = np.array(im.convert("RGBA"))
    m = a[:, :, 3] > 100
    if m.sum() == 0:
        return 128
    rgb = a[:, :, :3][m].astype(np.float32)
    return float((0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]).mean())


def nameplate(img, x, y, w, dark=False):
    """在机柜图上画一块小铭牌。dark=机柜深色 → 用白底蓝字。"""
    h = max(18, int(w * 0.24))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bg = (246, 249, 252, 238) if dark else (15, 45, 82, 235)
    fg = (15, 45, 82, 255) if dark else (255, 255, 255, 255)
    r = int(h * 0.16)
    d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=bg, outline=(23, 150, 180, 220), width=1)
    # 左侧闪电小符号
    f = font(int(h * 0.56))
    text = "能华机电"
    bb = d.textbbox((0, 0), text, font=f)
    tw = bb[2] - bb[0]
    ty = y + (h - (bb[3] - bb[1])) // 2 - bb[1]
    sign_w = int(h * 0.52)
    d.polygon([(x + int(h * 0.30) + 4, y + int(h * 0.20)), (x + int(h * 0.16) + 2, y + int(h * 0.56)),
               (x + int(h * 0.30), y + int(h * 0.56)), (x + int(h * 0.24), y + int(h * 0.84)),
               (x + int(h * 0.42), y + int(h * 0.44)), (x + int(h * 0.29), y + int(h * 0.44))], fill=fg)
    d.text((x + sign_w + (w - sign_w - tw) // 2 + 2, ty), text, font=f, fill=fg)
    return Image.alpha_composite(img, layer)


def composite_product(bg, cutname, scale=0.78, bottom=0.93, center_x=0.5, mark=True):
    prod = fit(cut(cutname), int(CARD_W * scale), int(CARD_H * scale))
    px = int(CARD_W * center_x - prod.width / 2)
    py = int(CARD_H * bottom - prod.height)
    bg = Image.alpha_composite(bg, shadow(bg.size,
                                         (px + prod.width * .10, py + prod.height * .93,
                                          px + prod.width * .90, py + prod.height * 1.02), blur=24, alpha=120))
    bg.paste(prod, (px, py), prod)
    if mark:
        dark = mean_lum(prod) < 120
        pw = int(prod.width * 0.235)
        pw = max(64, min(pw, 150))
        mx = px + int(prod.width * 0.285) - pw // 2
        my = py + int(prod.height * 0.66)
        bg = nameplate(bg, mx, my, pw, dark=dark)
    return bg


def card(sid, cutname, scale=0.78):
    bg = vgrad((CARD_W, CARD_H), (246, 249, 253), (222, 232, 243))
    bg = Image.alpha_composite(bg.convert("RGBA"), radial((CARD_W, CARD_H), (CARD_W * .5, CARD_H * .42), CARD_W * .62, (255, 255, 255), .95))
    grid = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(grid)
    for x in range(0, CARD_W, 45):
        d.line([(x, 0), (x, CARD_H)], fill=(120, 145, 175, 20))
    for y in range(0, CARD_H, 45):
        d.line([(0, y), (CARD_W, y)], fill=(120, 145, 175, 20))
    bg = Image.alpha_composite(bg, grid)
    bg = composite_product(bg, cutname, scale=scale)
    # 底部渐隐
    fade = vgrad((CARD_W, CARD_H), (255, 255, 255), (208, 219, 233))
    mask = Image.new("L", (CARD_W, CARD_H), 0)
    ImageDraw.Draw(mask).rectangle([0, int(CARD_H * .905), CARD_W, CARD_H], fill=70)
    mask = mask.filter(ImageFilter.GaussianBlur(28))
    bg = Image.composite(fade.convert("RGBA"), bg, mask)
    bg.convert("RGB").save(os.path.join(OUTP, sid + ".webp"), "WEBP", quality=86, method=6)


def banner(sid, cutname, scale=0.82):
    bg = vgrad((CARD_W, CARD_H), (7, 20, 38), (17, 45, 78)).convert("RGBA")
    bg = Image.alpha_composite(bg, radial((CARD_W, CARD_H), (CARD_W * .74, CARD_H * .46), CARD_W * .58, (24, 190, 214), .55))
    grid = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(grid)
    for x in range(0, CARD_W, 45):
        d.line([(x, 0), (x, CARD_H)], fill=(120, 205, 230, 24))
    for y in range(0, CARD_H, 45):
        d.line([(0, y), (CARD_W, y)], fill=(120, 205, 230, 24))
    bg = Image.alpha_composite(bg, grid)
    prod = fit(cut(cutname), int(CARD_W * scale), int(CARD_H * scale))
    px = int(CARD_W * 0.5 - prod.width / 2)
    py = int(CARD_H * .95 - prod.height)
    glow = radial((CARD_W, CARD_H), (px + prod.width // 2, py + prod.height // 2), prod.width * .62, (90, 220, 240), .40)
    bg = Image.alpha_composite(bg, glow)
    bg = Image.alpha_composite(bg, shadow(bg.size,
                                         (px + prod.width * .10, py + prod.height * .92,
                                          px + prod.width * .90, py + prod.height * 1.01), blur=28, alpha=180))
    bg.paste(prod, (px, py), prod)
    dark = mean_lum(prod) < 120
    pw = int(prod.width * 0.235)
    pw = max(64, min(pw, 150))
    mx = px + int(prod.width * 0.285) - pw // 2
    my = py + int(prod.height * 0.66)
    bg = nameplate(bg, mx, my, pw, dark=dark)
    bg.convert("RGB").save(os.path.join(OUTB, sid + ".webp"), "WEBP", quality=86, method=6)


# ------------------------------------------------------------------ 映射
SID_CUT = {
    # 产品系列（17）
    "high-voltage": "p64", "high-power": "p70", "high-current": "p99", "high-frequency": "p76",
    "nanosecond": "p106", "microsecond": "p107", "bipolar": "p82", "programmable": "p89",
    "unipolar": "p72", "millisecond": "p113", "solid-state": "p33", "water-cooled": "p142",
    "modular": "p119", "pulse-generator": "p17", "systems": "p137", "lab": "p104",
    "explosion-proof": "p117",
    # 行业簇 / 应用
    "h-plating-surface": "p10", "h-ecm-edm": "p106", "h-plasma-coating": "p64", "h-water-environment": "p137",
    "h-energy-battery": "p82", "h-pulse-magnetic": "p99", "h-laser-research": "p105", "h-electrostatic": "p30",
    # 栏目 / 静态
    "home": "p137", "products": "p70", "applications": "p137", "cases": "p64", "tech": "p48",
    "news": "p97", "faq": "p50", "selection": "p34", "about": "p123", "contact": "p112",
    "download": "p73", "industry": "p76", "daily": "p45", "support": "p89", "service-area": "p67",
    "tech-basics": "p76", "tech-selection": "p82", "tech-process": "p64", "tech-maintenance": "p70",
    "case-generic": "p30", "404": "p25",
}


def build_sid_cut():
    return dict(SID_CUT)


def make_all():
    m = build_sid_cut()
    n = 0
    for sid, c in m.items():
        if not os.path.exists(os.path.join(CUT, c + ".webp")):
            print("skip missing", sid, c)
            continue
        card(sid, c)
        banner(sid, c)
        n += 2
    print("composed", n, "images for", len(m), "sids")


def hero():
    # 1) Hero：车间全景 banner(image93) 做底，叠加大功率整流柜切图与氛围光
    src = Image.open(os.path.join(SRC, "image93.jpeg")).convert("RGB")
    w, h = src.size  # 1500x450
    # 裁中间 450x450？不裁，改为 16:10 画布：车间带放上半部，下半部渐变压暗
    canvas = Image.new("RGB", (1600, 1200), (6, 18, 34))
    band = src.resize((1600, int(1600 * h / w)), Image.LANCZOS)  # 1600x480
    canvas.paste(band, (0, 0))
    # 填充下部：把 band 放大模糊后铺底
    fill = band.resize((1600, 1200), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    canvas = Image.composite(fill, canvas, Image.linear_gradient("L").resize((1600, 1200)).point(lambda v: 0))
    hero_im = Image.new("RGBA", (1600, 1200), (6, 18, 34, 255))
    hero_im.paste(canvas.convert("RGBA"), (0, 0))
    # 上半部车间带渐隐过渡
    grad = np.zeros((1200, 1600, 4), np.uint8)
    yy = np.linspace(0, 1, 1200)[:, None]
    a = np.clip((yy - 0.28) / 0.30, 0, 1) * 0.96 + 0.30
    grad[:, :, 0], grad[:, :, 1], grad[:, :, 2] = 7, 20, 38
    grad[:, :, 3] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    hero_im = Image.alpha_composite(hero_im, Image.fromarray(grad, "RGBA"))
    # 车间带本身压暗一点
    dk = Image.new("RGBA", (1600, 1200), (4, 14, 28, 0))
    aa = np.zeros((1200, 1600), np.float32)
    Y, X = np.mgrid[0:1200, 0:1600]
    aa = np.clip(0.22 + 0.34 * (X / 1600), 0, 0.6)
    aa[int(1200 * 0.26):, :] = 0
    dk.putalpha(Image.fromarray((aa * 255).astype(np.uint8)))
    hero_im = Image.alpha_composite(hero_im, dk)
    # 右侧大功率整流柜组
    hero_im = Image.alpha_composite(hero_im, radial((1600, 1200), (1180, 760), 860, (16, 100, 140), .55))
    unit = fit(cut("p137"), 760, 760)
    ux, uy = 1600 - unit.width - 90, 1200 - unit.height - 110
    sh = Image.new("L", (1600, 1200), 0)
    ImageDraw.Draw(sh).ellipse([ux + 40, uy + unit.height * .92, ux + unit.width - 40, uy + unit.height * 1.05], fill=200)
    sh = sh.filter(ImageFilter.GaussianBlur(36))
    shl = Image.new("RGBA", (1600, 1200), (0, 8, 18, 0)); shl.putalpha(sh)
    hero_im = Image.alpha_composite(hero_im, shl)
    hero_im = Image.alpha_composite(hero_im, radial((1600, 1200), (ux + unit.width // 2, uy + unit.height // 2), unit.width * .85, (60, 200, 230), .28))
    hero_im.paste(unit, (ux, uy), unit)
    # 铭牌（放大版）
    pw = 150
    hero_im = nameplate(hero_im, ux + int(unit.width * 0.30) - pw // 2, uy + int(unit.height * 0.68), pw, dark=False)
    hero_im.convert("RGB").save(os.path.join(OUTI, "hero-hall.webp"), "WEBP", quality=88, method=6)

    # 2) 车间图 image94（三联车间照）：取左+中两格拼成 1600x1200
    src2 = Image.open(os.path.join(SRC, "image94.png")).convert("RGB")
    w2, h2 = src2.size
    part = src2.crop((0, 0, int(w2 * 0.655), h2))  # 左+中
    part = part.resize((1600, int(1600 * part.height / part.width)), Image.LANCZOS)
    hp = part.height
    canvas2 = Image.new("RGB", (1600, 1200), (8, 22, 40))
    if hp < 1200:
        canvas2.paste(part, (0, (1200 - hp) // 2))
    else:
        canvas2.paste(part.crop((0, (hp - 1200) // 2, 1600, (hp - 1200) // 2 + 1200)), (0, 0))
    # 压暗
    ov = Image.new("RGBA", (1600, 1200), (5, 16, 30, 96))
    canvas2 = Image.alpha_composite(canvas2.convert("RGBA"), ov)
    canvas2.convert("RGB").save(os.path.join(OUTI, "hall-line.webp"), "WEBP", quality=86, method=6)
    print("hero + hall done")


if __name__ == "__main__":
    make_all()
    hero()