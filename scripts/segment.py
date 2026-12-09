#!/usr/bin/env python3
"""
segment.py – Tách người nói khỏi nền (mask trắng/đen) để đặt chữ/số khổng lồ PHÍA SAU người.
Chỉ cần khi dùng overlay "big_behind".

    pip install mediapipe opencv-python
    python3 segment.py aroll.mp4 -o mask.mp4

Sau đó thêm "mask": "mask.mp4" vào spec.json.
Lưu ý: cần máy có cài được mediapipe (Windows/macOS/Linux, Python 3.9–3.12).
"""
import argparse, subprocess
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('-o', '--out', default='mask.mp4')
    ap.add_argument('--feather', type=int, default=5)
    a = ap.parse_args()
    import cv2
    import mediapipe as mp
    seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0)
    cap = cv2.VideoCapture(a.src)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{w}x{h}',
                           '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16',
                           '-pix_fmt', 'yuv420p', a.out], stdin=subprocess.PIPE)
    prev = None
    n = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        m = seg.process(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).segmentation_mask
        m = cv2.GaussianBlur(m, (0, 0), a.feather)
        prev = m if prev is None else 0.6 * m + 0.4 * prev   # chống rung viền
        wr.stdin.write((np.clip(prev, 0, 1) * 255).astype(np.uint8).tobytes())
        n += 1
    wr.stdin.close(); wr.wait()
    print(f'Xong {n} khung hình -> {a.out}')


if __name__ == '__main__':
    main()
