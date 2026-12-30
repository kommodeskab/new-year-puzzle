import base64
from contextlib import asynccontextmanager
from pathlib import Path
import sys
import time
from typing import Any, AsyncIterator, Awaitable, Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
import psutil
from pydantic import BaseModel

from src.certs import (
    ensure_self_signed_cert,
    generate_qr_filter,
    generate_qr_spectrogram,
    get_filter_qr_url,
    get_spectrogram_qr_url,
)
from src.config import (
    ASSETS_DIR,
    AUDIO_LAB_CONFIG,
    BOOK_AUTO_VERIFY_ENABLED,
    BOOK_CONSECUTIVE_MATCHES,
    BOOK_MATCH_THRESHOLD,
    GAME_DURATION_SECONDS,
    HOST_ADD_TIME_SECONDS,
    HTTP_PORT,
    HTTPS_PORT,
    MAIL_CODE,
    MORSE_SEQUENCE,
    OVERRIDE_CODE,
    STATIC_DIR,
    TIME_SOLUTION,
    USB_FILE_MANIFEST,
    USB_POLL_INTERVAL_MS,
    USE_HTTPS_FOR_QR,
    WEBCAM_POLL_INTERVAL_MS,
    WRONG_CODE_PENALTY_SECONDS,
)
from src.vision import BookVerifier


def _linux_sysfs_is_usb_or_removable(device: str) -> bool:
    if not device.startswith("/dev/"):
        return False
    name = Path(device).name
    candidates = [name]
    stripped_digits = name.rstrip("0123456789")
    if stripped_digits and stripped_digits != name:
        candidates.append(stripped_digits)
    if stripped_digits.endswith("p"):
        candidates.append(stripped_digits[:-1])

    for base in candidates:
        block_dir = Path("/sys/block") / base
        if not block_dir.exists():
            continue
        rem_file = block_dir / "removable"
        if rem_file.exists():
            try:
                if rem_file.read_text(encoding="utf-8").strip() == "1":
                    return True
            except OSError:
                pass
        try:
            if "/usb" in str(block_dir.resolve()).lower():
                return True
        except OSError:
            pass
    return False


def _is_removable_partition(part: Any) -> bool:
    if part.mountpoint.startswith("/snap") or not part.fstype:
        return False
    opts = {opt.strip().lower() for opt in (part.opts or "").split(",") if opt.strip()}
    if "cdrom" in opts or "remote" in opts:
        return False
    if sys.platform == "win32":
        return "removable" in opts
    if sys.platform.startswith("linux"):
        if part.mountpoint.startswith("/media/") or part.mountpoint.startswith("/run/media/"):
            return True
        return _linux_sysfs_is_usb_or_removable(part.device)
    if sys.platform == "darwin":
        return part.mountpoint.startswith("/Volumes/")
    return False


def _snapshot_partitions() -> tuple[set[str], set[str]]:
    removable: set[str] = set()
    fixed: set[str] = set()
    for part in psutil.disk_partitions(all=False):
        if part.mountpoint.startswith("/snap"):
            continue
        if _is_removable_partition(part):
            removable.add(part.mountpoint)
        else:
            fixed.add(part.mountpoint)
    return removable, fixed


class CommandRequest(BaseModel):
    command: str
    value: str | None = None


class VerifyBookRequest(BaseModel):
    image: str


