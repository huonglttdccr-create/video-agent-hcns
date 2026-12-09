#!/usr/bin/env python3
"""
render.py – Dựng video phong cách "Dark Motion HR" từ 1 video A-roll + file kịch bản dựng (JSON).

Cách chạy:
    python3 render.py spec.json -o output.mp4 [--preview 0-15]

Yêu cầu: Python 3.9+, Pillow, numpy, ffmpeg trong PATH.
Xem references/spec-format.md để biết cấu trúc spec.json.
"""
import argparse, json, math, os, subprocess, sys, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, '..', 'assets', 'fonts')

# ---------------- Bảng màu & thông số (khớp video mẫu) ----------------
RED = (229, 37, 42)
RED_DARK = (92, 20, 22)
GREEN = (52, 199, 89)
WHITE = (255, 255, 255)
GRAY = (160, 160, 168)
CARD_BG_IN = (40, 40, 45)
CARD_BG_OUT = (10, 10, 12)
PANEL = (28, 28, 32)
PANEL_BORDER = (48, 48, 54)
FADE = 0.35          # thời gian chuyển cảnh A-roll <-> card (giây)
WORD_IN = 0.22       # thời gian 1 chữ hiện (blur -> nét)
POP_IN = 0.30        # thời gian 1 thành phần đồ họa hiện

FONTS = {
    'regular': 'BeVietnamPro_400Regular.ttf', 'medium': 'BeVietnamPro_500Medium.ttf',
    'semibold': 'BeVietnamPro_600SemiBold.ttf', 'bold': 'BeVietnamPro_700Bold.ttf',
    'extrabold': 'BeVietnamPro_800ExtraBold.ttf', 'black': 'BeVietnamPro_900Black.ttf',
    'italic': 'BeVietnamPro_800ExtraBold_Italic.ttf',
}


@functools.lru_cache(maxsize=256)
def font(weight, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, FONTS[weight]), int(size))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_back(p):
    p = clamp(p)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


