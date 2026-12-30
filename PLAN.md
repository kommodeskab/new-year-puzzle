# Project Specification & Plan: Forensic Laptop Escape-Room App

Build a local, offline-first forensic escape-room desktop web application for 3 players. The app starts as a barebones command-line interface and progressively unlocks audio DSP tools, image viewers, a USB-triggered file browser, a mobile companion spectrogram web app, and live webcam object verification.

See [PUZZLE_FLOW.md](PUZZLE_FLOW.md) for the color-coded Mermaid clue-dependency diagram and [README.md](README.md) for concise launch and operation instructions.

---

## Host Setup Checklist

**Physical Props & Notes**
- [ ] **Mailbox:** Put a note with code **`319`** and an **empty USB stick** inside the physical mailbox.
- [ ] **Kitchen cupboard (mug):** Hide the missing mug (from `dining_table_01.jpg`) in a cupboard with a note inside: **`Andet ciffer: 8`**.
- [ ] **Kitchen knife:** Attach a note/tag on the knife handle (matching `murder_weapon.jpg`) saying **`MORSE`**.
- [ ] **Computer:** Print **`assets/static_frame.png` in color** and place it at the computer (reveals `Tredje ciffer: 2` via `/filter`).
- [ ] **Favorite book:** Place the real physical book (matching `favorite_book.jpg` / `book_reference.jpg`) in the room for the final webcam check.

**Laptop & Room Prep**
- [ ] Connect the laptop and players' phones to the **same Wi-Fi** (or hotspot).
- [ ] **Unplug the USB stick**, turn **OFF OS USB AutoPlay**, set **volume to ~80%**, and verify the **webcam** has a clear view.
- [ ] Start the app on Windows (`.\run_game.bat` from `C:\Users\Andba\new-year-puzzle`); the countdown stays paused at `40:00` until the first keypress.
- [ ] Host shortcuts (emergency/testing): `Ctrl+Shift+U` (USB), `Ctrl+Shift+O` (pass webcam), `Ctrl+Shift+T` (+5 min), `Ctrl+Shift+X` (reset).

---

## 1. Tech Stack & Development Standards

* **Environment & Package Management:** Use `uv` (`pyproject.toml`, `uv add`, `uv run`) with Python 3.11+.
* **Backend:** FastAPI + Uvicorn serving HTTP on `0.0.0.0:8000` (clean kiosk without SSL warnings) and optional dual-protocol HTTPS on `0.0.0.0:8443` via `src/server.py` + `src/certs.py` so mobile browsers on the same Wi-Fi/hotspot can grant microphone permissions. Running `uv run uvicorn src.main:app --host 0.0.0.0 --port 8000` standalone must also work cleanly.
* **Frontend:** Vanilla HTML5, CSS3, and modular ES6 JavaScript (zero heavy frontend build frameworks required; served directly by FastAPI).
* **Hardware & Media Libraries:**
  * `psutil` for polling USB mass-storage mount points.
  * `opencv-python-headless` + `numpy` for webcam book cover verification (SIFT + RANSAC homography feature matching).
  * `scipy` + `numpy` + `qrcode[pil]` + `pillow` for generating the spectrogram `.wav` file, forensic placeholder images, and LAN QR code asset.
  * `cryptography` for generating self-signed LAN TLS certificates (`certs/cert.pem`, `certs/key.pem`, gitignored).
* **Code Style:** Use full Python type hints on all functions and endpoints. Keep comments minimal and only on non-obvious DSP/CV logic. Centralize all tunable constants (timers, penalties, passcodes, target slider values, file paths) in a single `src/config.py` file.

---

## 2. Visual Style, Audio Feedback & Kiosk Behavior

* **Theme:** Retro forensic terminal—pure black background (`#050505`), phosphor green text (`#00FF41`), monospace font (`"Fira Code", "Consolas", monospace`), subtle CSS scanline overlay, and crisp terminal borders.
* **Top Countdown Banner:** Fixed at the top of the screen at all times, pulsing red (`#FF1E1E`):
  ~~~text
  WIPING ALL DATA IN: 40:00
  TYPE "HELP" TO SEE AVAILABLE COMMANDS
  ~~~
* **Authoritative Timer & Failure Behavior:**
  * On startup (and after host reset), the countdown sits paused at `40:00` until the players' first keypress or command so the host can boot the laptop early.
  * The backend holds authoritative game state and remaining time across browser refreshes.
  * Reaching `00:00` transitions the UI to a dramatic `"ALL DATA PERMANENTLY WIPED."` failure screen and locks further commands.
