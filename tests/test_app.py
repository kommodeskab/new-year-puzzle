import base64
from pathlib import Path
import wave

import cv2
from fastapi.testclient import TestClient
import numpy as np
import pytest
from scipy import signal

from src.config import (
    BOOK_REFERENCE_PATH,
    DINING_TABLE_01_PATH,
    FAVORITE_BOOK_PATH,
    FILTER_QR_PATH,
    GAME_DURATION_SECONDS,
    HIDDEN_IMAGE_DECOY_TEXT,
    HIDDEN_IMAGE_PATH,
    HIDDEN_IMAGE_TEXT,
    JUMPSCARE_PATH,
    MURDER_TIME_PATH,
    USB_FILES_DIR,
    WRONG_CODE_PENALTY_SECONDS,
)
from src.main import app, game_state
from src.vision import BookVerifier
from PIL import Image, ImageDraw
from src.qr import get_filter_qr_url, get_spectrogram_qr_url, load_monospace_font


@pytest.fixture(autouse=True)
def reset_state() -> None:
    game_state.reset()


client = TestClient(app)


def test_initial_state_paused_and_help_restricted() -> None:
    state = client.get("/api/state").json()
    assert state["started"] is False
    assert state["remaining_seconds"] == GAME_DURATION_SECONDS
    assert state["available_commands"] == ["AFBRYD", "FOTO", "TID"]

    help_resp = client.post("/api/command", json={"command": "HJÆLP"}).json()
    assert help_resp["ok"] is True
    assert help_resp["action"] == "show_help"
    assert help_resp["help_title"] == "Tilgængelige kommandoer"
    assert help_resp["commands"] == ["AFBRYD", "FOTO", "TID"]
    assert help_resp["lines"][0] == "Tilgængelige kommandoer"
    joined = "\n".join(help_resp["lines"])
    assert "AFBRYD" in joined
    assert "TID" in joined
    assert "FOTO" in joined
    assert "LYD" not in joined
    assert "MAIL" not in joined
    assert "LÆS_USB" not in joined
    assert "MORSE" not in joined
    assert help_resp["state"]["started"] is True


def test_strict_command_gating_before_unlock() -> None:
    for locked_cmd in ["LYD", "AUDIO", "MAIL", "LÆS_USB", "READ_USB", "MORSE"]:
        resp = client.post("/api/command", json={"command": locked_cmd}).json()
        assert resp["ok"] is False
        assert resp["action"] == "none"


def test_time_puzzle_unlocks_audio_and_mail_and_removes_time() -> None:
    assert MURDER_TIME_PATH.exists()
    assert client.get("/assets/murder_time.jpg").status_code == 200

    foto_resp = client.post("/api/command", json={"command": "FOTO"}).json()
    assert foto_resp["ok"] is True
    assert foto_resp["action"] == "open_image"
    assert foto_resp["image_url"] == "/assets/murder_time.jpg"
    assert foto_resp["scare"] is True

    prompt_resp = client.post("/api/command", json={"command": "TID"}).json()
    assert prompt_resp["action"] == "prompt"
    assert prompt_resp["slots"] == 4

    wrong_resp = client.post("/api/command", json={"command": "TID", "value": "1111"}).json()
    assert wrong_resp["ok"] is False
    assert wrong_resp["state"]["time_solved"] is False
    assert wrong_resp["state"]["remaining_seconds"] >= GAME_DURATION_SECONDS - 2

    ok_resp = client.post("/api/command", json={"command": "TID", "value": "0214"}).json()
    assert ok_resp["ok"] is True
    assert ok_resp["status_line"] == "GODKENDT."
    assert ok_resp["unlocked_commands"] == ["LYD", "MAIL"]
    assert ok_resp["sfx"] == "unlocked"
    assert any("LYD" in line and "MAIL" in line for line in ok_resp["lines"])
    assert ok_resp["state"]["time_solved"] is True
    assert ok_resp["state"]["available_commands"] == ["AFBRYD", "FOTO", "LYD", "MAIL"]

    reused_resp = client.post("/api/command", json={"command": "TID"}).json()
    assert reused_resp["ok"] is False
    foto_still_works = client.post("/api/command", json={"command": "FOTO"}).json()
    assert foto_still_works["ok"] is True
    assert foto_still_works["action"] == "open_image"


