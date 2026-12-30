import datetime
import ipaddress
import socket
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from PIL import Image, ImageDraw, ImageFont
import qrcode

from src.config import (
    CERTS_DIR,
    FILTER_QR_PATH,
    HTTP_PORT,
    HTTPS_PORT,
    QR_BASE_URL,
    USB_FILES_DIR,
    USE_HTTPS_FOR_QR,
)


def get_local_lan_ip() -> str:
    """Detect the host machine's primary LAN IP address with a loopback fallback."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip: str = str(sock.getsockname()[0])
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    finally:
        sock.close()
    return "127.0.0.1"


def _cert_matches_ip(cert_path: Path, expected_ip: str) -> bool:
    try:
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        ips = {str(ip) for ip in san.get_values_for_type(x509.IPAddress)}
        now = datetime.datetime.now(datetime.timezone.utc)
        return expected_ip in ips and cert.not_valid_after_utc > now + datetime.timedelta(days=1)
    except Exception:
        return False


def ensure_self_signed_cert(cert_dir: Path = CERTS_DIR) -> tuple[Path, Path]:
    """Generate a self-signed TLS certificate for LAN HTTPS if missing or stale."""
    cert_dir.mkdir(parents=True, exist_ok=True)
    cert_path = cert_dir / "cert.pem"
    key_path = cert_dir / "key.pem"
    lan_ip = get_local_lan_ip()

    if cert_path.exists() and key_path.exists() and _cert_matches_ip(cert_path, lan_ip):
        return cert_path, key_path

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "forensic-escape-room.local"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Forensic Terminal"),
        ]
    )

    san_entries: list[x509.GeneralName] = [
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
    ]
    if lan_ip != "127.0.0.1":
        san_entries.append(x509.IPAddress(ipaddress.ip_address(lan_ip)))

    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
        .sign(private_key, hashes.SHA256())
    )

    key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path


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


def _build_lan_url(route: str) -> str:
    lan_ip = get_local_lan_ip()
    scheme = "https" if USE_HTTPS_FOR_QR else "http"
    port = HTTPS_PORT if USE_HTTPS_FOR_QR else HTTP_PORT
    return f"{scheme}://{lan_ip}:{port}{route}"


def get_spectrogram_qr_url() -> str:
    base = QR_BASE_URL.strip().rstrip("/")
    if base:
        return f"{base}/spectrogram.html"
    return _build_lan_url("/spectrogram")


def get_filter_qr_url() -> str:
    base = QR_BASE_URL.strip().rstrip("/")
    if base:
        return f"{base}/filter.html"
    return _build_lan_url("/filter")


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
    """Generate assets/usb_files/qr_spectrogram.png for the configured QR URL."""
    target_path = output_path or (USB_FILES_DIR / "qr_spectrogram.png")
    return _save_clean_qr_card(get_spectrogram_qr_url(), target_path)


def generate_qr_filter(output_path: Path | None = None) -> Path:
    """Generate assets/usb_files/qr_filter.png for the configured QR URL."""
    target_path = output_path or FILTER_QR_PATH
    return _save_clean_qr_card(get_filter_qr_url(), target_path)
