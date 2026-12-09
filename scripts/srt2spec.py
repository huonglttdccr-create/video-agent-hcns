#!/usr/bin/env python3
"""
srt2spec.py – Chuyển file phụ đề .srt (từ CapCut / Premiere / Whisper) thành phần "captions" của spec.json.

    python3 srt2spec.py phude.srt -o spec.json --aroll aroll.mp4

Đánh dấu nhấn mạnh ngay trong SRT (tùy chọn):
    *từ khóa*      -> dòng chữ to trắng (keyword)
    [từ khóa]      -> chữ trắng trên hộp đỏ (redbox)
    _từ khóa_      -> chữ đỏ in nghiêng (reditalic)
Không đánh dấu: tự lấy 1–3 chữ cuối câu làm keyword.
Nếu spec.json đã có, chỉ thay phần captions, giữ nguyên cards / overlays.
"""
import argparse, json, os, re


def ts(s):
    h, m, rest = s.split(':')
    sec, ms = rest.replace('.', ',').split(',')
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def parse_srt(path):
    blocks = re.split(r'\n\s*\n', open(path, encoding='utf-8-sig').read().strip())
    out = []
    for b in blocks:
        lines = [l for l in b.strip().splitlines() if l.strip()]
        tl = [l for l in lines if '-->' in l]
        if not tl:
            continue
        a, b2 = [x.strip() for x in tl[0].split('-->')]
        text = ' '.join(lines[lines.index(tl[0]) + 1:])
        out.append((ts(a), ts(b2), text))
    return out


def split_caption(text):
    for pat, style in ((r'\[(.+?)\]', 'redbox'), (r'_(.+?)_', 'reditalic'), (r'\*(.+?)\*', 'normal')):
        m = re.search(pat, text)
        if m:
            small = (text[:m.start()] + ' ' + text[m.end():]).strip()
            return re.sub(r'[\[\]_*]', '', small), m.group(1), style
    words = text.split()
    k = 1 if len(words) <= 3 else (2 if len(words) <= 7 else 3)
    return ' '.join(words[:-k]), ' '.join(words[-k:]), 'normal'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('srt')
    ap.add_argument('-o', '--out', default='spec.json')
    ap.add_argument('--aroll', default='aroll.mp4')
    a = ap.parse_args()
    caps = []
    for s, e, text in parse_srt(a.srt):
        small, big, style = split_caption(text)
        caps.append({'start': round(s, 2), 'end': round(e, 2), 'small': small, 'big': big, 'style': style})
    if os.path.exists(a.out):
        spec = json.load(open(a.out, encoding='utf-8'))
    else:
        spec = {'canvas': {'w': 1080, 'h': 1920, 'fps': 30}, 'aroll': a.aroll, 'cards': [], 'overlays': [],
                'audio': {'sfx': True}}
    spec['captions'] = caps
    json.dump(spec, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'Đã ghi {len(caps)} phụ đề vào {a.out}')


if __name__ == '__main__':
    main()
