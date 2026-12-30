# Forensic Laptop Escape-Room App

Local, offline-first forensic terminal escape-room web app for 3 players, pairing physical apartment clues with progressive terminal tools, USB hardware detection, a mobile spectrogram scanner, and webcam book verification.

## Setup & Launch

1. **Install dependencies:**
   ```bash
   uv sync
   ```
2. **Generate initial assets, spectrogram audio, QR code, and self-signed LAN TLS certs:**
   ```bash
   uv run python scripts/generate_assets.py
   ```
3. **Start the experience (full kiosk mode):**
   * **Windows:** double-click or run `run_game.bat`
   * **Linux:** run `./run_game.sh`

   Both scripts start the dual HTTP/HTTPS server (`http://localhost:8000` for the laptop kiosk + `https://<LAN_IP>:8443` for mobile `/spectrogram`) and open Chrome/Chromium/Edge in `--kiosk --app=http://localhost:8000`.

4. **Manual server start (without auto-kiosk):**
   ```bash
   # Dual HTTP (:8000) + HTTPS (:8443) for laptop + phone mic
   uv run python -m src.server

   # HTTP-only (:8000) — laptop kiosk only (mobile mic/camera require HTTPS :8443)
   uv run uvicorn src.main:app --host 0.0.0.0 --port 8000
   ```
5. **Developing in WSL and copying to Windows:**
   ```bash
   ./scripts/sync_to_windows.sh            # Copies project to C:\Users\<you>\new-year-puzzle
   ./scripts/sync_to_windows.sh --dry-run  # Preview without writing
   ./scripts/sync_to_windows.sh --no-assets # Sync code only, keeping custom Windows assets
   ```

## Pre-Game Host Checklist

* Disable OS USB AutoPlay so plugging in the USB stick does not open a desktop file explorer over the kiosk.
* Set laptop volume to ~80% so `voice_memo.wav` and `signal_noise.wav` are clearly audible.
* Connect the laptop and players' phone to the same Wi-Fi/hotspot (or allow mobile data when using GitHub Pages). By default, `QR_BASE_URL` in [src/config.py](src/config.py) points both QR codes to GitHub Pages (`https://kommodeskab.github.io/new-year-puzzle`) for trusted HTTPS with no browser warning; set `QR_BASE_URL = ""` to fall back to offline LAN HTTPS (`https://<LAN_IP>:8443`). `certs/`, `assets/usb_files/qr_spectrogram.png`, and `assets/usb_files/qr_filter.png` update automatically on every server start.
* Print `assets/static_frame.png` in color and place it at the computer (`static_frame.png` is static and never changes).
* Leave the terminal idle at `40:00`—the countdown starts automatically on the players' first keypress.

## Player Terminal Commands & Controls

| Command | Stage | Purpose |
| :--- | :--- | :--- |
| `HJÆLP` | All | Displays a formatted vertical list under `Tilgængelige kommandoer` (`MORSE` stays hidden). |
| `FOTO` | All | Opens `murder_time.jpg` (+ first-open jumpscare) showing time `02:14`; stays available throughout the game. |
| `TID` | Stage 0 | Enter time (`0214`) to unlock `LYD` and `MAIL` with amber unlock card and chime (removes `TID`). |
| `LYD` | Stage 1 | Opens DSP Audio Lab for `voice_memo.wav` (Digit #1: `6`). |
| `MAIL` | Stage 1 | Enter mailbox code (`319`) (`Du har (1) ny mail 📫:`) to view `dining_table_01.jpg`. |
| `LÆS_USB` | Stage 2 | Unlocks on physical USB mount with amber unlock card and chime; browses 8 evidence files. |
| `MORSE` | Stage 2 | Hidden command from knife handle tag; flashes screen white + beeps `COMPUTER` once per call. |
| `AFBRYD` | All / Stage 3 | Enter 4-digit code (`6824`); wrong guesses deduct 120s. Triggers SIFT webcam check (fallback `Ctrl+Shift+O`). |

* **Overlay Keys:** `Up`/`Down` navigate `READ_USB`, `Enter` opens selected file, `Q` or `Esc` closes the open file or active modal.
* **Mobile Companions:** `https://kommodeskab.github.io/new-year-puzzle/spectrogram.html` (`qr_spectrogram.png`) and `https://kommodeskab.github.io/new-year-puzzle/filter.html` (`qr_filter.png`) via GitHub Pages (`docs/`). Set `QR_BASE_URL = ""` in `src/config.py` for offline LAN HTTPS (`https://<LAN_IP>:8443`).

## Discreet Host Hotkeys

| Hotkey | Action |
| :--- | :--- |
| `Ctrl+Shift+O` | Immediately pass webcam book verification (victory). |
| `Ctrl+Shift+U` | Simulate USB stick insertion (unlocks `READ_USB` & `MORSE`). |
| `Ctrl+Shift+T` | Add `+5:00` (`300s`) to the countdown timer. |
| `Ctrl+Shift+X` | Full reset back to Stage 0 paused at `40:00`. |

## Customizing Assets, Constants & Testing

* **Tune timers, passcodes, and DSP/CV thresholds:** edit [src/config.py](src/config.py).
* **Swap real media:** replace placeholders in `assets/` (`voice_memo.wav` as a **clean** recording, `dining_table_01.jpg`) and `assets/usb_files/` (`dining_table_02.jpg`, `murder_weapon.jpg`, `favorite_book.jpg`, `EVIDENCE_01_VICTIM.jpg`, optional `cipher_alphabet.png`).
  * *Note:* `scripts/generate_assets.py` overwrites all asset files—back up custom photos before re-running it. You do **not** need to re-run it when switching Wi-Fi networks, because `certs/` and `qr_spectrogram.png` regenerate automatically on server startup.
* **Run tests:**
  ```bash
  uv run pytest -v
  ```

## Project Documentation

* [PLAN.md](PLAN.md) — Full technical specification, game state machine, and architecture plan.
* [PUZZLE_FLOW.md](PUZZLE_FLOW.md) — Color-coded Mermaid flowchart of clues, commands, props, and digits.
* [.agents/skills/forensic-escape-room/SKILL.md](.agents/skills/forensic-escape-room/SKILL.md) — Antigravity workspace skill for developing and maintaining this app.