* **Synthesized UI Sound Effects (Web Audio API):** Generate clean procedural audio cues in JS (no external SFX files needed): subtle keystroke ticks, command-accepted chime, harsh low buzzer + full-screen red flash on wrong code/penalty, failure alarm on wipe, and a dramatic police-dispatch confirmation tone upon final victory.
* **Window & Refresh Protection:**
  * Launch in fullscreen kiosk mode (`run_game.bat` for Windows, `run_game.sh` for Linux) starting Chrome/Chromium/Edge with `--kiosk --app=http://localhost:8000`.
  * Disable right-click context menus, intercept `F5`/`Ctrl+R` with a `beforeunload` warning during an active game, and trap focus back onto the terminal input line whenever no modal overlay is active.

---

## 3. Game State Machine & Puzzle Flow

Enforce command gating strictly on the backend/state manager (`GameState` in `src/main.py`) so locked commands cannot be executed early even if guessed.

### Stage 0: Barebone Terminal
* **Initial Screen:** Displays only the red countdown banner (paused at `40:00`) and prompt `>>`.
* **`HJÆLP`:** Displays a formatted terminal list titled `Tilgængelige kommandoer` containing only `AFBRYD`, `TID`, and `FOTO`.
* **`FOTO`:**
  * Opens `assets/murder_time.jpg` (plays `assets/jumpscare.mp3` + red screen flash the first time it is opened; closable with `Q`). The photo shows the murder time (`02:14`) in the lower-left corner and remains re-openable throughout the game.
* **`AFBRYD`:**
  * Prompts `Indtast kode: _ _ _ _`. Entering an incorrect 4-digit code flashes the timer red, plays a buzzer, and deducts `WRONG_CODE_PENALTY_SECONDS` (default: `120` seconds, configurable in `src/config.py`).
* **`TID`:**
  * Prompts `Det præcise tidspunkt jeg slog hende ihjel: _ _ _ _`.
  * **Solution (`0214`):** Found in the lower-left corner of `murder_time.jpg` (`FOTO`). Entering `0214` permanently removes `TID` from `HJÆLP` and unlocks `LYD` and `MAIL` (shown via an amber unlock card and unlock chime) while keeping `FOTO` available. Incorrect guesses do not deduct timer penalty.