def test_mail_and_audio_unlocked_in_stage_1() -> None:
    client.post("/api/command", json={"command": "TID", "value": "0214"})

    audio_resp = client.post("/api/command", json={"command": "LYD"}).json()
    assert audio_resp["ok"] is True
    assert audio_resp["action"] == "open_audio"

    mail_prompt = client.post("/api/command", json={"command": "MAIL"}).json()
    assert mail_prompt["action"] == "prompt"
    assert mail_prompt["slots"] == 3
    assert "📫" in mail_prompt["prompt_label"]

    wrong_mail = client.post("/api/command", json={"command": "MAIL", "value": "999"}).json()
    assert wrong_mail["ok"] is False

    ok_mail = client.post("/api/command", json={"command": "MAIL", "value": "319"}).json()
    assert ok_mail["ok"] is True
    assert ok_mail["action"] == "open_image"
    assert ok_mail["image_url"] == "/assets/dining_table_01.jpg"

    reopen_mail = client.post("/api/command", json={"command": "MAIL"}).json()
    assert reopen_mail["ok"] is True
    assert reopen_mail["action"] == "open_image"


def test_usb_unlocks_read_usb_and_hidden_morse() -> None:
    sim_resp = client.post("/api/host/simulate-usb").json()
    assert sim_resp["state"]["usb_detected"] is True
    assert "LÆS_USB" in sim_resp["state"]["available_commands"]
    assert "MORSE" not in sim_resp["state"]["available_commands"]

    usb_resp = client.post("/api/command", json={"command": "LÆS_USB"}).json()
    assert usb_resp["ok"] is True
    assert usb_resp["action"] == "open_usb"
    assert len(usb_resp["files"]) == 8
    filenames = [f["filename"] for f in usb_resp["files"]]
    assert "qr_filter.png" in filenames
    assert "static_frame.png" not in filenames
    victim_entry = next(f for f in usb_resp["files"] if f["filename"] == "BEVIS_01_OFFER.jpg")
    weapon_entry = next(f for f in usb_resp["files"] if f["filename"] == "mordvåben.jpg")
    assert "badge" not in victim_entry
    assert victim_entry.get("scare") is True
    assert weapon_entry.get("scare") is True

    morse_resp = client.post("/api/command", json={"command": "MORSE"}).json()
    assert morse_resp["ok"] is True
    assert morse_resp["action"] == "play_morse"
    assert morse_resp["lines"] == []
    expected_morse = "_ . _ .    _ _ _    _ _    . _ _ .    . . _    _    .    . _ ."
    assert morse_resp["morse_sequence"] == expected_morse
    morse_decode = {
        ". _": "A", "_ . . .": "B", "_ . _ .": "C", "_ . .": "D",
        ".": "E", ". . _ .": "F", "_ _ .": "G", ". . . .": "H",
        ". .": "I", ". _ _ _": "J", "_ . _": "K", ". _ . .": "L",
        "_ _": "M", "_ .": "N", "_ _ _": "O", ". _ _ .": "P",
        "_ _ . _": "Q", ". _ .": "R", ". . .": "S", "_": "T",
        ". . _": "U", ". . . _": "V", ". _ _": "W", "_ . . _": "X",
        "_ . _ _": "Y", "_ _ . .": "Z",
    }
    decoded = "".join(
        morse_decode[letter.strip()]
        for letter in morse_resp["morse_sequence"].split("    ")
    )
    assert decoded == "COMPUTER"


