from pathlib import Path
from typing import TypedDict


class SliderSpec(TypedDict):
    min: float
    max: float
    step: float
    initial: float
    target: float
    tolerance: float


class UsbFileEntry(TypedDict, total=False):
    filename: str
    type: str
    url: str
    badge: str
    scare: bool


BASE_DIR: Path = Path(__file__).resolve().parent.parent
ASSETS_DIR: Path = BASE_DIR / "assets"
USB_FILES_DIR: Path = ASSETS_DIR / "usb_files"
STATIC_DIR: Path = Path(__file__).resolve().parent / "static"
CERTS_DIR: Path = BASE_DIR / "certs"

HTTP_HOST: str = "0.0.0.0"
HTTP_PORT: int = 8000
HTTPS_PORT: int = 8443
USE_HTTPS_FOR_QR: bool = True
QR_BASE_URL: str = "https://kommodeskab.github.io/new-year-puzzle"

GAME_DURATION_SECONDS: int = 40 * 60
WRONG_CODE_PENALTY_SECONDS: int = 120
HOST_ADD_TIME_SECONDS: int = 300

TIME_SOLUTION: str = "0214"
MAIL_CODE: str = "319"
OVERRIDE_CODE: str = "6824"

MORSE_SEQUENCE: str = "_ . _ .    _ _ _    _ _    . _ _ .    . . _    _    .    . _ ."

SPECTROGRAM_TEXT: str = "Fjerde ciffer: 4"
SPECTROGRAM_MIN_HZ: int = 1000
SPECTROGRAM_MAX_HZ: int = 3500
SPECTROGRAM_SAMPLE_RATE: int = 22050
SPECTROGRAM_DURATION_SECONDS: float = 7.0

VOICE_MEMO_PATH: Path = ASSETS_DIR / "voice_memo.wav"
JUMPSCARE_PATH: Path = ASSETS_DIR / "jumpscare.mp3"
MURDER_TIME_PATH: Path = ASSETS_DIR / "murder_time.jpg"
DINING_TABLE_01_PATH: Path = ASSETS_DIR / "dining_table_01.jpg"
FAVORITE_BOOK_PATH: Path = USB_FILES_DIR / "favorite_book.jpg"
BOOK_REFERENCE_PATH: Path = ASSETS_DIR / "book_reference.jpg"
FILTER_QR_PATH: Path = USB_FILES_DIR / "qr_filter.png"
HIDDEN_IMAGE_PATH: Path = ASSETS_DIR / "static_frame.png"
HIDDEN_IMAGE_TEXT: str = "Tredje\nciffer: 2"
HIDDEN_IMAGE_DECOY_TEXT: str = "I finder aldrig koden!"

AUDIO_LAB_CONFIG: dict[str, SliderSpec] = {
    "playbackRate": {
        "min": 0.50,
        "max": 1.80,
        "step": 0.01,
        "initial": 0.62,
        "target": 1.00,
        "tolerance": 0.06,
    },
    "lowPassHz": {
        "min": 300,
        "max": 8000,
        "step": 50,
        "initial": 650,
        "target": 3200,
        "tolerance": 450,
    },
    "highPassHz": {
        "min": 40,
        "max": 2500,
        "step": 20,
        "initial": 1800,
        "target": 260,
        "tolerance": 180,
    },
    "noiseGate": {
        "min": 0,
        "max": 100,
        "step": 1,
        "initial": 18,
        "target": 68,
        "tolerance": 8,
    },
}

BOOK_AUTO_VERIFY_ENABLED: bool = True
BOOK_SIFT_NFEATURES: int = 800
BOOK_LOWE_RATIO: float = 0.72
BOOK_MATCH_THRESHOLD: int = 16
BOOK_MIN_QUAD_AREA: float = 2000.0
BOOK_CONSECUTIVE_MATCHES: int = 2

USB_POLL_INTERVAL_MS: int = 500
WEBCAM_POLL_INTERVAL_MS: int = 750

USB_FILE_MANIFEST: list[UsbFileEntry] = [
    {
        "filename": "spisebord_02.jpg",
        "type": "image",
        "url": "/assets/usb_files/dining_table_02.jpg",
    },
    {
        "filename": "mordvåben.jpg",
        "type": "image",
        "url": "/assets/usb_files/murder_weapon.jpg",
        "scare": True,
    },
    {
        "filename": "morsekode.png",
        "type": "image",
        "url": "/assets/usb_files/cipher_alphabet.png",
    },
    {
        "filename": "signal_støj.wav",
        "type": "audio",
        "url": "/assets/usb_files/signal_noise.wav",
    },
    {
        "filename": "qr_spektrogram.png",
        "type": "image",
        "url": "/assets/usb_files/qr_spectrogram.png",
    },
    {
        "filename": "yndlingsbog.jpg",
        "type": "image",
        "url": "/assets/usb_files/favorite_book.jpg",
    },
    {
        "filename": "BEVIS_01_OFFER.jpg",
        "type": "image",
        "url": "/assets/usb_files/EVIDENCE_01_VICTIM.jpg",
        "scare": True,
    },
    {
        "filename": "qr_filter.png",
        "type": "image",
        "url": "/assets/usb_files/qr_filter.png",
    },
]
