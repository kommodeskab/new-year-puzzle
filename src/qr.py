from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import qrcode

from src.config import FILTER_QR_PATH, QR_BASE_URL, USB_FILES_DIR


def load_monospace_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Load a bold monospace TrueType font with cross-platform fallback."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for path_str in candidates:
        path = Path(path_str)
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def get_spectrogram_qr_url() -> str:
    base = QR_BASE_URL.strip().rstrip("/")
    return f"{base}/spectrogram.html"


def get_filter_qr_url() -> str:
    base = QR_BASE_URL.strip().rstrip("/")
    return f"{base}/filter.html"


def _save_clean_qr_card(url: str, target_path: Path) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    qr = qrcode.QRCode(
        version=2,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=14,
        border=3,
    )
    qr.add_data(url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#00FF41", back_color="#050505").convert("RGB")

    pad = 48
    card_w = qr_img.width + pad * 2
    card_h = qr_img.height + pad * 2
    card = Image.new("RGB", (card_w, card_h), (5, 5, 5))
    draw = ImageDraw.Draw(card)
    draw.rectangle([(12, 12), (card_w - 12, card_h - 12)], outline=(0, 255, 65), width=3)
    card.paste(qr_img, (pad, pad))

    card.save(target_path, format="PNG")
    return target_path


def generate_qr_spectrogram(output_path: Path | None = None) -> Path:
    """Generate assets/usb_files/qr_spectrogram.png pointing to GitHub Pages."""
    target_path = output_path or (USB_FILES_DIR / "qr_spectrogram.png")
    return _save_clean_qr_card(get_spectrogram_qr_url(), target_path)


def generate_qr_filter(output_path: Path | None = None) -> Path:
    """Generate assets/usb_files/qr_filter.png pointing to GitHub Pages."""
    target_path = output_path or FILTER_QR_PATH
    return _save_clean_qr_card(get_filter_qr_url(), target_path)