def test_usb_live_plug_unplug_and_startup_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace
    import src.main as main_mod

    monkeypatch.setattr(main_mod.sys, "platform", "win32")

    fixed_c = SimpleNamespace(device="C:\\", mountpoint="C:\\", fstype="NTFS", opts="rw,fixed")
    usb_e = SimpleNamespace(device="E:\\", mountpoint="E:\\", fstype="FAT32", opts="rw,removable")
    ext_hdd_f = SimpleNamespace(device="F:\\", mountpoint="F:\\", fstype="NTFS", opts="rw,fixed")

    # 1. USB already plugged in when the app starts -> LÆS_USB is available immediately.
    current_parts = [fixed_c, usb_e]
    monkeypatch.setattr(main_mod.psutil, "disk_partitions", lambda all=False: list(current_parts))
    game_state.reset()

    state = client.get("/api/state").json()
    assert state["usb_detected"] is True
    assert "LÆS_USB" in state["available_commands"]
    assert client.post("/api/command", json={"command": "LÆS_USB"}).json()["ok"] is True

    # 2. Removing the USB hides LÆS_USB and blocks execution, while keeping MORSE usable once seen.
    current_parts = [fixed_c]
    status = client.get("/api/usb-status").json()
    assert status["usb_detected"] is False
    assert status["newly_detected"] is False
    assert "LÆS_USB" not in status["available_commands"]
    unplugged_cmd = client.post("/api/command", json={"command": "LÆS_USB"}).json()
    assert unplugged_cmd["ok"] is False
    assert unplugged_cmd["lines"] == ["UKENDT KOMMANDO."]
    assert client.post("/api/command", json={"command": "MORSE"}).json()["ok"] is True

    # 3. Re-plugging the USB restores LÆS_USB and flags newly_detected.
    current_parts = [fixed_c, usb_e]
    replug_status = client.get("/api/usb-status").json()
    assert replug_status["usb_detected"] is True
    assert replug_status["newly_detected"] is True
    assert "LÆS_USB" in replug_status["available_commands"]
    assert client.post("/api/command", json={"command": "LÆS_USB"}).json()["ok"] is True

    # 4. External HDD reporting 'fixed' after startup is detected while mounted and cleared on removal.
    current_parts = [fixed_c]
    game_state.reset()
    assert client.get("/api/state").json()["usb_detected"] is False

    current_parts = [fixed_c, ext_hdd_f]
    ext_in = client.get("/api/usb-status").json()
    assert ext_in["usb_detected"] is True
    assert ext_in["newly_detected"] is True
    assert "LÆS_USB" in ext_in["available_commands"]

    current_parts = [fixed_c]
    ext_out = client.get("/api/usb-status").json()
    assert ext_out["usb_detected"] is False
    assert "LÆS_USB" not in ext_out["available_commands"]

    # 5. Host simulate-usb hotkey toggles simulated USB on and off.
    sim_on = client.post("/api/host/simulate-usb").json()
    assert sim_on["state"]["usb_detected"] is True
    assert "LÆS_USB" in sim_on["state"]["available_commands"]
    sim_off = client.post("/api/host/simulate-usb").json()
    assert sim_off["state"]["usb_detected"] is False
    assert "LÆS_USB" not in sim_off["state"]["available_commands"]


def test_override_penalty_and_stage3_book_verification() -> None:
    open_override = client.post("/api/command", json={"command": "AFBRYD"}).json()
    assert open_override["ok"] is True
    assert open_override["action"] == "open_override"

    wrong_override = client.post("/api/command", json={"command": "AFBRYD", "value": "0000"}).json()
    assert wrong_override["ok"] is False
    assert wrong_override["penalty"] is True
    assert wrong_override["state"]["remaining_seconds"] <= GAME_DURATION_SECONDS - WRONG_CODE_PENALTY_SECONDS

    ok_override = client.post("/api/command", json={"command": "AFBRYD", "value": "6824"}).json()
    assert ok_override["ok"] is True
    assert ok_override["action"] == "open_webcam"
    assert (
        ok_override["webcam_prompt"]
        == "Ikke så hurtigt! Sidste sikkerhedstjek: Hold min yndlingsbog op foran kameraet."
    )
    assert ok_override["lines"] == []
    assert ok_override["state"]["victory"] is False

    # Negative frames must fail and keep streak at 0.
    blank_img = np.zeros((480, 640, 3), dtype=np.uint8)
    _, blank_jpg = cv2.imencode(".jpg", blank_img)
    blank_b64 = base64.b64encode(blank_jpg.tobytes()).decode("ascii")
    table_b64 = base64.b64encode(DINING_TABLE_01_PATH.read_bytes()).decode("ascii")
    for neg_b64 in (blank_b64, table_b64):
        fail_verify = client.post("/api/verify-book", json={"image": f"data:image/jpeg;base64,{neg_b64}"}).json()
        assert fail_verify["verified"] is False
        assert fail_verify["streak"] == 0
        assert fail_verify["state"]["victory"] is False

    # First positive frame increments streak to 1 without triggering victory yet.
    ref_bytes = FAVORITE_BOOK_PATH.read_bytes()
    ref_b64 = base64.b64encode(ref_bytes).decode("ascii")
    first_pos = client.post("/api/verify-book", json={"image": f"data:image/jpeg;base64,{ref_b64}"}).json()
    assert first_pos["frame_matched"] is True
    assert first_pos["streak"] == 1
    assert first_pos["verified"] is False
    assert first_pos["state"]["victory"] is False

    # Intervening negative frame resets streak back to 0.
    reset_neg = client.post("/api/verify-book", json={"image": f"data:image/jpeg;base64,{blank_b64}"}).json()
    assert reset_neg["streak"] == 0
    assert reset_neg["verified"] is False

    # Two consecutive positive frames confirm victory and freeze timer.
    assert client.post("/api/verify-book", json={"image": f"data:image/jpeg;base64,{ref_b64}"}).json()["streak"] == 1
    second_pos = client.post("/api/verify-book", json={"image": f"data:image/jpeg;base64,{ref_b64}"}).json()
    assert second_pos["verified"] is True
    assert second_pos["streak"] == 2
    assert second_pos["state"]["victory"] is True
    assert second_pos["state"]["book_verified"] is True

    # Reset and verify manual host override (Ctrl+Shift+O) still passes immediately.
    client.post("/api/host/reset")
    pass_verify = client.post("/api/host/override-book").json()
    assert pass_verify["ok"] is True
    assert pass_verify["state"]["victory"] is True
    assert pass_verify["state"]["book_verified"] is True


