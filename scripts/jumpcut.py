#!/usr/bin/env python3
"""
jumpcut.py – Cắt bỏ khoảng lặng giữa các câu (nhịp nói liền mạch như video mẫu).

    python3 jumpcut.py raw.mp4 -o aroll.mp4 [--noise -35] [--min-silence 0.35] [--pad 0.08]

Chạy TRƯỚC khi tạo phụ đề, vì thời gian video thay đổi sau khi cắt.
"""
import argparse, re, subprocess


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('-o', '--out', default='aroll.mp4')
    ap.add_argument('--noise', type=float, default=-35, help='ngưỡng im lặng (dB)')
    ap.add_argument('--min-silence', type=float, default=0.35, help='khoảng lặng tối thiểu để cắt (giây)')
    ap.add_argument('--pad', type=float, default=0.08, help='giữ lại trước/sau mỗi câu (giây)')
    a = ap.parse_args()

    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                         '-of', 'csv=p=0', a.src]).decode())
    log = subprocess.run(['ffmpeg', '-i', a.src, '-af', f'silencedetect=noise={a.noise}dB:d={a.min_silence}',
                          '-f', 'null', '-'], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    keep, cur = [], 0.0
    for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
        if s + a.pad > cur:
            keep.append((cur, s + a.pad))
        cur = max(cur, e - a.pad)
    if cur < dur:
        keep.append((cur, dur))
    keep = [(max(0, s), min(dur, e)) for s, e in keep if e - s > 0.12]
    expr = '+'.join(f'between(t,{s:.3f},{e:.3f})' for s, e in keep)
    removed = dur - sum(e - s for s, e in keep)
    print(f'Giữ {len(keep)} đoạn, cắt bỏ {removed:.1f}s khoảng lặng / {dur:.1f}s')
    with open(a.out + '.filter.txt', 'w') as f:
        f.write(f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB[v];[0:a]aselect='{expr}',asetpts=N/SR/TB[a]")
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', a.src, '-filter_complex_script', a.out + '.filter.txt',
                           '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                           '-c:a', 'aac', '-b:a', '192k', a.out])
    print('Xong:', a.out)


if __name__ == '__main__':
    main()
