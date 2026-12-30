from pathlib import Path
import shutil
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import signal

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.certs import ensure_self_signed_cert, generate_qr_filter, generate_qr_spectrogram, load_monospace_font
from src.config import (
    ASSETS_DIR,
    DINING_TABLE_01_PATH,
    FAVORITE_BOOK_PATH,
    HIDDEN_IMAGE_DECOY_TEXT,
    HIDDEN_IMAGE_PATH,
    HIDDEN_IMAGE_TEXT,
    SPECTROGRAM_DURATION_SECONDS,
    SPECTROGRAM_MAX_HZ,
    SPECTROGRAM_MIN_HZ,
    SPECTROGRAM_SAMPLE_RATE,
    SPECTROGRAM_TEXT,
    USB_FILES_DIR,
    VOICE_MEMO_PATH,
)


_load_font = load_monospace_font


def _draw_placeholder_banner(draw: ImageDraw.ImageDraw, width: int, text: str = "PLACEHOLDER") -> None:
    banner_h = 38
    draw.rectangle([(0, 0), (width, banner_h)], fill=(20, 20, 20), outline=(0, 255, 65), width=2)
    font = _load_font(18)
    draw.text((16, 9), text, fill=(0, 255, 65), font=font)


def generate_dining_table_images() -> None:
    width, height = 1000, 700
    for include_mug, out_path in [
        (True, DINING_TABLE_01_PATH),
        (False, USB_FILES_DIR / "dining_table_02.jpg"),
    ]:
        img = Image.new("RGB", (width, height), (28, 24, 20))
        draw = ImageDraw.Draw(img)

        # Table surface
        draw.rectangle([(90, 90), (910, 620)], fill=(96, 64, 40), outline=(145, 102, 68), width=6)

        # Plates and utensils
        draw.ellipse([(210, 240), (390, 420)], fill=(225, 225, 220), outline=(150, 150, 145), width=4)
        draw.ellipse([(240, 270), (360, 390)], fill=(210, 210, 205), outline=(170, 170, 165), width=2)
        draw.rectangle([(175, 250), (190, 400)], fill=(185, 190, 195))
        draw.rectangle([(410, 250), (425, 400)], fill=(185, 190, 195))

        # Notebook
        draw.rectangle([(520, 160), (740, 340)], fill=(235, 228, 200), outline=(80, 70, 50), width=3)
        for y in range(195, 320, 24):
            draw.line([(540, y), (720, y)], fill=(120, 145, 190), width=2)

        # Desk lamp
        draw.ellipse([(760, 430), (880, 550)], fill=(60, 65, 70), outline=(130, 135, 140), width=4)
        draw.ellipse([(795, 465), (845, 515)], fill=(245, 220, 140))

        # Coaster spot
        draw.ellipse([(580, 410), (700, 530)], fill=(72, 48, 30), outline=(120, 90, 65), width=3)

        if include_mug:
            draw.ellipse([(595, 425), (685, 515)], fill=(205, 35, 35), outline=(255, 215, 215), width=4)
            draw.arc([(672, 445), (715, 495)], start=270, end=90, fill=(205, 35, 35), width=10)
        else:
            draw.ellipse([(605, 435), (675, 505)], outline=(140, 105, 75), width=2)

        _draw_placeholder_banner(draw, width)
        img.save(out_path, format="JPEG", quality=92)