class GameState:
    """Authoritative backend state machine and countdown timer."""

    def __init__(self) -> None:
        self.baseline_fixed_mounts: set[str] = set()
        self.reset()

    def reset(self) -> None:
        removable, fixed = _snapshot_partitions()
        self.baseline_fixed_mounts = fixed
        self.started: bool = False
        self.start_monotonic: float | None = None
        self.penalty_seconds: float = 0.0
        self.bonus_seconds: float = 0.0
        self.frozen_remaining: float | None = None
        self.time_solved: bool = False
        self.mail_solved: bool = False
        self.usb_simulated: bool = False
        self.usb_detected: bool = bool(removable)
        self.usb_ever_detected: bool = self.usb_detected
        self.override_code_accepted: bool = False
        self.book_match_streak: int = 0
        self.book_verified: bool = False
        self.victory: bool = False
        self.game_over: bool = False

    def start_timer(self) -> None:
        if not self.started and not self.victory and not self.game_over:
            self.started = True
            self.start_monotonic = time.monotonic()

    def remaining_seconds(self) -> float:
        if self.frozen_remaining is not None:
            return max(0.0, self.frozen_remaining)
        if not self.started or self.start_monotonic is None:
            return max(0.0, float(GAME_DURATION_SECONDS) + self.bonus_seconds - self.penalty_seconds)

        elapsed = time.monotonic() - self.start_monotonic
        remaining = float(GAME_DURATION_SECONDS) + self.bonus_seconds - self.penalty_seconds - elapsed
        if remaining <= 0.0 and not self.victory:
            self.game_over = True
            self.frozen_remaining = 0.0
            return 0.0
        return remaining

    def apply_penalty(self, seconds: float) -> float:
        self.penalty_seconds += seconds
        return self.remaining_seconds()

    def add_bonus_time(self, seconds: float) -> float:
        if self.victory or self.game_over:
            return self.remaining_seconds()
        self.bonus_seconds += seconds
        return self.remaining_seconds()

    def mark_victory(self) -> None:
        if not self.victory and not self.game_over:
            self.frozen_remaining = self.remaining_seconds()
            self.book_verified = True
            self.victory = True

    def available_commands(self) -> list[str]:
        cmds: list[str] = ["AFBRYD", "FOTO"]
        if not self.time_solved:
            cmds.append("TID")
        else:
            cmds.extend(["LYD", "MAIL"])
        if self.usb_detected:
            cmds.append("LÆS_USB")
        return cmds

    def _has_live_usb(self) -> bool:
        if self.usb_simulated:
            return True
        removable, fixed = _snapshot_partitions()
        return bool(removable) or bool(fixed - self.baseline_fixed_mounts)

    def check_usb(self) -> bool:
        was_detected = self.usb_detected
        now_detected = self._has_live_usb()
        self.usb_detected = now_detected
        if now_detected:
            self.usb_ever_detected = True
        return not was_detected and now_detected

    def to_dict(self) -> dict[str, Any]:
        return {
            "started": self.started,
            "remaining_seconds": int(round(self.remaining_seconds())),
            "time_solved": self.time_solved,
            "mail_solved": self.mail_solved,
            "usb_detected": self.usb_detected,
            "override_code_accepted": self.override_code_accepted,
            "book_verified": self.book_verified,
            "victory": self.victory,
            "game_over": self.game_over,
            "available_commands": self.available_commands(),
            "audio_lab": AUDIO_LAB_CONFIG,
            "usb_files": USB_FILE_MANIFEST,
            "usb_poll_interval_ms": USB_POLL_INTERVAL_MS,
            "webcam_poll_interval_ms": WEBCAM_POLL_INTERVAL_MS,
        }


game_state = GameState()
book_verifier = BookVerifier()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ensure_self_signed_cert()
    generate_qr_spectrogram()
    generate_qr_filter()
    spectrogram_url = get_spectrogram_qr_url()
    filter_url = get_filter_qr_url()
    print("\n" + "=" * 68)
    print("FORENSIC LAPTOP ESCAPE-ROOM SERVER ONLINE")
    print(f"  Laptop Kiosk URL : http://localhost:{HTTP_PORT}")
    print(f"  Spectrogram QR   : {spectrogram_url}")
    print(f"  Camera Filter QR : {filter_url}")
    print("  HOST REMINDER    : Turn OFF OS USB AutoPlay and set system volume to 80%!")
    print("  HOST HOTKEYS     : Ctrl+Shift+O (Pass Webcam) | Ctrl+Shift+U (Sim USB)")
    print("                     Ctrl+Shift+T (+5 Min)      | Ctrl+Shift+X (Reset)")
    print("=" * 68 + "\n")
    yield


app = FastAPI(title="Forensic Escape-Room Terminal", lifespan=lifespan)