def test_book_verifier_sift_positives_and_negatives() -> None:
    assert BOOK_REFERENCE_PATH.exists()
    verifier = BookVerifier()

    # Positive 1: separate real photo of the same book (favorite_book.jpg).
    assert verifier.verify_frame(FAVORITE_BOOK_PATH.read_bytes())["verified"] is True

    # Positive 2: dim, blurred, downscaled book pasted onto dining table background.
    ref_img = cv2.imread(str(BOOK_REFERENCE_PATH))
    table_img = cv2.imread(str(DINING_TABLE_01_PATH))
    assert ref_img is not None and table_img is not None
    small_book = cv2.resize(
        cv2.GaussianBlur((ref_img.astype(np.float32) * 0.45).astype(np.uint8), (9, 9), 2.5),
        (180, 240),
    )
    scene = cv2.resize(table_img, (640, 480))
    scene[120:360, 230:410] = small_book
    ok, scene_jpg = cv2.imencode(".jpg", scene)
    assert ok
    assert verifier.verify_frame(scene_jpg.tobytes())["verified"] is True

    # Negatives: non-book apartment photos must all fail.
    for neg_path in (
        DINING_TABLE_01_PATH,
        USB_FILES_DIR / "murder_weapon.jpg",
        USB_FILES_DIR / "EVIDENCE_01_VICTIM.jpg",
    ):
        assert verifier.verify_frame(Path(neg_path).read_bytes())["verified"] is False


def test_host_reset_and_spectrogram_band_energy() -> None:
    client.post("/api/command", json={"command": "TIME", "value": "0214"})
    client.post("/api/host/simulate-usb")
    reset_resp = client.post("/api/host/reset").json()
    assert reset_resp["state"]["started"] is False
    assert reset_resp["state"]["time_solved"] is False
    assert reset_resp["state"]["usb_detected"] is False
    assert reset_resp["state"]["remaining_seconds"] == GAME_DURATION_SECONDS

    wav_path = USB_FILES_DIR / "signal_noise.wav"
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64)

    freqs, _, zxx = signal.stft(pcm, fs=sr, nperseg=1024, noverlap=768)
    mag = np.abs(zxx)
    in_band = mag[(freqs >= 1000) & (freqs <= 3500), :].mean()
    out_band = mag[(freqs < 900) | (freqs > 3600), :].mean()
    assert in_band > out_band * 3.0