def generate_murder_weapon_image() -> None:
    width, height = 1000, 700
    img = Image.new("RGB", (width, height), (18, 22, 20))
    draw = ImageDraw.Draw(img)

    # Stainless steel evidence tray
    draw.rectangle([(70, 90), (930, 630)], fill=(45, 52, 56), outline=(110, 120, 125), width=5)

    # Knife blade
    blade = [(210, 320), (580, 290), (620, 360), (260, 385)]
    draw.polygon(blade, fill=(195, 205, 215), outline=(235, 240, 245))
    # Knife handle
    draw.rounded_rectangle([(585, 300), (805, 365)], radius=16, fill=(32, 24, 22), outline=(90, 80, 75), width=3)

    # Dry dark-red splatters
    for cx, cy, r in [(280, 345, 22), (355, 322, 16), (430, 348, 26), (510, 330, 14), (310, 430, 18), (470, 445, 12)]:
        draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], fill=(130, 18, 22))

    # Prominent yellow physical tag tied to handle
    draw.line([(765, 360), (745, 445)], fill=(230, 230, 210), width=4)
    draw.rectangle([(605, 440), (890, 560)], fill=(245, 210, 45), outline=(20, 20, 20), width=4)
    draw.ellipse([(737, 450), (753, 466)], fill=(45, 52, 56))
    for y in (492, 514, 536):
        draw.line([(640, y), (855, y)], fill=(40, 35, 20), width=4)

    _draw_placeholder_banner(draw, width)
    img.save(USB_FILES_DIR / "murder_weapon.jpg", format="JPEG", quality=92)


def generate_cipher_alphabet_chart() -> None:
    width, height = 1100, 740
    img = Image.new("RGB", (width, height), (8, 12, 10))
    draw = ImageDraw.Draw(img)

    draw.rectangle([(18, 18), (width - 18, height - 18)], outline=(0, 255, 65), width=3)
    cell_font = _load_font(22)

    morse_table: list[tuple[str, str]] = [
        ("A", ". _"), ("B", "_ . . ."), ("C", "_ . _ ."), ("D", "_ . ."),
        ("E", "."), ("F", ". . _ ."), ("G", "_ _ ."), ("H", ". . . ."),
        ("I", ". ."), ("J", ". _ _ _"), ("K", "_ . _"), ("L", ". _ . ."),
        ("M", "_ _"), ("N", "_ ."), ("O", "_ _ _"), ("P", ". _ _ ."),
        ("Q", "_ _ . _"), ("R", ". _ ."), ("S", ". . ."), ("T", "_"),
        ("U", ". . _"), ("V", ". . . _"), ("W", ". _ _"), ("X", "_ . . _"),
        ("Y", "_ . _ _"), ("Z", "_ _ . ."),
        ("0", "_ _ _ _ _"), ("1", ". _ _ _ _"), ("2", ". . _ _ _"), ("3", ". . . _ _"),
        ("4", ". . . . _"), ("5", ". . . . ."), ("6", "_ . . . ."), ("7", "_ _ . . ."),
        ("8", "_ _ _ . ."), ("9", "_ _ _ _ ."),
    ]

    cols = 4
    col_w = (width - 80) // cols
    row_h = 72
    start_x = 46
    start_y = 48

    for idx, (char, code) in enumerate(morse_table):
        col = idx % cols
        row = idx // cols
        x = start_x + col * col_w
        y = start_y + row * row_h
        draw.rectangle([(x, y), (x + col_w - 16, y + row_h - 10)], fill=(12, 22, 16), outline=(0, 140, 45), width=2)
        draw.text((x + 16, y + 18), f"{char}", fill=(255, 255, 255), font=cell_font)
        draw.text((x + 62, y + 18), code, fill=(0, 255, 65), font=cell_font)

    img.save(USB_FILES_DIR / "cipher_alphabet.png", format="PNG")


def generate_favorite_book_image() -> None:
    width, height = 720, 960
    img = Image.new("RGB", (width, height), (20, 26, 36))
    draw = ImageDraw.Draw(img)

    # Rich geometric cover features ensure ample ORB keypoints even for placeholder verification.
    draw.rectangle([(55, 75), (width - 55, height - 55)], fill=(235, 228, 206), outline=(215, 165, 55), width=8)
    draw.rectangle([(80, 100), (width - 80, height - 80)], fill=(24, 38, 62), outline=(215, 165, 55), width=4)

    # Checkerboard corner ornaments
    for corner_x, corner_y in [(98, 118), (width - 178, 118), (98, height - 178), (width - 178, height - 178)]:
        for r in range(4):
            for c in range(4):
                fill = (235, 200, 90) if (r + c) % 2 == 0 else (35, 55, 88)
                draw.rectangle(
                    [(corner_x + c * 20, corner_y + r * 20), (corner_x + (c + 1) * 20, corner_y + (r + 1) * 20)],
                    fill=fill,
                )

    # Central emblem
    cx, cy = width // 2, height // 2 + 20
    for radius, color in [(170, (215, 165, 55)), (140, (24, 38, 62)), (110, (190, 65, 55)), (75, (235, 228, 206))]:
        draw.ellipse([(cx - radius, cy - radius), (cx + radius, cy + radius)], fill=color)
    draw.polygon([(cx, cy - 95), (cx + 82, cy + 50), (cx - 82, cy + 50)], fill=(24, 38, 62), outline=(215, 165, 55))

    for y in (225, 255, 755, 785):
        draw.line([(160, y), (width - 160, y)], fill=(215, 165, 55), width=6)

    _draw_placeholder_banner(draw, width)
    img.save(FAVORITE_BOOK_PATH, format="JPEG", quality=94)