@functools.lru_cache(maxsize=4096)
def text_img(text, weight, size, color, tracking=0):
    """Ảnh RGBA chứa 1 đoạn chữ (có lề để làm mờ)."""
    f = font(weight, size)
    pad = int(size * 0.5)
    if tracking:
        w = int(sum(f.getlength(c) + tracking for c in text)) + 2 * pad
    else:
        w = int(f.getlength(text)) + 2 * pad
    asc, desc = f.getmetrics()
    h = asc + desc + 2 * pad
    im = Image.new('RGBA', (max(w, 1), h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if tracking:
        x = pad
        for c in text:
            d.text((x, pad), c, font=f, fill=color + (255,))
            x += f.getlength(c) + tracking
    else:
        d.text((pad, pad), text, font=f, fill=color + (255,))
    return im, pad


def paste(base, im, x, y, alpha=1.0, blur=0.0, scale=1.0):
    """Dán ảnh RGBA lên base (RGBA) với alpha / blur / scale; (x,y) = góc trên trái."""
    if alpha <= 0.01:
        return
    if scale != 1.0:
        w, h = im.size
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        im = im.resize((nw, nh), Image.LANCZOS)
        x, y = x - (nw - w) / 2, y - (nh - h) / 2
    if blur > 0.3:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 0.999:
        a = im.getchannel('A').point(lambda v: int(v * alpha))
        im = im.copy()
        im.putalpha(a)
    base.alpha_composite(im, (int(round(x)), int(round(y))))


def rounded(size, radius, fill, outline=None, width=1):
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=fill, outline=outline, width=width)
    return im


def fast_blur(im, r):
    """Làm mờ nhanh ảnh lớn: thu nhỏ -> blur -> phóng to."""
    if r < 1:
        return im
    k = 4
    small = im.resize((im.width // k, im.height // k), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(r / k))
    return small.resize(im.size, Image.BILINEAR)


def glass(bg, box, radius=28, tint=0.16):
    """Tấm kính mờ (glassmorphism) cắt từ nền."""
    x0, y0, x1, y1 = [int(v) for v in box]
    region = bg.crop((x0, y0, x1, y1)).convert('RGB')
    region = region.filter(ImageFilter.GaussianBlur(28))
    white = Image.new('RGB', region.size, (255, 255, 255))
    region = Image.blend(region, white, tint).convert('RGBA')
    mask = Image.new('L', region.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, region.width - 1, region.height - 1], radius=radius, fill=255)
    region.putalpha(mask)
    ImageDraw.Draw(region).rounded_rectangle([0, 0, region.width - 1, region.height - 1], radius=radius,
                                             outline=(255, 255, 255, 60), width=2)
    return region


# ---------------- Icon vẽ tay (nét đỏ) ----------------
def draw_icon(d, name, cx, cy, s, color=RED, w=5):
    if name == 'home':
        d.line([(cx - s, cy), (cx, cy - s), (cx + s, cy)], fill=color, width=w, joint='curve')
        d.rectangle([cx - s * 0.7, cy - s * 0.1, cx + s * 0.7, cy + s * 0.8], outline=color, width=w)
        d.rectangle([cx - s * 0.2, cy + s * 0.3, cx + s * 0.2, cy + s * 0.8], outline=color, width=w)
    elif name == 'plus':
        d.ellipse([cx - s, cy - s, cx + s, cy + s], outline=color, width=w)
        d.line([(cx - s * 0.5, cy), (cx + s * 0.5, cy)], fill=color, width=w)
        d.line([(cx, cy - s * 0.5), (cx, cy + s * 0.5)], fill=color, width=w)
    elif name == 'warning':
        d.polygon([(cx, cy - s), (cx + s, cy + s * 0.8), (cx - s, cy + s * 0.8)], outline=color, width=w)
        d.line([(cx, cy - s * 0.3), (cx, cy + s * 0.25)], fill=color, width=w)
        d.ellipse([cx - w * 0.6, cy + s * 0.45, cx + w * 0.6, cy + s * 0.45 + w * 1.2], fill=color)
    elif name == 'chart':
        d.rectangle([cx - s, cy - s * 0.8, cx + s, cy + s * 0.8], outline=color, width=w)
        d.line([(cx - s * 0.7, cy + s * 0.4), (cx - s * 0.2, cy - s * 0.1), (cx + s * 0.2, cy + s * 0.2),
                (cx + s * 0.7, cy - s * 0.4)], fill=color, width=w, joint='curve')
    elif name == 'doc':
        d.rectangle([cx - s * 0.75, cy - s, cx + s * 0.75, cy + s], outline=color, width=w)
        for k in (-0.4, 0, 0.4):
            d.line([(cx - s * 0.4, cy + s * k), (cx + s * 0.4, cy + s * k)], fill=color, width=max(2, w - 1))
    elif name == 'check':
        d.line([(cx - s * 0.6, cy), (cx - s * 0.15, cy + s * 0.5), (cx + s * 0.65, cy - s * 0.5)],
               fill=color, width=w, joint='curve')
    elif name == 'x':
        d.line([(cx - s * 0.5, cy - s * 0.5), (cx + s * 0.5, cy + s * 0.5)], fill=color, width=w)
        d.line([(cx - s * 0.5, cy + s * 0.5), (cx + s * 0.5, cy - s * 0.5)], fill=color, width=w)
    elif name == 'money':
        d.ellipse([cx - s, cy - s, cx + s, cy + s], outline=color, width=w)
        f = font('extrabold', s * 1.2)
        d.text((cx, cy), '₫', font=f, fill=color, anchor='mm')
    else:  # fallback: chấm tròn
        d.ellipse([cx - s * 0.4, cy - s * 0.4, cx + s * 0.4, cy + s * 0.4], fill=color)


class Renderer:
    def __init__(self, spec, base_dir):
        self.spec = spec
        self.dir = base_dir
        c = spec.get('canvas', {})
        self.W, self.H, self.fps = c.get('w', 1080), c.get('h', 1920), c.get('fps', 30)
        self.u = self.W / 1080.0  # hệ số tỉ lệ
        self.cards = sorted(spec.get('cards', []), key=lambda x: x['start'])
        self.caps = sorted(spec.get('captions', []), key=lambda x: x['start'])
        for i, c in enumerate(self.caps):
            if 'end' not in c:
                c['end'] = self.caps[i + 1]['start'] if i + 1 < len(self.caps) else c['start'] + 2.5
        self.overlays = spec.get('overlays', [])
        self._grade = self._make_grade()
        self._card_bg = self._make_card_bg()

    # ---------- nền ----------
    def _make_grade(self):
        """Lớp phủ tối dần ở nửa dưới + vignette nhẹ (giống video mẫu)."""
        W, H = self.W, self.H
        y = np.linspace(0, 1, H)[:, None]
        a = np.clip((y - 0.45) / 0.5, 0, 1) ** 1.4 * 0.88
        xx = np.linspace(-1, 1, W)[None, :]
        yy = np.linspace(-1, 1, H)[:, None]
        vig = np.clip((np.sqrt(xx ** 2 * 0.9 + yy ** 2 * 0.5) - 0.65) / 0.6, 0, 1) * 0.35
        alpha = np.clip(a + vig, 0, 0.92)
        arr = np.zeros((H, W, 4), np.uint8)
        arr[..., 3] = (alpha * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGBA')

    def _make_card_bg(self):
        W, H = self.W, self.H
        xx = np.linspace(-1, 1, W)[None, :]
        yy = np.linspace(-1, 1, H)[:, None]
        r = np.clip(np.sqrt(xx ** 2 + (yy + 0.35) ** 2) / 1.6, 0, 1)
        inn, out = np.array(CARD_BG_IN), np.array(CARD_BG_OUT)
        arr = (inn[None, None, :] * (1 - r[..., None]) + out[None, None, :] * r[..., None]).astype(np.uint8)
        return Image.fromarray(arr, 'RGB').convert('RGBA')

    def card_at(self, t):
        for c in self.cards:
            if c['start'] - FADE <= t < c['end'] + FADE:
                return c
        return None

    def base_frame(self, t, aroll_rgb, mask):
        """Trả về (frame RGBA, scene) với scene = 'aroll' | 'card'."""
        ar = Image.fromarray(aroll_rgb, 'RGB').convert('RGBA')
        ar.alpha_composite(self._grade)
        behind = [o for o in self.overlays if o['kind'] == 'big_behind' and o['start'] <= t < o['end']]
        if behind:
            ar = self._big_behind(ar, aroll_rgb, mask, behind[0], t)
        c = self.card_at(t)
        if not c:
            # A-roll vừa quay lại sau card: nét dần
            prev = [k for k in self.cards if 0 <= t - k['end'] - FADE < FADE]
            if prev:
                p = (t - prev[0]['end'] - FADE) / FADE
                return fast_blur(ar, 30 * (1 - ease_out(p))), 'aroll'
            return ar, 'aroll'
        if t < c['start']:            # A-roll mờ dần -> card
            p = ease_out((t - (c['start'] - FADE)) / FADE)
            return Image.blend(fast_blur(ar, 30 * p), self._card_bg, p), 'card'
        if t >= c['end']:             # card -> A-roll mờ
            p = ease_out((t - c['end']) / FADE)
            return Image.blend(self._card_bg, fast_blur(ar, 30), p), 'card'
        return self._card_bg.copy(), 'card'

    def _big_behind(self, ar, aroll_rgb, mask, o, t):
        """Chữ/số khổng lồ màu đỏ nằm SAU người nói (cần mask)."""
        W, H, u = self.W, self.H, self.u
        p = ease_out((t - o['start']) / 0.5)
        size = o.get('size', 330) * u
        im, pad = text_img(o['text'], 'black', size, RED)
        im = im.copy()
        # mờ dần phía dưới
        g = np.linspace(1, 0.15, im.height)[:, None]
        a = (np.array(im.getchannel('A')) * g).astype(np.uint8)
        im.putalpha(Image.fromarray(a))
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        x = W / 2 - im.width / 2
        y = o.get('y', 0.10) * H
        paste(layer, im, x, y, alpha=p, scale=1.12 - 0.12 * p)
        out = ar.copy()
        out.alpha_composite(layer)
        if mask is not None:  # đặt người nói lên trên lại
            person = Image.fromarray(aroll_rgb, 'RGB').convert('RGBA')
            person.alpha_composite(self._grade)
            person.putalpha(Image.fromarray(mask))
            out.alpha_composite(person)
        return out

    # ---------- phụ đề động ----------
    def caption_layer(self, frame, t, scene):
        W, H, u = self.W, self.H, self.u
        active = [c for c in self.caps if c['start'] <= t < c['end'] + 0.15]
        if not active:
            return
        c = active[-1]
        exit_p = clamp((t - c['end']) / 0.15) if t >= c['end'] else 0.0
        small_words = c.get('small', '').split()
        big_words = c.get('big', '').split()
        n = len(small_words) + len(big_words)
        if n == 0:
            return
        dur = max(0.3, (c['end'] - c['start']))
        times = c.get('times') or [c['start'] + dur * 0.8 * i / max(1, n) for i in range(n)]
        style = c.get('style', 'normal')
        centered = scene == 'card'
        panel_up = any(o['kind'] in ('toggles', 'checklist') and o['start'] <= t < o['end'] for o in self.overlays)
        if centered:
            base_y = c.get('y', 0.155) * H
        else:
            base_y = (0.70 if panel_up else c.get('y', 0.56)) * H
        x_left = 0.10 * W
        s_size, b_size, sub_size = 40 * u, 76 * u, 32 * u
        if scene == 'card':
            b_size = 78 * u

        def line(words, wtimes, weight, size, color, y, box=False):
            imgs = [text_img(w, weight, size, color) for w in words]
            space = font(weight, size).getlength(' ')
            widths = [font(weight, size).getlength(w) for w in words]
            total = sum(widths) + space * (len(words) - 1)
            x = (W - total) / 2 if centered else x_left
            if box and words:
                bp = clamp((t - wtimes[0]) / 0.25)
                bw = int((total + 36 * u) * ease_out(bp))
                bh = int(size * 1.32)
                if bw > 4:
                    rect = rounded((bw, bh), int(6 * u), RED + (255,))
                    paste(frame, rect, x - 18 * u, y + size * 0.08, alpha=1 - exit_p)
            for (im, pad), w_, tw in zip(imgs, widths, wtimes):
                p = clamp((t - tw) / WORD_IN)
                if p > 0:
                    e = ease_out(p)
                    paste(frame, im, x - pad, y - pad + (1 - e) * 14 * u,
                          alpha=e * (1 - exit_p), blur=(1 - e) * 9 * u + exit_p * 8)
                x += w_ + space
            return size * 1.25

        y = base_y
        ts = times[:len(small_words)]
        tb = times[len(small_words):]
        if small_words:
            y += line(small_words, ts, 'medium', s_size, (235, 235, 240), y)
        if big_words:
            if style == 'redbox':
                y += line(big_words, tb, 'black', b_size, WHITE, y, box=True) + 8 * u
            elif style == 'reditalic':
                y += line(big_words, tb, 'italic', b_size, RED, y)
            else:
                y += line(big_words, tb, 'extrabold', b_size, WHITE, y)
        if c.get('sub'):
            sp = clamp((t - (tb[-1] if tb else c['start'])) / WORD_IN)
            line(c['sub'].split(), [c['end'] - 0.4] * len(c['sub'].split()), 'medium', sub_size, GRAY, y)

    # ---------- thành phần trên card ----------
    def card_elements(self, frame, t, card):
        W, H, u = self.W, self.H, self.u
        fade_out = clamp((t - card['end']) / FADE) if t >= card['end'] else 0.0
        vis = 1 - fade_out
        d = ImageDraw.Draw(frame)
        for el in card.get('elements', []):
            k = el['kind']
            at = el.get('at', card['start'])
            p = clamp((t - at) / POP_IN)
            if k == 'stat':
                if p <= 0:
                    continue
                e = ease_out(p)
                y0 = el.get('y', 0.40) * H
                x0 = 0.10 * W
                # nhãn: gạch đỏ + chữ in hoa giãn chữ
                d.line([(x0, y0 + 16 * u), (x0 + 22 * u, y0 + 16 * u)], fill=RED + (int(255 * e * vis),), width=int(4 * u))
                lab, lp = text_img(el.get('label', '').upper(), 'semibold', 26 * u, GRAY, tracking=int(3 * u))
                paste(frame, lab, x0 + 34 * u - lp, y0 - lp, alpha=e * vis)
                vy = y0 + 50 * u
                val, vp = text_img(el['value'], 'extrabold', 170 * u, WHITE)
                paste(frame, val, x0 - vp, vy - vp + (1 - e) * 30 * u, alpha=e * vis, blur=(1 - e) * 10)
                vw = font('extrabold', 170 * u).getlength(el['value'])
                if el.get('unit'):
                    pu = clamp((t - at - 0.25) / POP_IN)
                    un, up = text_img(el['unit'], 'extrabold', 150 * u, RED)
                    paste(frame, un, x0 + vw + 30 * u - up, vy + 12 * u - up + (1 - ease_out(pu)) * 30 * u,
                          alpha=ease_out(pu) * vis, blur=(1 - ease_out(pu)) * 10)
                    vw += 30 * u + font('extrabold', 150 * u).getlength(el['unit'])
                pl = clamp((t - at - 0.45) / 0.5)
                ly = vy + 215 * u
                lw = (vw + 10 * u) * ease_out(pl)
                if lw > 2:
                    d.rectangle([x0, ly, x0 + lw, ly + 9 * u], fill=RED + (int(255 * vis),))
                    d.rectangle([x0, ly + 22 * u, x0 + lw * 0.55, ly + 25 * u], fill=(80, 80, 88, int(255 * vis)))
            elif k == 'icon':
                if p <= 0:
                    continue
                e = ease_back(p)
                s = 190 * u
                cx, cy = W / 2, el.get('y', 0.47) * H
                tile = rounded((int(s), int(s)), int(44 * u), RED_DARK + (255,), outline=(150, 34, 38, 255), width=int(3 * u))
                td = ImageDraw.Draw(tile)
                draw_icon(td, el.get('icon', 'home'), s / 2, s / 2, s * 0.22, color=(255, 70, 72), w=int(7 * u))
                paste(frame, tile, cx - s / 2, cy - s / 2, alpha=clamp(p * 2) * vis, scale=max(0.01, e))
                if el.get('label'):
                    lab, lp = text_img(el['label'], 'medium', 28 * u, GRAY)
                    paste(frame, lab, cx - lab.width / 2, cy + s / 2 + 30 * u - lp, alpha=clamp(p) * vis)
            elif k == 'flow':
                items = el['items']
                n = len(items)
                r = 62 * u
                gap = (W * 0.80 - 2 * r * n) / max(1, n - 1)
                cy = el.get('y', 0.48) * H
                for i, it in enumerate(items):
                    pi = clamp((t - it.get('at', at)) / POP_IN)
                    if pi <= 0:
                        continue
                    cx = W * 0.10 + r + i * (2 * r + gap)
                    if i > 0:
                        ax0, ax1 = cx - r - gap + 14 * u, cx - r - 14 * u
                        am = ax0 + (ax1 - ax0) * ease_out(pi)
                        d.line([(ax0, cy), (am, cy)], fill=RED + (int(255 * vis),), width=int(5 * u))
                        if pi > 0.8:
                            d.polygon([(ax1, cy), (ax1 - 16 * u, cy - 10 * u), (ax1 - 16 * u, cy + 10 * u)], fill=RED + (int(255 * vis),))
                    circ = Image.new('RGBA', (int(2 * r + 8), int(2 * r + 8)), (0, 0, 0, 0))
                    cd = ImageDraw.Draw(circ)
                    cd.ellipse([4, 4, 2 * r + 4, 2 * r + 4], fill=(22, 22, 26, 255), outline=RED + (255,), width=int(5 * u))
                    draw_icon(cd, it.get('icon', 'dot'), r + 4, r + 4, r * 0.42, w=int(5 * u))
                    paste(frame, circ, cx - r - 4, cy - r - 4, alpha=clamp(pi * 2) * vis, scale=max(0.01, ease_back(pi)))
                    lab, lp = text_img(it.get('label', ''), 'bold', 27 * u, WHITE)
                    paste(frame, lab, cx - lab.width / 2, cy + r + 22 * u - lp, alpha=pi * vis)
            elif k == 'bars':
                bars = el['bars']
                n = len(bars)
                bw = 170 * u
                base = el.get('y', 0.60) * H
                maxv = max(b['value'] for b in bars)
                maxh = 0.30 * H
                x0 = 0.10 * W
                for i, b in enumerate(bars):
                    pb = clamp((t - b.get('at', at)) / 0.55)
                    if pb <= 0:
                        continue
                    hh = maxh * b['value'] / maxv * ease_out(pb)
                    bx = x0 + i * (bw + 90 * u)
                    if hh > 2:
                        col = np.linspace(0, 1, max(2, int(hh)))[:, None]
                        top, bot = np.array(RED), np.array((242, 178, 51))
                        arr = (top * (1 - col) + bot * col).astype(np.uint8)
                        arr = np.repeat(arr[:, None, :], int(bw), axis=1)
                        bar = Image.fromarray(arr, 'RGB').convert('RGBA')
                        paste(frame, bar, bx, base - hh, alpha=vis)
                    if pb > 0.6:
                        pill_t, pp = text_img(b.get('text', ''), 'bold', 24 * u, WHITE)
                        pw, ph = pill_t.width - 2 * pp + 24 * u, 40 * u
                        pill = rounded((int(pw), int(ph)), int(ph / 2), RED + (255,))
                        px = bx + bw / 2 - pw / 2
                        py = base - hh - ph - 12 * u
                        paste(frame, pill, px, py, alpha=vis)
                        paste(frame, pill_t, px + 12 * u - pp, py + 5 * u - pp, alpha=vis)
                    lab, lp = text_img(b.get('label', ''), 'medium', 24 * u, GRAY)
                    paste(frame, lab, bx + bw / 2 - lab.width / 2, base + 16 * u - lp, alpha=clamp(pb * 2) * vis)
            elif k == 'list':
                items = el['items']
                y = el.get('y', 0.29) * H
                cw, ch = 0.80 * W, 150 * u
                for i, it in enumerate(items):
                    pi = clamp((t - it.get('at', at)) / POP_IN)
                    if pi > 0:
                        e = ease_out(pi)
                        card = rounded((int(cw), int(ch)), int(22 * u), PANEL + (255,), outline=PANEL_BORDER + (255,), width=2)
                        cd = ImageDraw.Draw(card)
                        cd.ellipse([22 * u, 20 * u, 58 * u, 56 * u], fill=RED + (255,))
                        cd.text((40 * u, 38 * u), '%02d' % (i + 1), font=font('bold', 17 * u), fill=WHITE, anchor='mm')
                        cd.text((22 * u, 70 * u), it['title'], font=font('extrabold', 34 * u), fill=WHITE)
                        cd.text((22 * u, 112 * u), it.get('sub', ''), font=font('medium', 20 * u), fill=GRAY)
                        paste(frame, card, 0.10 * W, y + (1 - e) * 40 * u, alpha=e * vis)
                    y += ch + 24 * u

    # ---------- lớp phủ trên A-roll ----------
    def overlay_layer(self, frame, t, scene):
        W, H, u = self.W, self.H, self.u
        for o in self.overlays:
            k = o['kind']
            if k == 'big_behind' or not (o['start'] <= t < o['end'] + 0.25):
                continue
            p = clamp((t - o['start']) / POP_IN)
            q = 1 - clamp((t - o['end']) / 0.25) if t >= o['end'] else 1.0
            e = ease_out(p) * q
            if k == 'lower_third':
                name, np_ = text_img(o['name'], 'extrabold', 28 * u, (10, 10, 12))
                bw, bh = name.width - 2 * np_ + 24 * u, 46 * u
                x, y = 0.10 * W + (1 - e) * -30 * u, o.get('y', 0.735) * H
                paste(frame, rounded((int(bw), int(bh)), int(4 * u), (255, 255, 255, 255)), x, y, alpha=e)
                paste(frame, name, x + 12 * u - np_, y + 6 * u - np_, alpha=e)
                role, rp = text_img(o.get('role', ''), 'medium', 22 * u, (220, 220, 225))
                paste(frame, role, x - rp, y + bh + 6 * u - rp, alpha=e)
            elif k == 'doc_chip':
                cw, ch = 0.70 * W, 92 * u
                x, y = W / 2 - cw / 2, o.get('y', 0.165) * H + (1 - e) * -20 * u
                chip = glass(frame, (x, y, x + cw, y + ch), radius=int(22 * u), tint=0.22)
                cd = ImageDraw.Draw(chip)
                cd.rounded_rectangle([18 * u, 20 * u, 70 * u, 72 * u], radius=int(12 * u), fill=RED + (255,))
                draw_icon(cd, 'doc', 44 * u, 46 * u, 15 * u, color=WHITE, w=int(3 * u))
                cd.text((88 * u, 16 * u), o['title'], font=font('extrabold', 30 * u), fill=WHITE)
                cd.text((88 * u, 56 * u), o.get('sub', ''), font=font('medium', 19 * u), fill=(225, 225, 230))
                paste(frame, chip, x, y, alpha=e)
            elif k in ('toggles', 'checklist'):
                items = o['items']
                rowh = 64 * u
                head = 50 * u if o.get('title') else 0
                cw, ch = 0.62 * W, head + rowh * len(items) + 24 * u
                x, y = W / 2 - cw / 2, o.get('y', 0.53) * H - ch / 2 + (1 - e) * 20 * u
                pnl = glass(frame, (x, y, x + cw, y + ch), radius=int(26 * u), tint=0.20)
                cd = ImageDraw.Draw(pnl)
                if o.get('title'):
                    cd.text((26 * u, 18 * u), o['title'].upper(), font=font('extrabold', 22 * u), fill=RED)
                for i, it in enumerate(items):
                    label, state, at = it[0], it[1], it[2] if len(it) > 2 else o['start']
                    pi = clamp((t - at) / POP_IN)
                    if pi <= 0:
                        continue
                    ry = head + 14 * u + i * rowh
                    a = int(255 * pi)
                    if k == 'toggles':
                        cd.text((26 * u, ry + 14 * u), label, font=font('semibold', 26 * u), fill=WHITE + (a,))
                        sx = cw - 120 * u
                        col = GREEN if state else RED
                        cd.rounded_rectangle([sx, ry + 10 * u, sx + 84 * u, ry + 54 * u], radius=int(22 * u), fill=col + (a,))
                        kx = sx + (62 * u if state else 22 * u)
                        cd.ellipse([kx - 18 * u, ry + 14 * u, kx + 18 * u, ry + 50 * u], fill=(255, 255, 255, a))
                        draw_icon(cd, 'check' if state else 'x', kx, ry + 32 * u, 10 * u, color=col, w=int(3 * u))
                    else:
                        cd.ellipse([26 * u, ry + 14 * u, 62 * u, ry + 50 * u], fill=RED + (a,))
                        draw_icon(cd, 'check', 44 * u, ry + 32 * u, 11 * u, color=WHITE, w=int(4 * u))
                        cd.text((78 * u, ry + 14 * u), label, font=font('bold', 27 * u), fill=WHITE + (a,))
                paste(frame, pnl, x, y, alpha=e)
            elif k == 'shout':
                im, pad = text_img(o['text'].upper(), 'black', o.get('size', 130) * u, RED)
                sh = im.copy().filter(ImageFilter.GaussianBlur(6))
                rot = o.get('rotate', 5)
                pe = ease_back(p) * q
                im2 = im.rotate(rot, expand=True, resample=Image.BICUBIC)
                sh2 = sh.rotate(rot, expand=True, resample=Image.BICUBIC)
                x = W / 2 - im2.width / 2
                y = o.get('y', 0.16) * H
                blk = Image.new('RGBA', sh2.size, (0, 0, 0, 0))
                blk.putalpha(sh2.getchannel('A').point(lambda v: int(v * 0.55)))
                paste(frame, blk, x + 6 * u, y + 8 * u, alpha=q, scale=max(0.01, 0.6 + 0.4 * pe))
                paste(frame, im2, x, y, alpha=q, scale=max(0.01, 0.6 + 0.4 * pe))

    # ---------- render ----------
    def render(self, out_path, t0=None, t1=None):
        W, H, fps = self.W, self.H, self.fps
        src = os.path.join(self.dir, self.spec['aroll'])
        dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                             '-of', 'csv=p=0', src]).decode().strip())
        t0 = t0 or 0.0
        t1 = min(t1 or dur, dur)
        vf = f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}'
        reader = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(t1 - t0), '-i', src,
                                   '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        mreader = None
        if self.spec.get('mask'):
            mreader = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(t1 - t0),
                                        '-i', os.path.join(self.dir, self.spec['mask']), '-vf', vf,
                                        '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
        tmp_v = out_path + '.video.mp4'
        writer = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                                   '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset',
                                   'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', tmp_v], stdin=subprocess.PIPE)
        fsz = W * H * 3
        i = 0
        total = int((t1 - t0) * fps)
        while True:
            buf = reader.stdout.read(fsz)
            if len(buf) < fsz:
                break
            mask = None
            if mreader:
                mb = mreader.stdout.read(W * H)
                if len(mb) == W * H:
                    mask = np.frombuffer(mb, np.uint8).reshape(H, W)
            t = t0 + i / fps
            arr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            frame, scene = self.base_frame(t, arr, mask)
            card = self.card_at(t)
            if card:
                self.card_elements(frame, t, card)
            if scene == 'aroll':
                self.overlay_layer(frame, t, scene)
            self.caption_layer(frame, t, scene)
            writer.stdin.write(frame.convert('RGB').tobytes())
            i += 1
            if i % (fps * 5) == 0:
                print(f'  {i}/{total} khung hình', flush=True)
        writer.stdin.close()
        writer.wait()
        reader.wait()
        # ---- âm thanh ----
        audio = out_path + '.audio.wav'
        from mix_audio import build_audio
        build_audio(self.spec, self.dir, src, t0, t1, self.cards, self.overlays, audio)
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', tmp_v, '-i', audio, '-c:v', 'copy',
                               '-c:a', 'aac', '-b:a', '192k', '-shortest', out_path])
        os.remove(tmp_v)
        os.remove(audio)
        print('Xong:', out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('spec')
    ap.add_argument('-o', '--out', default='output.mp4')
    ap.add_argument('--preview', help='Chỉ dựng 1 đoạn, ví dụ 0-15 (giây)')
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding='utf-8'))
    sys.path.insert(0, HERE)
    t0 = t1 = None
    if a.preview:
        t0, t1 = [float(v) for v in a.preview.split('-')]
    Renderer(spec, os.path.dirname(os.path.abspath(a.spec))).render(a.out, t0, t1)


if __name__ == '__main__':
    main()