def test_filter_route_and_hidden_image_decoding() -> None:
    assert (Path(__file__).resolve().parent.parent / "docs" / "filter.html").exists()
    assert FILTER_QR_PATH.exists()
    assert HIDDEN_IMAGE_PATH.exists()

    bgr = cv2.imread(str(HIDDEN_IMAGE_PATH), cv2.IMREAD_COLOR)
    assert bgr is not None
    h, w, _ = bgr.shape

    rgb = bgr[:, :, ::-1].astype(np.float32)
    c = 1.0 - rgb[:, :, 0] / 255.0
    m = 1.0 - rgb[:, :, 1] / 255.0
    y = 1.0 - rgb[:, :, 2] / 255.0
    r_ref = np.clip(1.0 - (0.85 * c + 0.14 * m + 0.04 * y), 0.05, 1.0)
    g_ref = np.clip(1.0 - (0.18 * c + 0.82 * m + 0.08 * y), 0.05, 1.0)
    b_ref = np.clip(1.0 - (0.06 * c + 0.28 * m + 0.85 * y), 0.05, 1.0)
    printed_bgr = np.stack([b_ref, g_ref, r_ref], axis=-1) * 235.0

    mask_img = Image.new("L", (w, h), 0)
    mask_draw = ImageDraw.Draw(mask_img)
    mask_draw.multiline_text(
        (w // 2, h // 2),
        HIDDEN_IMAGE_TEXT,
        fill=255,
        font=load_monospace_font(160),
        align="center",
        anchor="mm",
        spacing=130,
    )
    text_mask = cv2.erode(np.asarray(mask_img), np.ones((7, 7), np.uint8)) > 128
    bg_mask = cv2.dilate(np.asarray(mask_img), np.ones((21, 21), np.uint8)) == 0

    decoy_img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(decoy_img).text(
        (w // 2, h // 2),
        HIDDEN_IMAGE_DECOY_TEXT,
        fill=255,
        stroke_width=6,
        stroke_fill=255,
        font=load_monospace_font(78),
        anchor="mm",
    )
    decoy_mask = np.asarray(decoy_img) > 128

    scenarios = [
        # (glare, (B_awb, G_awb, R_awb))
        (28.0, (0.88, 0.96, 1.12)),  # warm indoor glare
        (10.0, (1.10, 1.00, 0.88)),  # cool daylight
    ]
    for glare, awb in scenarios:
        blurred = cv2.GaussianBlur(printed_bgr, (7, 7), 1.6)
        grad = np.linspace(0.60, 1.0, w, dtype=np.float32)[None, :, None]
        lit = blurred * grad + glare
        lit[:, :, 0] *= awb[0]
        lit[:, :, 1] *= awb[1]
        lit[:, :, 2] *= awb[2]
        lit = np.clip(lit, 0, 255).astype(np.uint8)
        ok, encoded = cv2.imencode(".jpg", lit, [cv2.IMWRITE_JPEG_QUALITY, 55])
        assert ok
        photo = cv2.imdecode(encoded, cv2.IMREAD_COLOR).astype(np.float32)

        b, g, r = photo[:, :, 0], photo[:, :, 1], photo[:, :, 2]
        denom = np.maximum(np.maximum(r, g), np.maximum(b, 35.0))
        scores = ((g + b) * 0.5 - r) / denom
        sm = cv2.blur(scores, (5, 5))
        sample = sm[::4, ::4].ravel()
        med = float(np.median(sample))
        p98 = float(np.percentile(sample, 98))
        low = max(0.02, med + 0.04)
        high = max(low + 0.08, min(0.24, p98 * 0.90))
        filtered = np.clip((sm - low) / (high - low), 0.0, 1.0)

        assert float(filtered[text_mask].mean()) > 0.75
        assert float(filtered[bg_mask].mean()) < 0.05
        assert float(filtered[decoy_mask].mean()) < 0.02

    assert JUMPSCARE_PATH.exists()
    assert client.get("/assets/jumpscare.mp3").status_code == 200


def test_github_pages_docs_and_qr_urls() -> None:
    expected_spec = "https://kommodeskab.github.io/new-year-puzzle/spectrogram.html"
    expected_filter = "https://kommodeskab.github.io/new-year-puzzle/filter.html"
    assert get_spectrogram_qr_url() == expected_spec
    assert get_filter_qr_url() == expected_filter

    repo_root = Path(__file__).resolve().parent.parent
    docs_dir = repo_root / "docs"
    static_dir = repo_root / "src" / "static"
    assert (docs_dir / ".nojekyll").exists()
    assert "<title>SPEKTROGRAM</title>" in (docs_dir / "spectrogram.html").read_text(encoding="utf-8")
    assert "<title>FILTER</title>" in (docs_dir / "filter.html").read_text(encoding="utf-8")
    assert not (static_dir / "spectrogram.html").exists()
    assert not (static_dir / "filter.html").exists()

    detector = cv2.QRCodeDetector()
    for qr_path, expected_url in (
        (USB_FILES_DIR / "qr_spectrogram.png", expected_spec),
        (FILTER_QR_PATH, expected_filter),
    ):
        img = cv2.imread(str(qr_path))
        assert img is not None
        # Convert phosphor-green-on-black card to dark-on-light for OpenCV's decoder.
        inverted = 255 - ((img[:, :, 1] > 128).astype(np.uint8) * 255)
        decoded, _, _ = detector.detectAndDecode(inverted)
        assert decoded == expected_url