### Stage 1: `AUDIO` and `MAIL`
* **`AUDIO` (Reveals Digit #1 = `6`):**
  * Expects a **clean** `assets/voice_memo.wav` file on disk so swapping in a real recording works automatically.
  * Opens an interactive audio player overlay using the Web Audio API (`playbackRate` slider, Low-Pass `BiquadFilterNode` slider, High-Pass `BiquadFilterNode` slider, and a Noise Gate/Gain slider), applying live speed distortion, filtering, and synthetic hum/hiss/crackle until tuned.
  * Displays a live **Signal Clarity %** meter based on how close the sliders are to the configured target values (`src/config.py`). When all sliders are within tolerance, bypass distortion and interference so the clean recording plays (*"The first number in the code is 6."*), displaying `[SIGNAL LOCKED]`.
  * Pressing `Q` (or `Esc`) closes the overlay and returns to the terminal.
* **`MAIL` (Leads to Digit #2):**
  * Prompts:
    ~~~text
    >> MAIL
    >> You have (1) new mail: _ _ _
    ~~~
  * **Solution (`MAIL_CODE`, default `319`):** Found on a paper note inside the apartment's physical mailbox alongside a USB stick.
  * Entering the 3-digit code opens `assets/dining_table_01.jpg` (a photo of a table with items including a distinctive mug). Pressing `Q` closes the image. `MAIL` remains unlocked and re-openable without re-entering the code.

### Stage 2: Hardware USB Detection & `READ_USB`
* **USB Detection Mechanic:**
  * No files need to be stored on the physical USB stick.
  * The FastAPI backend records `psutil.disk_partitions(all=False)` at startup (filtering Linux `/snap` mounts) and polls every 500 ms via `/api/usb-status`.
  * When a new mount point appears, `LÆS_USB` (`READ_USB`) unlocks in the command parser and appears in `HJÆLP`, announcing the unlock with an amber terminal unlock card and chime without closing whatever modal the players are currently viewing, remaining unlocked while connected.
* **`READ_USB` File Browser:**
  * Opens a terminal-style file list navigable with `Up`/`Down` arrow keys, `Enter` to open a file, and `Q` to close a file back to the list or exit the browser.
  * Displays eight locally stored files from `assets/usb_files/`:
    1. **`dining_table_02.jpg` (Digit #2 = `8`):** Same table photo as `dining_table_01.jpg`, except the distinctive mug is missing. Players find the physical mug in a kitchen cupboard containing a note: *"The second number in the code is 8."*
    2. **`murder_weapon.jpg`:** Photo of a knife with dry fake blood/paint and a **clearly visible physical tag attached to the handle** so players know to inspect the real knife in the kitchen. The real knife tag reveals the hidden command `MORSE`. Plays `assets/jumpscare.mp3` + red screen flash the first time it is opened.
    3. **`cipher_alphabet.png`:** Clean Standard Morse Code reference chart for decoding the `MORSE` output.
    4. **`signal_noise.wav` (Digit #4 = `4`):** Harsh static audio file with the text `"Last digit: 4"` embedded visually in its spectrogram between `1,000 Hz` and `3,500 Hz`. Loops continuously in the UI with a visual waveform so the phone can scan it over speakers.
    5. **`qr_spectrogram.png`:** QR code pointing to `https://kommodeskab.github.io/new-year-puzzle/spectrogram.html` (or offline LAN `https://<LOCAL_LAN_IP>:8443/spectrogram` when `QR_BASE_URL = ""`).
    6. **`favorite_book.jpg`:** Photo of a specific book with no accompanying text.
    7. **`EVIDENCE_01_VICTIM.jpg`:** Photo of the victim (plays `assets/jumpscare.mp3` + red screen flash the first time it is opened).
    8. **`qr_filter.png` (Digit #3 = `2`):** QR code pointing to `https://kommodeskab.github.io/new-year-puzzle/filter.html` (or offline LAN `https://<LOCAL_LAN_IP>:8443/filter` when `QR_BASE_URL = ""`).
* **Hidden `MORSE` Command & Computer Optical Filter (`/filter`):**
  * Unlocked once Stage 2 (`usb_detected`) is active, but **intentionally omitted from `HJÆLP`**. Typing `MORSE` does not print text to the terminal; instead it flashes the screen white and plays synchronized telegraph beeps once per command (short = dot, long = dash) for `_ . _ .    _ _ _    _ _    . _ _ .    . . _    _    .    . _ .`.
  * Decodes via standard Morse (`morsekode.png` / `cipher_alphabet.png`) to `COMPUTER`, leading players to the permanent color printout of `assets/static_frame.png` placed at the physical computer.
  * Scanning `qr_filter.png` from `READ_USB` opens `https://kommodeskab.github.io/new-year-puzzle/filter.html` (or offline LAN `https://<LOCAL_LAN_IP>:8443/filter` when `QR_BASE_URL = ""`), a mobile camera app that applies an AWB-invariant normalized red-deficit chromatic filter to any photo taken; photographing `static_frame.png` reveals *"The third number in the code is 2."*

### Stage 3: Final `OVERRIDE` & Webcam Verification
* Typing `OVERRIDE` and entering the complete 4-digit code (`6824`) keeps the countdown timer running, opens a live webcam preview window (closable with `Q`), and prints (without `>>` on the message line):
  ~~~text
  >> OVERRIDE
  >> Type code: 6 8 2 4
  Not so fast! Last security check: Hold my favorite book up to the camera.
  ~~~
* **Webcam Verification & Discreet Host Controls:**
  * The frontend captures a frame every 750 ms and posts it to `/api/verify-book`, where `BookVerifier` (`src/vision.py`) runs CLAHE + SIFT + RANSAC homography matching against `assets/book_reference.jpg` (requiring 2 consecutive positive frames to prevent transient glitches, while rejecting non-matching room scenes).
  * Discreet host keyboard shortcuts (backed by `/api/host/*` endpoints):
    * `Ctrl+Shift+O`: Immediately pass webcam verification.
    * `Ctrl+Shift+U`: Simulate USB insertion.
    * `Ctrl+Shift+T`: Add +5 minutes (`HOST_ADD_TIME_SECONDS = 300`).
    * `Ctrl+Shift+X`: Full game reset back to Stage 0 paused at `40:00`.
* **Victory State:**
  * Once verified, freeze the countdown timer immediately, switch the UI color palette from red/green to police-blue/emerald, play a confirmation fanfare, and display large centered text:
    ~~~text
    WIPE ABORTED. SENDING EVIDENCE TO HEADQUARTERS.
    ~~~

---

## 4. Technical Pitfalls, Safeguards & Asset Replacement

1. **Mobile Browser Microphone Permissions (`/spectrogram`):**
   * Mobile Chrome/Safari block `navigator.mediaDevices.getUserMedia` on non-`localhost` plain `HTTP` origins.
   * **Implementation:** Mobile companion pages are hosted over trusted HTTPS via GitHub Pages (`docs/spectrogram.html`, `docs/filter.html`, configured via `QR_BASE_URL = "https://kommodeskab.github.io/new-year-puzzle"` in `src/config.py`) so phones show no security warning. Setting `QR_BASE_URL = ""` falls back to `src/server.py` dual-protocol LAN HTTPS (`:8443`) with an auto-generated self-signed TLS cert (`src/certs.py`). Both routes support microphone/camera permissions (`/spectrogram` with `echoCancellation: false`, `noiseSuppression: false`, `autoGainControl: false`, and `/filter` with rear `CAMERA` -> `CAPTURE`).
2. **Spectrogram Audio Readability (`signal_noise.wav`):**
   * When generating `signal_noise.wav` via Griffin-Lim inverse STFT, render bold, high-contrast block text (`Last digit: 4`) strictly within `1,000 Hz – 3,500 Hz` and flip the bitmap vertically (`np.flipud`) so the top of the text maps to `3,500 Hz` and the bottom maps to `1,000 Hz`.
3. **Out-of-the-Box Asset Generator (`scripts/generate_assets.py`) & Swapping Real Media:**
   * Running `uv run python scripts/generate_assets.py` populates valid placeholder images (`dining_table_01.jpg`, `dining_table_02.jpg`, `murder_weapon.jpg`, `favorite_book.jpg`, `EVIDENCE_01_VICTIM.jpg`), the ready-to-use Morse chart (`cipher_alphabet.png`), `signal_noise.wav`, `qr_spectrogram.png`, `voice_memo.wav`, and `certs/`.
   * **Automatic Startup Refresh:** On every server startup (`src/main.py` lifespan), `ensure_self_signed_cert()`, `generate_qr_spectrogram()`, and `generate_qr_filter()` (`src/certs.py`) run automatically so `certs/`, `assets/usb_files/qr_spectrogram.png`, and `assets/usb_files/qr_filter.png` always match the host's current LAN IP without touching custom photos, `static_frame.png`, or audio.
   * **Important:** When replacing placeholders with real photos/audio in `assets/`, avoid re-running `generate_assets.py` blindly because it overwrites all media assets.
4. **OS AutoPlay Note:**
   * Startup console output reminds the host to turn off OS USB AutoPlay and set system volume to 80% before starting the session.
5. **Automated Test Suite:**
   * `tests/test_app.py` (`uv run pytest -v`) verifies paused Stage 0 state, strict command gating, `TIME` -> `AUDIO`/`MAIL` progression, `READ_USB` + hidden `MORSE`, `OVERRIDE` penalties, ORB `BookVerifier` matching + victory timer freeze, host reset, and `signal_noise.wav` STFT energy distribution.

---

## 5. Project Directory Structure

~~~text
new-year-puzzle/
├── .agents/
│   └── skills/
│       └── forensic-escape-room/
│           └── SKILL.md
├── PLAN.md
├── PUZZLE_FLOW.md
├── README.md
├── pyproject.toml
├── uv.lock
├── run_game.bat
├── run_game.sh
├── assets/
│   ├── book_reference.jpg
│   ├── jumpscare.mp3
│   ├── murder_time.jpg
│   ├── static_frame.png
│   ├── voice_memo.wav
│   ├── dining_table_01.jpg
│   └── usb_files/
│       ├── dining_table_02.jpg
│       ├── murder_weapon.jpg
│       ├── cipher_alphabet.png
│       ├── signal_noise.wav
│       ├── qr_spectrogram.png
│       ├── favorite_book.jpg
│       ├── EVIDENCE_01_VICTIM.jpg
│       └── qr_filter.png
├── certs/                  # Auto-generated, gitignored (cert.pem, key.pem)
├── scripts/
│   ├── generate_assets.py
│   └── sync_to_windows.sh
├── src/
│   ├── __init__.py
│   ├── certs.py
│   ├── config.py
│   ├── main.py
│   ├── server.py
│   ├── vision.py
│   └── static/
│       ├── index.html
│       ├── style.css
│       ├── app.js
│       ├── audio_lab.js
│       ├── filter.html
│       └── spectrogram.html
└── tests/
    └── test_app.py
~~~
