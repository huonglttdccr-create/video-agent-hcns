#!/usr/bin/env python3
"""
mix_audio.py – Xử lý âm thanh theo phong cách video mẫu:
  * Giọng: lọc ồn tần thấp, nén, chuẩn hóa -14 LUFS (LRA ~3)
  * Nhạc nền (tùy chọn): rất nhỏ, tự hạ thấp khi có giọng nói (ducking)
  * SFX tự sinh: whoosh khi chuyển cảnh card, pop khi thành phần đồ họa hiện, impact cho chữ "shout"
"""
import os, subprocess, tempfile
import numpy as np

SR = 48000


def _decode(path, t0=None, dur=None, filters=None):
    cmd = ['ffmpeg', '-v', 'error']
    if t0 is not None:
        cmd += ['-ss', str(t0)]
    if dur is not None:
        cmd += ['-t', str(dur)]
    cmd += ['-i', path]
    if filters:
        cmd += ['-af', filters]
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


# ---------------- SFX tự sinh (không cần file bản quyền) ----------------
def _onepole_lp(x, cut):
    """Lọc thông thấp 1 cực với tần số cắt thay đổi theo thời gian (mảng)."""
    y = np.zeros_like(x)
    a = np.exp(-2 * np.pi * cut / SR)
    s = 0.0
    for i in range(len(x)):
        s = (1 - a[i]) * x[i] + a[i] * s
        y[i] = s
    return y


def sfx_whoosh(dur=0.6):
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(n)
    cut = 300 + 5000 * np.sin(np.pi * t) ** 2
    x = _onepole_lp(noise, cut) - _onepole_lp(noise, cut * 0.25)
    env = np.sin(np.pi * t) ** 1.5
    x = x * env
    x /= np.abs(x).max() + 1e-9
    pan = t
    return np.stack([x * (1 - pan * 0.6), x * (0.4 + pan * 0.6)], 1) * 0.35


def sfx_pop(dur=0.09):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 950 - 350 * t / dur
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)
    return np.stack([x, x], 1) * 0.22


def sfx_impact(dur=0.7):
    n = int(SR * dur)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (70 - 30 * t / dur) * t) * np.exp(-t * 6)
    rng = np.random.default_rng(3)
    hit = rng.standard_normal(n) * np.exp(-t * 40) * 0.5
    x = boom + hit
    x /= np.abs(x).max()
    return np.stack([x, x], 1) * 0.45


def events(cards, overlays, t0, t1, fade=0.35):
    """Danh sách (thời điểm, loại SFX) tự suy ra từ kịch bản dựng."""
    ev = []
    for c in cards:
        ev.append((c['start'] - fade, 'whoosh'))
        ev.append((c['end'], 'whoosh'))
        for el in c.get('elements', []):
            if el['kind'] in ('flow',):
                ev += [(it.get('at', el.get('at', c['start'])), 'pop') for it in el['items']]
            elif el['kind'] == 'bars':
                ev += [(b.get('at', el.get('at', c['start'])), 'pop') for b in el['bars']]
            elif el['kind'] == 'list':
                ev += [(it.get('at', el.get('at', c['start'])), 'pop') for it in el['items']]
            else:
                ev.append((el.get('at', c['start']), 'pop'))
    for o in overlays:
        if o['kind'] == 'shout':
            ev.append((o['start'], 'impact'))
        elif o['kind'] in ('toggles', 'checklist'):
            ev.append((o['start'], 'pop'))
            ev += [(it[2], 'pop') for it in o['items'] if len(it) > 2]
        else:
            ev.append((o['start'], 'pop'))
    return [(t - t0, k) for t, k in ev if t0 <= t < t1]


def build_audio(spec, base_dir, src, t0, t1, cards, overlays, out_wav):
    a = spec.get('audio', {})
    dur = t1 - t0
    voice_f = a.get('voice_filter',
                    'highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,'
                    'loudnorm=I=-14:LRA=3:TP=-1.5')
    voice = _decode(src, t0, dur, voice_f)
    n = len(voice)
    mix = voice.copy()

    # nhạc nền + ducking
    m = a.get('music')
    if m and os.path.exists(os.path.join(base_dir, m['file'])):
        mus = _decode(os.path.join(base_dir, m['file']))
        reps = int(np.ceil(n / len(mus)))
        mus = np.tile(mus, (reps, 1))[:n]
        g = 10 ** (m.get('gain_db', -24) / 20)
        env = np.abs(voice).mean(1)
        k = int(SR * 0.25)
        env = np.convolve(env, np.ones(k) / k, mode='same')
        env = np.clip(env / (np.percentile(env, 90) + 1e-9), 0, 1)
        duck = 1 - m.get('duck', 0.55) * env
        fade = np.clip(np.arange(n) / (SR * 1.5), 0, 1) * np.clip((n - np.arange(n)) / (SR * 2), 0, 1)
        mix += mus * (g * duck * fade)[:, None]

    # SFX
    if a.get('sfx', True):
        bank = {'whoosh': sfx_whoosh(), 'pop': sfx_pop(), 'impact': sfx_impact()}
        gains = {'whoosh': 10 ** (a.get('whoosh_db', -6) / 20), 'pop': 10 ** (a.get('pop_db', -8) / 20),
                 'impact': 10 ** (a.get('impact_db', -4) / 20)}
        for t, k in events(cards, overlays, t0, t1):
            s = bank[k] * gains[k]
            st = int(max(0, t) * SR)
            if k == 'whoosh':
                st = max(0, st - len(s) // 2)
            en = min(n, st + len(s))
            if en > st:
                mix[st:en] += s[:en - st]

    tmp = tempfile.NamedTemporaryFile(suffix='.f32', delete=False)
    mix.astype(np.float32).tofile(tmp.name)
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', tmp.name,
                           '-af', 'alimiter=limit=0.89', out_wav])
    os.remove(tmp.name)


if __name__ == '__main__':
    import wave
    for name, fn in [('whoosh', sfx_whoosh), ('pop', sfx_pop), ('impact', sfx_impact)]:
        x = (np.clip(fn(), -1, 1) * 32767).astype(np.int16)
        with wave.open(f'sfx_{name}.wav', 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())
    print('Đã xuất sfx_whoosh.wav, sfx_pop.wav, sfx_impact.wav')