def generate_victim_evidence_image() -> None:
    width, height = 900, 700
    img = Image.new("RGB", (width, height), (14, 16, 18))
    draw = ImageDraw.Draw(img)

    draw.rectangle([(50, 70), (width - 50, height - 50)], fill=(26, 30, 34), outline=(90, 100, 110), width=4)
    # Silhouette portrait
    draw.ellipse([(370, 165), (530, 325)], fill=(65, 72, 78), outline=(130, 140, 148), width=3)
    draw.pieslice([(275, 340), (625, 620)], start=180, end=360, fill=(65, 72, 78), outline=(130, 140, 148), width=3)

    _draw_placeholder_banner(draw, width)
    img.save(USB_FILES_DIR / "EVIDENCE_01_VICTIM.jpg", format="JPEG", quality=92)


def generate_spectrogram_wav() -> None:
    sample_rate = SPECTROGRAM_SAMPLE_RATE
    duration = SPECTROGRAM_DURATION_SECONDS
    nperseg = 1024
    noverlap = 768
    hop = nperseg - noverlap

    freqs = np.fft.rfftfreq(nperseg, d=1.0 / sample_rate)
    band_mask = (freqs >= SPECTROGRAM_MIN_HZ) & (freqs <= SPECTROGRAM_MAX_HZ)
    band_indices = np.where(band_mask)[0]
    band_height = len(band_indices)

    total_samples = int(sample_rate * duration)
    num_frames = (total_samples - nperseg) // hop + 1

    # Render crisp text onto a canvas scaled strictly to the 1,000-3,500 Hz bin height.
    canvas_h = max(64, band_height * 2)
    margin_frames = max(12, num_frames // 8)
    text_frames = max(60, num_frames - 2 * margin_frames)
    canvas_w = text_frames

    text_img = Image.new("L", (canvas_w, canvas_h), 0)
    draw = ImageDraw.Draw(text_img)

    font_size = int(canvas_h * 0.72)
    font = _load_font(font_size)
    while font_size > 16:
        bbox = draw.textbbox((0, 0), SPECTROGRAM_TEXT, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        if tw <= canvas_w - 16 and th <= canvas_h - 10:
            break
        font_size -= 2
        font = _load_font(font_size)

    bbox = draw.textbbox((0, 0), SPECTROGRAM_TEXT, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = max(4, (canvas_w - tw) // 2 - bbox[0])
    ty = max(2, (canvas_h - th) // 2 - bbox[1])
    draw.text((tx, ty), SPECTROGRAM_TEXT, fill=255, font=font)

    resized = text_img.resize((text_frames, band_height), Image.Resampling.BILINEAR)
    # Flip vertically so row 0 (top of text) maps to 3,500 Hz rather than 1,000 Hz.
    bitmap = np.flipud(np.asarray(resized, dtype=np.float64) / 255.0)
    bitmap = np.where(bitmap > 0.25, bitmap, 0.0)

    spec_mag = np.zeros((len(freqs), num_frames), dtype=np.float64)
    spec_mag[band_indices, margin_frames : margin_frames + text_frames] = bitmap * 16.0

    # Add light broadband static outside the text band so it sounds like radio noise without washing out the text.
    rng = np.random.default_rng(2026)
    outside_mask = ~band_mask & (freqs > 200) & (freqs < 7500)
    spec_mag[outside_mask, :] += rng.uniform(0.05, 0.25, size=(np.sum(outside_mask), num_frames))

    # Griffin-Lim phase reconstruction sharpens spectrogram edges.
    phases = rng.uniform(0.0, 2.0 * np.pi, size=spec_mag.shape)
    stft_matrix = spec_mag * np.exp(1j * phases)
    for _ in range(12):
        _, audio = signal.istft(stft_matrix, fs=sample_rate, nperseg=nperseg, noverlap=noverlap, window="hann")
        _, _, re_stft = signal.stft(audio, fs=sample_rate, nperseg=nperseg, noverlap=noverlap, window="hann")
        cols = min(re_stft.shape[1], spec_mag.shape[1])
        stft_matrix = spec_mag[:, :cols] * np.exp(1j * np.angle(re_stft[:, :cols]))

    _, audio = signal.istft(stft_matrix, fs=sample_rate, nperseg=nperseg, noverlap=noverlap, window="hann")
    peak = float(np.max(np.abs(audio))) or 1.0
    pcm = np.int16(np.clip(audio / peak * 0.85, -1.0, 1.0) * 32767)

    out_path = USB_FILES_DIR / "signal_noise.wav"
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def generate_voice_memo_wav() -> None:
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if espeak:
        try:
            subprocess.run(
                [
                    espeak,
                    "-s",
                    "145",
                    "-p",
                    "40",
                    "-w",
                    str(VOICE_MEMO_PATH),
                    "The first number in the code is 6.",
                ],
                check=True,
                capture_output=True,
            )
            return
        except subprocess.SubprocessError:
            pass

    # Fallback clean vocal-range synthesized tone cadence + 6 distinct pulses.
    sr = 22050
    total_sec = 4.2
    t = np.linspace(0, total_sec, int(sr * total_sec), endpoint=False)
    audio = np.zeros_like(t)

    # Warm spoken-cadence formant chord for 1.6s, then 6 crisp countable pulses.
    intro_mask = t < 1.5
    env_intro = np.sin(np.pi * np.clip(t / 1.5, 0.0, 1.0)) ** 0.7
    audio[intro_mask] = env_intro[intro_mask] * (
        0.45 * np.sin(2 * np.pi * 440 * t[intro_mask])
        + 0.30 * np.sin(2 * np.pi * 880 * t[intro_mask])
        + 0.20 * np.sin(2 * np.pi * 1320 * t[intro_mask])
    )

    for idx in range(6):
        start = 1.7 + idx * 0.36
        stop = start + 0.18
        mask = (t >= start) & (t < stop)
        local_t = (t[mask] - start) / 0.18
        env = np.sin(np.pi * local_t)
        audio[mask] += env * (0.65 * np.sin(2 * np.pi * 660 * t[mask]) + 0.35 * np.sin(2 * np.pi * 1320 * t[mask]))

    peak = float(np.max(np.abs(audio))) or 1.0
    pcm = np.int16(np.clip(audio / peak * 0.85, -1.0, 1.0) * 32767)
    with wave.open(str(VOICE_MEMO_PATH), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def generate_hidden_filter_image() -> None:
    """Embed HIDDEN_IMAGE_TEXT using giant Voronoi chromatic camouflage + unbroken decoys."""
    width, height = 1200, 800
    rng = np.random.default_rng(42026)

    # Render bold centered 2-line hidden message mask and thicken for Voronoi fill.
    mask_img = Image.new("L", (width, height), 0)
    mask_draw = ImageDraw.Draw(mask_img)
    font = _load_font(160)
    mask_draw.multiline_text(
        (width // 2, height // 2),
        HIDDEN_IMAGE_TEXT,
        fill=255,
        font=font,
        align="center",
        anchor="mm",
        spacing=130,
    )
    mask_img = mask_img.filter(ImageFilter.MaxFilter(5))
    text_mask = np.asarray(mask_img) > 128

    # Shatter straight font contours into jittered Voronoi mosaic cells.
    step = 8
    jit = step * 0.40
    gy = np.arange(step // 2, height, step)
    gx = np.arange(step // 2, width, step)
    yy, xx = np.meshgrid(gy, gx, indexing="ij")
    pts_y = np.clip(yy + rng.uniform(-jit, jit, yy.shape), 0, height - 1)
    pts_x = np.clip(xx + rng.uniform(-jit, jit, xx.shape), 0, width - 1)
    n_gy, n_gx = yy.shape

    py, px = np.mgrid[0:height, 0:width]
    cy = np.clip(py // step, 0, n_gy - 1)
    cx = np.clip(px // step, 0, n_gx - 1)
    best_d2 = np.full((height, width), 1e9, dtype=np.float32)
    best_id = np.zeros((height, width), dtype=np.int32)
    for dy in (-1, 0, 1):
        ny = np.clip(cy + dy, 0, n_gy - 1)
        for dx in (-1, 0, 1):
            nx = np.clip(cx + dx, 0, n_gx - 1)
            d2 = (py - pts_y[ny, nx]) ** 2 + (px - pts_x[ny, nx]) ** 2
            better = d2 < best_d2
            best_d2 = np.where(better, d2, best_d2)
            best_id = np.where(better, ny * n_gx + nx, best_id)

    sy_i = np.clip(np.round(pts_y.ravel()).astype(int), 0, height - 1)
    sx_i = np.clip(np.round(pts_x.ravel()).astype(int), 0, width - 1)
    cell_is_text = text_mask[sy_i, sx_i]

    n_cells = n_gy * n_gx
    colors = np.zeros((n_cells, 3), dtype=np.float32)
    fam = rng.integers(0, 6, size=n_cells)
    lum = rng.uniform(100, 200, size=n_cells)

    for idx in range(n_cells):
        lum_val = lum[idx]
        if cell_is_text[idx]:
            shift = rng.uniform(96, 118)
            gb_diff = rng.uniform(-52, 52)
            r = lum_val - shift * 0.70
            g = lum_val + shift * 0.30 + gb_diff * 0.48
            b = lum_val + shift * 0.30 - gb_diff * 0.52
            colors[idx] = np.clip([r, g, b], 10, 250)
        else:
            f = fam[idx]
            # Keep R >= (G+B)/2 + 24 across all 6 vibrant background families.
            if f == 0:
                g = np.clip(lum_val + rng.uniform(32, 68), 85, 242)
                b = np.clip(lum_val - rng.uniform(68, 110), 15, 145)
                r = np.clip((g + b) * 0.5 + rng.uniform(24, 46), 70, 248)
            elif f == 1:
                b = np.clip(lum_val + rng.uniform(32, 68), 85, 242)
                g = np.clip(lum_val - rng.uniform(68, 110), 15, 145)
                r = np.clip((g + b) * 0.5 + rng.uniform(24, 46), 70, 248)
            elif f == 2:
                r = np.clip(lum_val + rng.uniform(42, 82), 95, 250)
                g = np.clip(lum_val - rng.uniform(20, 60), 28, 195)
                b = np.clip(lum_val - rng.uniform(20, 60), 28, 195)
            elif f == 3:
                r = np.clip(lum_val + rng.uniform(32, 66), 100, 250)
                g = np.clip(lum_val + rng.uniform(16, 48), 82, 242)
                b = np.clip(lum_val - rng.uniform(65, 115), 18, 148)
            elif f == 4:
                r = np.clip(lum_val + rng.uniform(32, 66), 100, 250)
                g = np.clip(lum_val - rng.uniform(55, 100), 22, 160)
                b = np.clip(lum_val + rng.uniform(12, 50), 78, 240)
            else:
                r = np.clip(lum_val + rng.uniform(24, 42), 75, 245)
                g = np.clip(lum_val + rng.uniform(-14, 14), 45, 210)
                b = np.clip(lum_val + rng.uniform(-14, 14), 45, 210)
            colors[idx] = [r, g, b]

    arr = colors[best_id]

    # Overlay crossing lines, circles, and rotated outlined glyphs across the whole image;
    # on text pixels swing only G-B so decoy contours cross the text without creating holes in (G+B)/2 - R.
    decoy_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    decoy_draw = ImageDraw.Draw(decoy_img)
    safe_palette = [
        (185, 232, 40, 255),
        (180, 44, 232, 255),
        (242, 192, 34, 255),
        (240, 44, 168, 255),
        (238, 86, 36, 255),
    ]
    for _ in range(135):
        c = safe_palette[int(rng.integers(0, len(safe_palette)))]
        x0, y0 = int(rng.integers(-30, width + 30)), int(rng.integers(-30, height + 30))
        if rng.random() < 0.45:
            rad = int(rng.integers(20, 72))
            decoy_draw.ellipse([x0 - rad, y0 - rad, x0 + rad, y0 + rad], outline=c, width=int(rng.integers(5, 10)))
        else:
            x1, y1 = x0 + int(rng.integers(-230, 230)), y0 + int(rng.integers(-180, 180))
            decoy_draw.line([(x0, y0), (x1, y1)], fill=c, width=int(rng.integers(5, 10)))

    decoy_chars = "ABCDEFGHJKLMNPQRSTUVWXYZÆØÅ0123456789"
    decoy_fonts = [_load_font(s) for s in (74, 100, 130)]
    for _ in range(110):
        ch = decoy_chars[int(rng.integers(0, len(decoy_chars)))]
        fnt = decoy_fonts[int(rng.integers(0, len(decoy_fonts)))]
        c = safe_palette[int(rng.integers(0, len(safe_palette)))]
        glyph = Image.new("RGBA", (190, 190), (0, 0, 0, 0))
        ImageDraw.Draw(glyph).text((95, 95), ch, fill=(0, 0, 0, 0), stroke_width=5, stroke_fill=c, font=fnt, anchor="mm")
        rot = glyph.rotate(float(rng.uniform(-45, 45)), resample=Image.Resampling.BILINEAR)
        px_pos = int(rng.integers(-55, width - 125))
        py_pos = int(rng.integers(-55, height - 125))
        decoy_img.alpha_composite(rot, (px_pos, py_pos))

    decoy_arr = np.asarray(decoy_img, dtype=np.float32)
    alpha = decoy_arr[:, :, 3:4] / 255.0
    is_text_px = cell_is_text[best_id]

    bg_alpha = np.where(is_text_px[:, :, None], 0.0, alpha)
    arr = arr * (1.0 - bg_alpha) + decoy_arr[:, :, :3] * bg_alpha

    tx_a = np.where(is_text_px, alpha[:, :, 0], 0.0)
    gb_swing = np.clip((decoy_arr[:, :, 1] - decoy_arr[:, :, 2]) * 0.42, -75.0, 75.0)
    mid_gb = (arr[:, :, 1] + arr[:, :, 2]) * 0.5
    new_g = np.clip(mid_gb + gb_swing, 70, 250)
    new_b = np.clip(mid_gb - gb_swing, 70, 250)
    arr[:, :, 1] = arr[:, :, 1] * (1.0 - tx_a) + new_g * tx_a
    arr[:, :, 2] = arr[:, :, 2] * (1.0 - tx_a) + new_b * tx_a

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    decoy_text_font = _load_font(78)
    ImageDraw.Draw(out).text(
        (width // 2, height // 2),
        HIDDEN_IMAGE_DECOY_TEXT,
        fill=(250, 218, 28),
        stroke_width=7,
        stroke_fill=(175, 16, 16),
        font=decoy_text_font,
        anchor="mm",
    )
    out.save(HIDDEN_IMAGE_PATH, format="PNG")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    USB_FILES_DIR.mkdir(parents=True, exist_ok=True)
    ensure_self_signed_cert()

    generate_dining_table_images()
    generate_murder_weapon_image()
    generate_cipher_alphabet_chart()
    generate_favorite_book_image()
    generate_victim_evidence_image()
    generate_spectrogram_wav()
    generate_qr_spectrogram()
    generate_qr_filter()
    generate_hidden_filter_image()
    generate_voice_memo_wav()

    print("Generated forensic escape-room assets in:", ASSETS_DIR)


if __name__ == "__main__":
    main()
