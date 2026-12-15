import asyncio
import math
import os
import random
import re
import shutil
import struct
import subprocess
import wave
import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

OUTPUT_DIR = r"F:\YouTube_AI_Projects\AI_Videos_Output"
TEMP_ROOT = r"F:\YouTube_AI_Projects\AI_Videos_Output\_temp"

FONT_SAN_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
if not os.path.exists(FONT_SAN_BOLD):
    FONT_SAN_BOLD = r"C:\Windows\Fonts\arialbd.ttf"

FONT_COMIC_BOLD = r"C:\Windows\Fonts\comicbd.ttf"
if not os.path.exists(FONT_COMIC_BOLD):
    FONT_COMIC_BOLD = FONT_SAN_BOLD

_FONT_CACHE = {}


def get_font(path, size):
    key = (path, max(12, int(round(size))))
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(key[0], key[1])
    return _FONT_CACHE[key]


# =====================================================================
# 1. PROCEDURAL ROYALTY-FREE MYSTERY AMBIENT BGM (100% Copyright-Safe)
# =====================================================================
def generate_mystery_bgm_wav(out_wav_path, duration_sec, sample_rate=24000):
    """Synthesizes a dark cinematic mystery drone + subtle low pulse."""
    n_samples = int(max(1.0, duration_sec + 1.0) * sample_rate)
    buf = bytearray(n_samples * 2)
    # D2 (73.42 Hz), A2 (110.0 Hz), F3 (174.61 Hz) dark D-minor ambient pad
    f1, f2, f3, f4 = 73.42, 110.00, 146.83, 174.61
    two_pi = 2.0 * math.pi

    for i in range(n_samples):
        t = i / sample_rate
        # Smooth fade-in (1.0s) and fade-out (1.5s)
        env = 1.0
        if t < 1.0:
            env = t / 1.0
        elif t > duration_sec - 1.5:
            env = max(0.0, (duration_sec - t) / 1.5)

        lfo1 = 0.65 + 0.35 * math.sin(two_pi * 0.18 * t)
        lfo2 = 0.55 + 0.45 * math.sin(two_pi * 0.11 * t + 1.3)
        # Subtle slow suspense heartbeat pulse every ~1.6s
        beat_phase = (t % 1.6) / 1.6
        pulse = math.exp(-18.0 * beat_phase) * math.sin(two_pi * 52.0 * t) * 0.28

        val = (
            0.38 * math.sin(two_pi * f1 * t) * lfo1
            + 0.24 * math.sin(two_pi * f2 * t + 0.4 * math.sin(two_pi * 0.25 * t)) * lfo2
            + 0.16 * math.sin(two_pi * f3 * t)
            + 0.10 * math.sin(two_pi * f4 * t) * (0.5 + 0.5 * math.cos(two_pi * 0.09 * t))
            + pulse
        )
        sample = int(max(-32000, min(32000, val * env * 9500)))
        struct.pack_into("<h", buf, i * 2, sample)

    with wave.open(out_wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(buf)


# =====================================================================
# 2. VOICEOVER GENERATION (Edge-TTS + Windows Offline SAPI Fallback)
# =====================================================================
async def _tts_save(text, voice, rate_str, out_mp3):
    for attempt in range(5):
        try:
            comm = edge_tts.Communicate(text, voice, rate=rate_str)
            await comm.save(out_mp3)
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 400:
                return True
        except Exception:
            await asyncio.sleep(1.5 * (attempt + 1))
    return False


def _google_vi_tts_fallback(text, out_mp3):
    """100% Vietnamese fallback via Google Translate TTS if Edge WebSocket drops."""
    import urllib.parse
    import urllib.request

    # Split into <=180-char chunks at punctuation/spaces
    words = text.split()
    chunks, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if len(cand) <= 175:
            cur = cand
        else:
            if cur:
                chunks.append(cur)
            cur = w
    if cur:
        chunks.append(cur)

    mp3_bytes = bytearray()
    for ch in chunks:
        q = urllib.parse.quote(ch)
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&tl=vi&client=tw-ob&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            mp3_bytes.extend(resp.read())
    if len(mp3_bytes) > 400:
        with open(out_mp3, "wb") as f:
            f.write(mp3_bytes)
        return True
    return False


def probe_duration(ff_exe, media_path):
    r = subprocess.run([ff_exe, "-i", media_path], capture_output=True, text=True)
    for ln in r.stderr.splitlines():
        if "Duration:" in ln:
            t = ln.split("Duration:")[1].split(",")[0].strip()
            parts = t.split(":")
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    return 3.5


def synthesize_scene_audios(scenes, voice, speed_pct, work_dir, progress_cb=None):
    os.makedirs(work_dir, exist_ok=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    rate_str = f"{speed_pct:+d}%"
    padded_wavs = []
    durations = []
    is_vietnamese = voice.lower().startswith("vi-")

    for idx, sc in enumerate(scenes):
        if progress_cb:
            progress_cb(f"Đang tạo giọng đọc AI cảnh {idx + 1}/{len(scenes)}...", int(5 + 20 * idx / max(1, len(scenes))))
        text = (sc.get("narration") or "").strip() or "..."
        raw_mp3 = os.path.join(work_dir, f"raw_{idx:02d}.mp3")
        ok = asyncio.run(_tts_save(text, voice, rate_str, raw_mp3))
        if not ok:
            if is_vietnamese:
                # NEVER fall back to English Windows SAPI (Microsoft David) for Vietnamese!
                ok_g = _google_vi_tts_fallback(text, raw_mp3)
                if not ok_g:
                    raise RuntimeError(f"Mất kết nối mạng khi tạo giọng đọc tiếng Việt ở cảnh {idx + 1}. Vui lòng thử lại!")
            else:
                raw_wav = os.path.join(work_dir, f"raw_{idx:02d}.wav")
                safe_txt = text.replace('"', "'")
                ps = (
                    "Add-Type -AssemblyName System.Speech; "
                    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                    f"$s.SetOutputToWaveFile('{raw_wav}'); "
                    f"$s.Speak(\"{safe_txt}\"); $s.Dispose()"
                )
                subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
                raw_mp3 = raw_wav

        d_raw = probe_duration(ff, raw_mp3)
        pad = 0.45 if idx == len(scenes) - 1 else 0.22
        padded_wav = os.path.join(work_dir, f"pad_{idx:02d}.wav")
        subprocess.run([
            ff, "-y", "-i", raw_mp3,
            "-af", f"apad=pad_dur={pad:.2f}",
            "-ar", "24000", "-ac", "1", padded_wav
        ], check=True, capture_output=True)
        durations.append(d_raw + pad)
        padded_wavs.append(padded_wav)

    # Concatenate voiceover
    concat_txt = os.path.join(work_dir, "vo_concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as cf:
        for p in padded_wavs:
            cf.write(f"file '{p.replace(chr(92), '/')}'\n")

    vo_wav = os.path.join(work_dir, "vo_full.wav")
    subprocess.run([
        ff, "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-ar", "24000", "-ac", "1", vo_wav
    ], check=True, capture_output=True)
    return vo_wav, durations


def mix_voice_and_bgm(vo_wav, total_dur, use_bgm, bgm_vol, work_dir):
    if not use_bgm:
        return vo_wav
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    bgm_wav = os.path.join(work_dir, "bgm.wav")
    generate_mystery_bgm_wav(bgm_wav, total_dur, sample_rate=24000)
    mixed_wav = os.path.join(work_dir, "mixed_full.wav")
    vol = max(0.03, min(0.45, float(bgm_vol)))
    subprocess.run([
        ff, "-y", "-i", vo_wav, "-i", bgm_wav,
        "-filter_complex", f"[0:a]volume=1.05[vo];[1:a]volume={vol:.2f}[bg];[vo][bg]amix=inputs=2:duration=first:dropout_transition=1[out]",
        "-map", "[out]", "-ar", "44100", "-ac", "1", mixed_wav
    ], check=True, capture_output=True)
    return mixed_wav


# =====================================================================
# 3. DYNAMIC SHORT-BURST SUBTITLES (4-7 words per beat, Shorts Safe Zone)
# =====================================================================
def split_into_subtitle_chunks(narration, duration_sec, max_words=6):
    """Splits narration into crisp 4-6 word chunks timed proportionally."""
    words = narration.strip().split()
    if not words:
        return []
    chunks = []
    cur = []
    for w in words:
        cur.append(w)
        # Break naturally at sentence/clause punctuation or max_words
        if len(cur) >= max_words or (len(cur) >= 3 and w[-1] in ".?!,;—:"):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        if chunks and len(cur) <= 2:
            chunks[-1] = chunks[-1] + " " + " ".join(cur)
        else:
            chunks.append(" ".join(cur))

    total_chars = sum(max(1, len(c)) for c in chunks)
    # Leave tiny 0.15s breathing room at scene end
    active_dur = max(0.5, duration_sec - 0.15)
    timed = []
    t_cursor = 0.0
    for c in chunks:
        seg_d = active_dur * (max(1, len(c)) / total_chars)
        timed.append((t_cursor, t_cursor + seg_d, c))
        t_cursor += seg_d
    return timed


def wrap_text_lines(draw, text, font, max_px_width):
    words = text.split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_px_width or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return "\n".join(lines)


# =====================================================================
# 4. MODE A: @NhungDieuBiAnAI — CINEMATIC ARCHIVAL HISTORY (9:16)
# =====================================================================
def prepare_cover_image(img_path, target_w, target_h):
    """Loads image (or creates atmospheric dark bronze fallback) scaled to cover 9:16 + 18% margin for Ken Burns."""
    over_w, over_h = int(target_w * 1.18), int(target_h * 1.18)
    if img_path and os.path.exists(img_path):
        try:
            im = Image.open(img_path).convert("RGB")
            iw, ih = im.size
            scale = max(over_w / iw, over_h / ih)
            nw, nh = int(iw * scale) + 2, int(ih * scale) + 2
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)
            # Center crop to over_w x over_h
            left = (nw - over_w) // 2
            top = (nh - over_h) // 2
            im = im.crop((left, top, left + over_w, top + over_h))
            # Subtle cinematic contrast & color grade
            im = ImageEnhance.Contrast(im).enhance(1.08)
            im = ImageEnhance.Color(im).enhance(0.94)
            return im
        except Exception:
            pass

    # Atmospheric dark historical parchment/stone fallback (zero ugly neon placeholders!)
    im = Image.new("RGB", (over_w, over_h), (24, 22, 20))
    d = ImageDraw.Draw(im)
    rng = random.Random(42)
    for _ in range(120):
        x, y = rng.randint(0, over_w), rng.randint(0, over_h)
        r = rng.randint(30, 160)
        c = rng.randint(28, 46)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c + 6, c + 2, c - 4))
    im = im.filter(ImageFilter.GaussianBlur(24))
    return im