@app.middleware("http")
async def disable_ui_cache(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    response = await call_next(request)
    path = request.url.path
    if path in {"/", "/spectrogram", "/filter"} or path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store, max-age=0"
    return response


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/spectrogram")
async def serve_spectrogram() -> FileResponse:
    return FileResponse(STATIC_DIR / "spectrogram.html")


@app.get("/filter")
async def serve_filter() -> FileResponse:
    return FileResponse(STATIC_DIR / "filter.html")


@app.get("/api/state")
async def get_state() -> dict[str, Any]:
    game_state.check_usb()
    return game_state.to_dict()


@app.post("/api/start")
async def start_game() -> dict[str, Any]:
    game_state.start_timer()
    return game_state.to_dict()


@app.get("/api/usb-status")
async def get_usb_status() -> dict[str, Any]:
    newly_detected = game_state.check_usb()
    return {
        "usb_detected": game_state.usb_detected,
        "newly_detected": newly_detected,
        "available_commands": game_state.available_commands(),
    }


@app.post("/api/command")
async def execute_command(payload: CommandRequest) -> dict[str, Any]:
    game_state.start_timer()
    game_state.check_usb()
    remaining = game_state.remaining_seconds()

    if game_state.game_over:
        return {
            "ok": False,
            "action": "none",
            "lines": ["ALLE DATA ER SLETTET."],
            "sfx": "error",
            "state": game_state.to_dict(),
        }

    if game_state.victory:
        return {
            "ok": True,
            "action": "none",
            "lines": ["SLETNING AFBRUDT."],
            "sfx": "accepted",
            "state": game_state.to_dict(),
        }

    cmd = payload.command.strip().upper()
    value = payload.value.strip() if payload.value is not None else None

    if cmd == "":
        return {"ok": True, "action": "none", "lines": [], "state": game_state.to_dict()}

    if cmd in {"HJÆLP", "HELP"}:
        cmds = game_state.available_commands()
        return {
            "ok": True,
            "action": "show_help",
            "help_title": "Tilgængelige kommandoer",
            "commands": cmds,
            "lines": ["Tilgængelige kommandoer", *[f"- {c}" for c in cmds]],
            "sfx": "accepted",
            "state": game_state.to_dict(),
        }

    if cmd in {"TID", "TIME"}:
        if game_state.time_solved:
            return {
                "ok": False,
                "action": "none",
                "lines": ["UKENDT KOMMANDO."],
                "sfx": "error",
                "state": game_state.to_dict(),
            }
        if value is None:
            return {
                "ok": True,
                "action": "prompt",
                "prompt_command": "TID",
                "prompt_label": "Det præcise tidspunkt jeg slog hende ihjel:",
                "slots": 4,
                "lines": [],
                "state": game_state.to_dict(),
            }
        normalized = value.replace(":", "").replace(" ", "")
        if normalized == TIME_SOLUTION:
            game_state.time_solved = True
            return {
                "ok": True,
                "action": "none",
                "lines": ["GODKENDT.", "NYE KOMMANDOER LÅST OP: LYD, MAIL"],
                "status_line": "GODKENDT.",
                "unlocked_commands": ["LYD", "MAIL"],
                "unlock_subtitle": "TIDSPUNKT GODKENDT",
                "sfx": "unlocked",
                "state": game_state.to_dict(),
            }
        return {
            "ok": False,
            "action": "none",
            "lines": ["FORKERT."],
            "sfx": "error",
            "state": game_state.to_dict(),
        }

    if cmd in {"FOTO", "PHOTO"}:
        return {
            "ok": True,
            "action": "open_image",
            "image_url": "/assets/murder_time.jpg",
            "title": "foto.jpg",
            "scare": True,
            "lines": [],
            "sfx": "accepted",
            "state": game_state.to_dict(),
        }

    if cmd in {"LYD", "AUDIO"}:
        if not game_state.time_solved:
            return {
                "ok": False,
                "action": "none",
                "lines": ["UKENDT KOMMANDO."],
                "sfx": "error",
                "state": game_state.to_dict(),
            }
        return {
            "ok": True,
            "action": "open_audio",
            "audio_url": "/assets/voice_memo.wav",
            "lines": [],
            "sfx": "accepted",
            "state": game_state.to_dict(),
        }

    if cmd == "MAIL":
        if not game_state.time_solved:
            return {
                "ok": False,
                "action": "none",
                "lines": ["UKENDT KOMMANDO."],
                "sfx": "error",
                "state": game_state.to_dict(),
            }
        if game_state.mail_solved:
            return {
                "ok": True,
                "action": "open_image",
                "image_url": "/assets/dining_table_01.jpg",
                "title": "spisebord_01.jpg",
                "lines": [],
                "sfx": "accepted",
                "state": game_state.to_dict(),
            }
        if value is None:
            return {
                "ok": True,
                "action": "prompt",
                "prompt_command": "MAIL",
                "prompt_label": "Du har (1) ny mail 📫:",
                "slots": 3,
                "lines": [],
                "state": game_state.to_dict(),
            }
        normalized = value.replace(" ", "")
        if normalized == MAIL_CODE:
            game_state.mail_solved = True
            return {
                "ok": True,
                "action": "open_image",
                "image_url": "/assets/dining_table_01.jpg",
                "title": "spisebord_01.jpg",
                "lines": [],
                "sfx": "accepted",
                "state": game_state.to_dict(),
            }
        return {
            "ok": False,
            "action": "none",
            "lines": ["FORKERT."],
            "sfx": "error",
            "state": game_state.to_dict(),
        }

    if cmd in {"LÆS_USB", "LAES_USB", "READ_USB"}:
        if not game_state.usb_detected:
            return {
                "ok": False,
                "action": "none",
                "lines": ["UKENDT KOMMANDO."],
                "sfx": "error",
                "state": game_state.to_dict(),
            }
        return {
            "ok": True,
            "action": "open_usb",
            "files": USB_FILE_MANIFEST,
            "lines": [],
            "sfx": "accepted",
            "state": game_state.to_dict(),
        }

    if cmd == "MORSE":
        if not (game_state.usb_detected or game_state.usb_ever_detected):
            return {
                "ok": False,
                "action": "none",
                "lines": ["UKENDT KOMMANDO."],
                "sfx": "error",
                "state": game_state.to_dict(),
            }
        return {
            "ok": True,
            "action": "play_morse",
            "morse_sequence": MORSE_SEQUENCE,
            "lines": [],
            "sfx": "none",
            "state": game_state.to_dict(),
        }

    if cmd in {"AFBRYD", "OVERRIDE"}:
        if value is None:
            return {
                "ok": True,
                "action": "open_override",
                "slots": 4,
                "lines": [],
                "sfx": "accepted",
                "state": game_state.to_dict(),
            }
        normalized = value.replace(" ", "")
        if normalized == OVERRIDE_CODE:
            game_state.override_code_accepted = True
            return {
                "ok": True,
                "action": "open_webcam",
                "webcam_prompt": "Ikke så hurtigt! Sidste sikkerhedstjek: Hold min yndlingsbog op foran kameraet.",
                "lines": [],
                "sfx": "accepted",
                "state": game_state.to_dict(),
            }
        game_state.apply_penalty(float(WRONG_CODE_PENALTY_SECONDS))
        return {
            "ok": False,
            "action": "none",
            "penalty": True,
            "lines": [f"UGYLDIG KODE (-{WRONG_CODE_PENALTY_SECONDS}s)"],
            "sfx": "penalty",
            "state": game_state.to_dict(),
        }

    return {
        "ok": False,
        "action": "none",
        "lines": ["UKENDT KOMMANDO."],
        "sfx": "error",
        "state": game_state.to_dict(),
    }


@app.post("/api/verify-book")
async def verify_book(payload: VerifyBookRequest) -> dict[str, Any]:
    if game_state.game_over:
        raise HTTPException(status_code=400, detail="Game already ended.")
    if not game_state.override_code_accepted:
        raise HTTPException(status_code=403, detail="Override code not yet accepted.")

    raw_image = payload.image
    if "," in raw_image:
        _, raw_image = raw_image.split(",", 1)

    try:
        image_bytes = base64.b64decode(raw_image)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid base64 image payload.") from exc

    if not BOOK_AUTO_VERIFY_ENABLED:
        return {
            "verified": False,
            "frame_matched": False,
            "streak": 0,
            "required_streak": BOOK_CONSECUTIVE_MATCHES,
            "good_matches": 0,
            "threshold": BOOK_MATCH_THRESHOLD,
            "confidence_pct": 0,
            "state": game_state.to_dict(),
        }

    result = book_verifier.verify_frame(image_bytes)
    frame_matched = bool(result["verified"])
    if frame_matched:
        game_state.book_match_streak += 1
        if game_state.book_match_streak >= BOOK_CONSECUTIVE_MATCHES:
            game_state.mark_victory()
    else:
        game_state.book_match_streak = 0

    return {
        **result,
        "verified": game_state.victory,
        "frame_matched": frame_matched,
        "streak": game_state.book_match_streak,
        "required_streak": BOOK_CONSECUTIVE_MATCHES,
        "state": game_state.to_dict(),
    }


@app.post("/api/host/override-book")
async def host_override_book() -> dict[str, Any]:
    game_state.start_timer()
    game_state.override_code_accepted = True
    game_state.mark_victory()
    return {"ok": True, "state": game_state.to_dict()}


@app.post("/api/host/simulate-usb")
async def host_simulate_usb() -> dict[str, Any]:
    game_state.usb_simulated = not game_state.usb_simulated
    game_state.check_usb()
    return {"ok": True, "state": game_state.to_dict()}


@app.post("/api/host/add-time")
async def host_add_time() -> dict[str, Any]:
    game_state.add_bonus_time(float(HOST_ADD_TIME_SECONDS))
    return {"ok": True, "state": game_state.to_dict()}


@app.post("/api/host/reset")
async def host_reset() -> dict[str, Any]:
    game_state.reset()
    return {"ok": True, "state": game_state.to_dict()}
