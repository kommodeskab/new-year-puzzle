---
name: forensic-escape-room
description: >-
  Guide for developing, customizing, testing, and operating the Forensic Laptop Escape-Room
  application. Use when modifying puzzles, swapping real media assets, tuning DSP/CV/timer
  constants, debugging USB/spectrogram/webcam features, or updating project docs.
---

# Forensic Escape-Room Agent Skill

## Purpose

Build, maintain, and operate an offline-first 3-player forensic escape-room experience (`new-year-puzzle`) that bridges physical clues hidden around an apartment with a retro forensic laptop terminal (`/`), hardware USB detection, a mobile LAN spectrogram scanner (`/spectrogram`), and live webcam book cover verification.

## Architecture & File Ownership

| Path | Responsibility |
| :--- | :--- |
| `src/config.py` | Single source of truth for timers, penalties, passcodes, Morse sequence, spectrogram parameters, Audio Lab slider targets/tolerances, ORB thresholds, and `USB_FILE_MANIFEST`. |
| `src/main.py` | FastAPI app and authoritative `GameState` machine: backend-enforced command gating, paused-until-first-input timer, `psutil` USB mount polling, `/api/verify-book`, and `/api/host/*` override endpoints. |
| `src/vision.py` | `BookVerifier`: CLAHE + OpenCV SIFT + RANSAC homography matching against `assets/book_reference.jpg` (auto-reloads when file `mtime` changes). |
| `src/certs.py` & `src/server.py` | LAN IP detection, self-signed TLS cert + `qr_spectrogram.png` + `qr_filter.png` auto-generation (`src/certs.py`), and dual HTTP (`:8000`) + HTTPS (`:8443`) Uvicorn runner (`src/server.py`). |
| `src/static/index.html`, `style.css`, `app.js`, `audio_lab.js` | CRT terminal UI, pulsing red countdown banner, Web Audio API SFX (`SoundFX`) and live DSP filter/distortion engine (`AudioLab`), `READ_USB` browser, webcam capture loop, victory/wipe overlays, and host hotkeys. |
| `src/static/spectrogram.html` & `filter.html` | Mobile waterfall spectrogram (`500 Hz – 4,500 Hz`) and mobile camera optical filter (`AWB`-invariant normalized red-deficit reveal for `assets/static_frame.png`). |
| `scripts/generate_assets.py` | Generates placeholder imagery, standard Morse chart, Griffin-Lim STFT `signal_noise.wav`, LAN QR code, fallback `voice_memo.wav`, and TLS certs. |
| `PLAN.md`, `PUZZLE_FLOW.md`, `README.md` | Full specification (`PLAN.md`), Mermaid clue-dependency map (`PUZZLE_FLOW.md`), and concise host/operator runbook (`README.md`). |
| `tests/test_app.py` | Automated pytest suite covering gating, stage transitions, penalties, ORB verification, host reset, and `signal_noise.wav` band energy. |

## How It Works & Critical Invariants

1. **Strict Backend Command Gating:** `GameState.available_commands()` and `/api/command` enforce unlocks on the backend (`TIME` -> `AUDIO` + `MAIL` -> `READ_USB`). Guessing locked commands early must return an error.
2. **Hidden `MORSE` Command:** `MORSE` unlocks only when `usb_detected` is `True`, and must **never** appear in `HELP`.
3. **Authoritative Paused-at-Start Timer:** `started` begins `False` (`40:00`) and flips to `True` on the first keypress (`/api/start`) or command (`/api/command`). Hitting `0` triggers `game_over = True` (`"ALL DATA PERMANENTLY WIPED."`).
4. **Clean `voice_memo.wav` + Live Web Audio Distortion:** `assets/voice_memo.wav` on disk must remain clean speech/audio. `AudioLab` applies playback speed, high-pass/low-pass filtering, and synthetic hum/hiss/crackle live in the browser until all 4 sliders match `AUDIO_LAB_CONFIG` tolerances.
5. **Spectrogram Frequency Orientation & Mobile Mic Flags:**
   * `generate_spectrogram_wav()` must flip the rendered text bitmap (`np.flipud`) so the top of `"Last digit: 4"` maps to `3,500 Hz` and the bottom maps to `1,000 Hz`.
   * `spectrogram.html` must request `{ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } }` so phones do not suppress static-band audio (live microphone only; do not add a direct-stream playback button).
   * `filter.html` uses live camera (`CAMERA` -> `CAPTURE`) with no file/photo upload fallback.
6. **Stage 3 Prompt Formatting:** When `OVERRIDE` accepts `6824`, render `Not so fast! Last security check: Hold my favorite book up to the camera.` **without** a leading `>>` prefix.
7. **SIFT + RANSAC Webcam Verification:** `BOOK_AUTO_VERIFY_ENABLED` is `True` using `BookVerifier` (SIFT + Lowe's ratio `0.72` + RANSAC homography + convex quad area check against clean `assets/book_reference.jpg`, requiring `BOOK_CONSECUTIVE_MATCHES = 2` consecutive frames). `Ctrl+Shift+O` remains available as instant host backup.
9. **Minimalist UI (No Explicit Clues or Meta Text):** Keep terminal responses, modal headers, spectrogram labels, QR card, and Morse chart free of explicit clue hints, flavor banners, or exposed host hotkeys (`Ctrl+Shift+*` remain hidden). Omit any status badge on `EVIDENCE_01_VICTIM.jpg`, and trigger `assets/jumpscare.mp3` once on first open of `EVIDENCE_01_VICTIM.jpg` and `murder_weapon.jpg`.

## Common Workflows

* **Tune difficulty or passcodes:** Edit `src/config.py` only, then update `PUZZLE_FLOW.md` / `PLAN.md` if codes or puzzle links changed.
* **Swap real photos/audio safely:** Replace files in `assets/` and `assets/usb_files/` directly. **Do not** run `uv run python scripts/generate_assets.py` once custom media is in place because it overwrites all assets. `certs/`, `assets/usb_files/qr_spectrogram.png`, and `assets/usb_files/qr_filter.png` regenerate automatically on every server startup for the current LAN IP (`assets/static_frame.png` stays constant).
* **Keep docs aligned:** Whenever changing commands, stages, or controls, update `PLAN.md`, `PUZZLE_FLOW.md`, and `README.md` together.

## Validation Steps

1. Run the automated test suite:
   ```bash
   uv run pytest -v
   ```
2. Verify dual-protocol server startup (`HTTP :8000` + `HTTPS :8443`) and `uvicorn src.main:app --host 0.0.0.0 --port 8000`.
3. Check `git status` to ensure `.venv/`, `certs/`, `__pycache__/`, and `.pytest_cache/` remain ignored.
4. **Always sync to the Windows mount after every change:**
   ```bash
   ./scripts/sync_to_windows.sh
   ```