def build_cinematic_vignette(w, h):
    """Pre-builds an RGBA dark top & bottom cinema gradient overlay for instant compositing."""
    vig = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(vig)
    for y in range(h):
        alpha = 0
        if y < int(h * 0.26):
            u = 1.0 - (y / (h * 0.26))
            alpha = int(145 * (u ** 1.6))
        elif y > int(h * 0.56):
            u = (y - h * 0.56) / (h * 0.44)
            alpha = int(205 * (u ** 1.35))
        if alpha > 0:
            d.line([(0, y), (w, y)], fill=(8, 10, 14, alpha))
    return vig


def render_history_frame(base_over_img, vig_rgba, particles, w, h, motion_idx, t, dur, hook_text, sub_chunks, is_first_scene):
    ow, oh = base_over_img.size
    prog = min(1.0, max(0.0, t / max(0.1, dur)))
    # Smooth cosine easing
    p_smooth = 0.5 - 0.5 * math.cos(math.pi * prog)

    # 4 varied Ken Burns camera movements
    mode = motion_idx % 4
    if mode == 0:  # Zoom in center
        crop_scale = 1.0 - 0.13 * p_smooth
        cw, ch = int(ow * crop_scale), int(oh * crop_scale)
        cx, cy = (ow - cw) // 2, (oh - ch) // 2
    elif mode == 1:  # Zoom out center
        crop_scale = 0.87 + 0.13 * p_smooth
        cw, ch = int(ow * crop_scale), int(oh * crop_scale)
        cx, cy = (ow - cw) // 2, (oh - ch) // 2
    elif mode == 2:  # Pan left->right + slight zoom
        cw, ch = int(ow * 0.89), int(oh * 0.89)
        cx = int((ow - cw) * p_smooth)
        cy = (oh - ch) // 2
    else:  # Pan top->bottom + slight zoom
        cw, ch = int(ow * 0.89), int(oh * 0.89)
        cx = (ow - cw) // 2
        cy = int((oh - ch) * p_smooth)

    frame = base_over_img.crop((cx, cy, cx + cw, cy + ch)).resize((w, h), Image.Resampling.BILINEAR).convert("RGBA")
    frame = Image.alpha_composite(frame, vig_rgba)
    d = ImageDraw.Draw(frame)

    # Floating warm golden dust embers
    for px0, py0, spd, rad, alpha in particles:
        px = (px0 + math.sin(t * 1.3 + py0 * 0.01) * 26) % w
        py = (py0 - t * spd) % h
        d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(250, 214, 135, alpha))

    # PUNCHY 2.5-SECOND HOOK ON SCENE 1 (modeled on the 2,262-view Qin Shi Huang winner!)
    if is_first_scene and hook_text and t <= min(dur, 2.8):
        pop = min(1.0, t / 0.22)
        f_hook = get_font(FONT_SAN_BOLD, int(62 * (0.88 + 0.12 * pop)))
        wrapped_hook = wrap_text_lines(d, hook_text.upper(), f_hook, int(w * 0.84))
        hy = int(h * 0.34)
        d.multiline_text((w // 2 + 3, hy + 4), wrapped_hook, font=f_hook, fill=(0, 0, 0, 230),
                         anchor="mm", align="center", spacing=12)
        d.multiline_text((w // 2, hy), wrapped_hook, font=f_hook, fill=(255, 218, 68, 255),
                         anchor="mm", align="center", spacing=12, stroke_width=5, stroke_fill=(15, 15, 15, 255))

    # DYNAMIC SHORT-BURST SUBTITLES (Safe zone: y = 69% of 1920 = 1325px, max width 82% = 885px)
    active_chunk = None
    chunk_start = 0.0
    for st, et, txt in sub_chunks:
        if st <= t <= et + 0.04:
            active_chunk = txt
            chunk_start = st
            break

    if active_chunk:
        dt = max(0.0, t - chunk_start)
        pop = min(1.0, dt / 0.14)
        f_sub = get_font(FONT_SAN_BOLD, 48 if w == 1080 else 44)
        wrapped = wrap_text_lines(d, active_chunk, f_sub, int(w * 0.82))
        sy = int(h * (0.69 if h > w else 0.82) + (1.0 - pop) * 18)

        # Clean pill backdrop behind subtitle for 100% instant readability without clutter
        bbox = d.multiline_textbbox((w // 2, sy), wrapped, font=f_sub, anchor="mm", align="center", spacing=10)
        pad_x, pad_y = 28, 16
        d.rounded_rectangle(
            [bbox[0] - pad_x, bbox[1] - pad_y, bbox[2] + pad_x, bbox[3] + pad_y],
            radius=20,
            fill=(12, 14, 20, 175),
        )
        d.multiline_text((w // 2, sy), wrapped, font=f_sub, fill=(255, 255, 255, 255),
                         anchor="mm", align="center", spacing=10, stroke_width=3, stroke_fill=(0, 0, 0, 255))

    return frame.convert("RGB")


# =====================================================================
# 5. MODE B: @AncientUnknownsDoodle — 24FPS HAND-DRAWN 2D DOODLE
# =====================================================================
BLACK = (24, 24, 24)
WHITE = (255, 255, 255)
CREAM = (246, 244, 234)
INDIGO = (53, 55, 130)
NAVY = (30, 54, 82)
SAVANNA_SKY = (242, 138, 48)
DAY_SKY = (171, 211, 229)
SKY_BLUE = (127, 181, 213)
CAVE_WALL = (61, 50, 32)
CAVE_FLOOR = (88, 68, 40)
BROWN = (153, 110, 68)
DARK_BROWN = (122, 79, 42)
TAN = (214, 182, 136)
GREEN = (78, 154, 69)
RED = (224, 48, 43)
ORANGE = (245, 130, 32)
YELLOW = (244, 196, 48)
MAUVE = (145, 126, 184)
GRAY = (138, 138, 138)
LIGHT_GRAY = (195, 195, 195)


def _wline(d, x1, y1, x2, y2, color=BLACK, width=5, boil=0):
    steps = max(3, int(math.hypot(x2 - x1, y2 - y1) / 26))
    pts = []
    for i in range(steps + 1):
        u = i / steps
        env = math.sin(math.pi * u)
        pts.append((x1 + (x2 - x1) * u + 1.4 * env * math.sin(5 * u + boil),
                    y1 + (y2 - y1) * u + 1.4 * env * math.cos(4.5 * u + boil)))
    d.line(pts, fill=color, width=max(2, int(width)), joint="curve")


def _wpoly(d, pts_in, fill=None, outline=BLACK, width=5, boil=0):
    pts = list(pts_in) + [pts_in[0]]
    dense = []
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 30))
        for k in range(steps):
            u = k / steps
            env = math.sin(math.pi * u)
            dense.append((x1 + (x2 - x1) * u + 1.2 * env * math.sin(4 * u + boil + i),
                          y1 + (y2 - y1) * u + 1.2 * env * math.cos(3.6 * u + boil - i)))
    dense.append(pts[-1])
    if fill:
        d.polygon(dense, fill=fill)
    if outline:
        d.line(dense, fill=outline, width=max(2, int(width)), joint="curve")


def _wellipse(d, cx, cy, rx, ry, fill=WHITE, outline=BLACK, width=5, boil=0):
    if rx <= 1 or ry <= 1:
        return
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        wob = 1.0 + 0.016 * math.sin(3 * a + boil)
        pts.append((cx + rx * wob * math.cos(a), cy + ry * wob * math.sin(a)))
    pts.append(pts[0])
    if fill:
        d.polygon(pts, fill=fill)
    if outline:
        d.line(pts, fill=outline, width=max(2, int(width)), joint="curve")


def _draw_doodle_char(d, x, y, scale, kind, t, boil):
    bob = math.sin(t * 3.5) * 4 * scale
    hr = 48 * scale
    hy = y - 220 * scale - bob
    tt, tb = hy + hr, y - 80 * scale - bob
    blink = (int(t * 10) % 27) == 24

    if kind == "ancient":
        _wpoly(d, [(x - 26 * scale, tt + 4), (x + 26 * scale, tt + 4),
                   (x + 32 * scale, tb + 8), (x - 32 * scale, tb + 8)], fill=TAN, width=5, boil=boil)
    elif kind == "scientist":
        _wpoly(d, [(x - 26 * scale, tt + 4), (x + 26 * scale, tt + 4),
                   (x + 34 * scale, tb + 12), (x - 34 * scale, tb + 12)], fill=WHITE, width=5, boil=boil)
    else:
        _wline(d, x, tt, x, tb, width=6, boil=boil)

    _wline(d, x, tb, x - 22 * scale, y, width=6, boil=boil)
    _wline(d, x, tb, x + 22 * scale, y, width=6, boil=boil)
    sway = math.sin(t * 2.8) * 6 * scale
    _wline(d, x, tt + 16 * scale, x - 36 * scale - sway, tt + 72 * scale, width=5.5, boil=boil)
    _wline(d, x, tt + 16 * scale, x + 36 * scale + sway, tt + 72 * scale, width=5.5, boil=boil)

    _wellipse(d, x, hy, hr, hr, fill=WHITE, width=5.5, boil=boil)
    if kind == "you":
        _wpoly(d, [(x - 34 * scale, hy - 22 * scale), (x - 22 * scale, hy - 62 * scale),
                   (x - 6 * scale, hy - 46 * scale), (x + 12 * scale, hy - 70 * scale),
                   (x + 20 * scale, hy - 48 * scale), (x + 36 * scale, hy - 58 * scale),
                   (x + 34 * scale, hy - 22 * scale)], fill=ORANGE, width=5, boil=boil)
    elif kind == "ancient":
        _wpoly(d, [(x - 36 * scale, hy - 24 * scale), (x - 24 * scale, hy - 54 * scale),
                   (x - 6 * scale, hy - 40 * scale), (x + 10 * scale, hy - 58 * scale),
                   (x + 28 * scale, hy - 48 * scale), (x + 36 * scale, hy - 24 * scale)], fill=DARK_BROWN, width=5, boil=boil)
    elif kind == "explorer":
        _wellipse(d, x, hy - 28 * scale, 56 * scale, 14 * scale, fill=BROWN, width=5, boil=boil)
        _wpoly(d, [(x - 36 * scale, hy - 28 * scale), (x - 26 * scale, hy - 62 * scale),
                   (x + 26 * scale, hy - 62 * scale), (x + 36 * scale, hy - 28 * scale)], fill=BROWN, width=5, boil=boil)

    ex1, ex2, ey = x - 14 * scale, x + 14 * scale, hy - 4 * scale
    if blink:
        _wline(d, ex1 - 6 * scale, ey, ex1 + 6 * scale, ey, width=3.5)
        _wline(d, ex2 - 6 * scale, ey, ex2 + 6 * scale, ey, width=3.5)
    else:
        d.ellipse([ex1 - 5 * scale, ey - 6 * scale, ex1 + 5 * scale, ey + 6 * scale], fill=BLACK)
        d.ellipse([ex2 - 5 * scale, ey - 6 * scale, ex2 + 5 * scale, ey + 6 * scale], fill=BLACK)
    _wline(d, ex1 - 8 * scale, ey - 16 * scale, ex1 + 8 * scale, ey - 14 * scale, width=3.8)
    _wline(d, ex2 - 8 * scale, ey - 19 * scale, ex2 + 8 * scale, ey - 15 * scale, width=3.8)
    _wline(d, x - 11 * scale, hy + 18 * scale, x + 11 * scale, hy + 20 * scale, width=4)


def render_doodle_frame(w, h, preset, hook_text, sub_chunks, t, dur, f_idx):
    boil = f_idx // 4
    gy = int(h * 0.58) if h > w else int(h * 0.78)
    cx = w // 2
    sc_fac = 1.25 if h > w else 1.0

    # Background preset
    if preset in ("mystery_night", "ghost_dna"):
        bg_col, gr_col, dark = INDIGO, BROWN, True
    elif preset == "cave_discovery":
        bg_col, gr_col, dark = CAVE_WALL, CAVE_FLOOR, True
    elif preset == "ancient_savanna":
        bg_col, gr_col, dark = SAVANNA_SKY, TAN, True
    elif preset == "outdoor_map":
        bg_col, gr_col, dark = DAY_SKY, TAN, False
    else:
        bg_col, gr_col, dark = CREAM, TAN, False

    img = Image.new("RGB", (w, h), bg_col)
    d = ImageDraw.Draw(img)

    if bg_col == INDIGO:
        rng = random.Random(77)
        for _ in range(32):
            sx, sy = rng.randint(40, w - 40), rng.randint(40, gy - 40)
            d.ellipse([sx - 3, sy - 3, sx + 3, sy + 3], fill=WHITE)

    _wpoly(d, [(0, gy), (w // 2, gy - 8), (w, gy + 4), (w, h), (0, h)], fill=gr_col, width=6, boil=boil)

    # Top headline
    if hook_text:
        f_top = get_font(FONT_COMIC_BOLD, 50 if h > w else 46)
        wrapped_top = wrap_text_lines(d, hook_text.upper(), f_top, int(w * 0.86))
        ty = int(h * 0.11)
        d.multiline_text((cx, ty), wrapped_top, font=f_top,
                         fill=WHITE if dark else RED, anchor="mm", align="center",
                         stroke_width=4 if dark else 0, stroke_fill=BLACK)

    # Preset scene actors & props
    if preset == "mystery_night":
        f_q = get_font(FONT_COMIC_BOLD, 165)
        d.text((cx, int(gy - 340 * sc_fac + math.sin(t * 4.5) * 12)), "?", font=f_q,
               fill=RED, anchor="mm", stroke_width=5, stroke_fill=BLACK)
        _draw_doodle_char(d, cx, gy, sc_fac, "you", t, boil)
    elif preset == "cave_discovery":
        _wpoly(d, [(cx - 190, gy), (cx - 155, gy - 370), (cx, gy - 460), (cx + 155, gy - 370), (cx + 190, gy)],
               fill=BLACK, width=6, boil=boil)
        _wellipse(d, cx + 210, gy - 140, 48, 48, fill=YELLOW, outline=None)
        _draw_doodle_char(d, cx + 140, gy, sc_fac * 0.95, "explorer", t, boil)
    elif preset == "ancient_savanna":
        # Campfire + ancient & modern side-by-side
        flk = math.sin(t * 12) * 10
        _wpoly(d, [(cx - 32, gy), (cx - 14, gy - 68 + flk), (cx + 4, gy - 38), (cx + 18, gy - 75 - flk), (cx + 34, gy)],
               fill=ORANGE, width=4.5, boil=boil)
        _draw_doodle_char(d, cx - 210, gy, sc_fac * 0.95, "ancient", t, boil)
        _draw_doodle_char(d, cx + 210, gy, sc_fac * 0.95, "you", t + 0.6, boil)
    elif preset == "ghost_dna":
        # Floating mauve ghost + DNA + main character
        gy_g = gy - 240 * sc_fac + math.sin(t * 3.5) * 14
        _wellipse(d, cx + 170, gy_g, 68, 84, fill=MAUVE, width=5.5, boil=boil)
        d.ellipse([cx + 150, gy_g - 18, cx + 162, gy_g - 2], fill=BLACK)
        d.ellipse([cx + 178, gy_g - 18, cx + 190, gy_g - 2], fill=BLACK)
        _draw_doodle_char(d, cx - 165, gy, sc_fac, "you", t, boil)
    else:  # science_compare / outdoor_map
        _draw_doodle_char(d, cx - 200, gy, sc_fac * 0.95, "scientist", t, boil)
        _wpoly(d, [(cx + 20, gy - 310), (cx + 290, gy - 310), (cx + 290, gy - 90), (cx + 20, gy - 90)],
               fill=WHITE, width=5.5, boil=boil)
        f_q = get_font(FONT_COMIC_BOLD, 105)
        d.text((cx + 155, gy - 200 + math.sin(t * 5) * 6), "?!", font=f_q, fill=RED, anchor="mm")

    # Dynamic short-burst caption box
    active_chunk = None
    for st, et, txt in sub_chunks:
        if st <= t <= et + 0.04:
            active_chunk = txt
            break
    if active_chunk:
        f_sub = get_font(FONT_COMIC_BOLD, 40 if h > w else 36)
        wrapped = wrap_text_lines(d, active_chunk, f_sub, int(w * 0.78))
        sy = int(h * (0.76 if h > w else 0.87))
        lines_n = wrapped.count("\n") + 1
        bh = lines_n * 54 + 36
        _wpoly(d, [(int(w * 0.08), sy - bh // 2), (int(w * 0.92), sy - bh // 2),
                   (int(w * 0.92), sy + bh // 2), (int(w * 0.08), sy + bh // 2)],
               fill=WHITE, width=6, boil=boil)
        d.multiline_text((cx, sy), wrapped, font=f_sub, fill=BLACK, anchor="mm", align="center", spacing=8)

    return img


# =====================================================================
# 6. MAIN RENDER ENTRYPOINT
# =====================================================================
def render_project(project, progress_cb=None):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    job_id = project.get("job_id", "job")
    work_dir = os.path.join(TEMP_ROOT, job_id)
    os.makedirs(work_dir, exist_ok=True)

    mode = project.get("mode", "history_vn")  # "history_vn" | "doodle_2d"
    aspect = project.get("aspect", "9:16")
    w, h = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    fps = 24
    scenes = project.get("scenes") or []
    if not scenes:
        raise ValueError("Chưa có cảnh nào trong kịch bản!")

    voice = project.get("voice") or ("vi-VN-NamMinhNeural" if mode == "history_vn" else "en-US-AndrewNeural")
    speed_pct = int(project.get("speed_pct", 8))
    use_bgm = bool(project.get("use_bgm", True))
    bgm_vol = float(project.get("bgm_vol", 0.16))

    # 1. Audio + Durations
    vo_wav, durations = synthesize_scene_audios(scenes, voice, speed_pct, work_dir, progress_cb)
    total_dur = sum(durations)
    if progress_cb:
        progress_cb("Đang tạo & hòa âm nhạc nền bí ẩn (không bản quyền)...", 28)
    final_audio = mix_voice_and_bgm(vo_wav, total_dur, use_bgm, bgm_vol, work_dir)

    # 2. Precompute per-scene assets & subtitle bursts
    vig_rgba = build_cinematic_vignette(w, h) if mode == "history_vn" else None
    rng = random.Random(101)
    particles = [(rng.randint(0, w), rng.randint(0, h), rng.uniform(22, 55), rng.choice([2, 3, 4]), rng.randint(70, 165))
                 for _ in range(26)]

    prepared_scenes = []
    for idx, (sc, dur) in enumerate(zip(scenes, durations)):
        sub_chunks = split_into_subtitle_chunks(sc.get("narration", ""), dur, max_words=6)
        base_img = prepare_cover_image(sc.get("image_path"), w, h) if mode == "history_vn" else None
        prepared_scenes.append((idx, sc, dur, sub_chunks, base_img))

    # 3. Stream 24fps frames directly into ffmpeg H.264 encoder
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", (project.get("slug") or "video"))[:45].strip("_") or "ai_video"
    out_mp4 = os.path.join(OUTPUT_DIR, f"{slug}_{job_id[-6:]}.mp4")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    ff_log_path = os.path.join(work_dir, "ffmpeg_err.log")
    cmd = [
        ff, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-i", final_audio,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        out_mp4,
    ]
    ff_log_fp = open(ff_log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ff_log_fp)
    total_frames_est = max(1, int(total_dur * fps))
    rendered = 0

    try:
        for idx, sc, dur, sub_chunks, base_img in prepared_scenes:
            n_frames = max(1, int(round(dur * fps)))
            hook_txt = (sc.get("hook") or "").strip()
            preset = sc.get("doodle_preset") or "mystery_night"
            for f in range(n_frames):
                t = f / fps
                if mode == "history_vn":
                    im = render_history_frame(base_img, vig_rgba, particles, w, h, idx, t, dur, hook_txt, sub_chunks, idx == 0)
                else:
                    im = render_doodle_frame(w, h, preset, hook_txt, sub_chunks, t, dur, rendered)
                proc.stdin.write(im.tobytes())
                rendered += 1
                if progress_cb and rendered % 24 == 0:
                    pct = min(96, int(30 + 66 * rendered / total_frames_est))
                    progress_cb(f"Đang render chuyển động 24fps: cảnh {idx + 1}/{len(scenes)} ({rendered}/{total_frames_est} frames)...", pct)
    finally:
        if proc.stdin:
            proc.stdin.close()

    ret = proc.wait()
    ff_log_fp.close()
    stderr_txt = ""
    if os.path.exists(ff_log_path):
        with open(ff_log_path, "r", encoding="utf-8", errors="replace") as lf:
            stderr_txt = lf.read()
    shutil.rmtree(work_dir, ignore_errors=True)
    if ret != 0:
        raise RuntimeError(f"Lỗi mã hóa ffmpeg: {stderr_txt[-1200:]}")

    if progress_cb:
        progress_cb("Hoàn tất xuất video Full HD!", 100)

    return {
        "video_path": out_mp4,
        "duration_sec": round(total_dur, 2),
        "size_mb": round(os.path.getsize(out_mp4) / (1024 * 1024), 2),
    }
