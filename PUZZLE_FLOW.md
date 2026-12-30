# Puzzle Flow & Clue Dependency Map

Visual map of how physical apartment props, laptop terminal commands, USB files, the mobile spectrogram companion, and the final webcam check connect to unlock the 4-digit override code (`6824`).

```mermaid
flowchart TD
    %% Color Legend Classes
    classDef prop fill:#2d1f0b,stroke:#ffb020,color:#ffe5b4,stroke-width:2px
    classDef cmd fill:#082410,stroke:#00ff41,color:#d6ffe0,stroke-width:2px
    classDef usb fill:#0b1e2e,stroke:#38bdf8,color:#dff3ff,stroke-width:2px
    classDef mobile fill:#241133,stroke:#c084fc,color:#f3e8ff,stroke-width:2px
    classDef digit fill:#332a04,stroke:#facc15,color:#fef08a,stroke-width:3px
    classDef victory fill:#04292b,stroke:#00ff9c,color:#ccffea,stroke-width:3px
    classDef danger fill:#2b0707,stroke:#ff1e1e,color:#ffd4d4,stroke-width:2px

    START(["Stage 0: Barebone Terminal (40:00 Paused Until First Keypress)"]):::cmd
    HELP0["HJÆLP lists: AFBRYD, TID, FOTO"]:::cmd
    TIMER_ZERO["Timer Hits 00:00 -> ALLE DATA ER PERMANENT SLETTET"]:::danger

    %% Stage 0 -> Stage 1
    CMD_FOTO["Command: FOTO -> murder_time.jpg (Jumpscare + 02:14 in corner)"]:::cmd
    CMD_TIME["Command: TID -> Enter 0214"]:::cmd

    START --> HELP0
    START -. "Wrong AFBRYD (-120s) or Time Runs Out" .-> TIMER_ZERO
    HELP0 --> CMD_FOTO
    HELP0 --> CMD_TIME
    CMD_FOTO -->|"Reveals 02:14"| CMD_TIME

    %% Stage 1: AUDIO & MAIL
    CMD_AUDIO["Command: AUDIO (Stage 1 Unlocked)"]:::cmd
    AUDIO_DSP["Audio DSP Lab: Tune Speed, Low-Pass, High-Pass, Noise Gate"]:::cmd
    DIGIT_1(["Digit #1 = 6"]):::digit

    CMD_TIME -->|"Unlocks AUDIO & MAIL (Removes TIME)"| CMD_AUDIO
    CMD_AUDIO --> AUDIO_DSP
    AUDIO_DSP -->|"Clean voice_memo.wav plays"| DIGIT_1

    PROP_MAILBOX["Physical Prop: Apartment Mailbox (Paper Note: 319 + USB Stick)"]:::prop
    CMD_MAIL["Command: MAIL -> Enter 319 (Stage 1 Unlocked)"]:::cmd
    IMG_TABLE1["File: dining_table_01.jpg (Table WITH Distinctive Mug)"]:::cmd

    CMD_TIME -->|"Unlocks AUDIO & MAIL"| CMD_MAIL
    PROP_MAILBOX -->|"Provides Mail Code 319"| CMD_MAIL
    CMD_MAIL --> IMG_TABLE1

    %% Stage 2: USB Detection & READ_USB
    USB_INSERT["Hardware Event: Insert Physical USB Stick (psutil Poll)"]:::prop
    CMD_USB["Command: READ_USB (Silently Unlocked in Stage 2)"]:::cmd

    PROP_MAILBOX -->|"Contains Physical USB Stick"| USB_INSERT
    USB_INSERT -->|"Unlocks READ_USB & Hidden MORSE"| CMD_USB

    %% 8 USB Files
    USB_TABLE2["USB File: dining_table_02.jpg (Table WITHOUT Mug)"]:::usb
    USB_KNIFE["USB File: murder_weapon.jpg (Handle Tag + First Open Jump Scare)"]:::usb
    USB_CIPHER["USB File: cipher_alphabet.png (Morse Reference Chart)"]:::usb
    USB_NOISE["USB File: signal_noise.wav (1000-3500 Hz Audio)"]:::usb
    USB_QR["USB File: qr_spectrogram.png (GitHub Pages QR Code)"]:::usb
    USB_BOOK["USB File: favorite_book.jpg (Target Cover Photo)"]:::usb
    USB_VICTIM["USB File: EVIDENCE_01_VICTIM.jpg (First Open Jump Scare)"]:::usb
    USB_FILTER_QR["USB File: qr_filter.png (GitHub Pages filter.html QR Code)"]:::usb

    CMD_USB --> USB_TABLE2
    CMD_USB --> USB_KNIFE
    CMD_USB --> USB_CIPHER
    CMD_USB --> USB_NOISE
    CMD_USB --> USB_QR
    CMD_USB --> USB_BOOK
    CMD_USB --> USB_VICTIM
    CMD_USB --> USB_FILTER_QR

    %% Digit #2: Mug
    PROP_MUG["Physical Prop: Kitchen Cupboard Mug (Note Inside)"]:::prop
    DIGIT_2(["Digit #2 = 8"]):::digit
    IMG_TABLE1 -->|"Spot Missing Mug"| PROP_MUG
    USB_TABLE2 -->|"Spot Missing Mug"| PROP_MUG
    PROP_MUG --> DIGIT_2

    %% Digit #3: Knife -> MORSE -> Computer Printout + Filter QR
    PROP_KNIFE["Physical Prop: Kitchen Knife Handle Tag (Reveals MORSE)"]:::prop
    CMD_MORSE["Hidden Command: MORSE (White Screen Flashes + Beeps)"]:::cmd
    PROP_COMPUTER["Physical Prop: Printed static_frame.png at Computer"]:::prop
    PHONE_FILTER["Mobile Web App: filter.html on GitHub Pages (Camera Optical Filter)"]:::mobile
    DIGIT_3(["Digit #3 = 2"]):::digit

    USB_KNIFE -->|"Prompts Inspection"| PROP_KNIFE
    PROP_KNIFE -->|"Reveals Command"| CMD_MORSE
    USB_INSERT -->|"Enables Command Parser"| CMD_MORSE
    CMD_MORSE -->|"Decode Using Chart -> COMPUTER"| PROP_COMPUTER
    USB_CIPHER -->|"Decodes to COMPUTER"| PROP_COMPUTER
    USB_FILTER_QR -->|"Phone Scans QR"| PHONE_FILTER
    PROP_COMPUTER -->|"Photographed Through filter.html"| PHONE_FILTER
    PHONE_FILTER -->|"Reveals 'The third number in the code is 2.'"| DIGIT_3

    %% Digit #4: Mobile Spectrogram
    PHONE_SPEC["Mobile Web App: spectrogram.html on GitHub Pages (Live Microphone)"]:::mobile
    DIGIT_4(["Digit #4 = 4"]):::digit

    USB_QR -->|"Phone Scans QR"| PHONE_SPEC
    USB_NOISE -->|"Plays Over Laptop Speakers"| PHONE_SPEC
    PHONE_SPEC -->|"Reveals 'Last digit: 4'"| DIGIT_4

    %% Stage 3: Final OVERRIDE & Webcam Check
    CMD_OVERRIDE["Command: OVERRIDE -> Enter 6824"]:::cmd
    PROP_BOOK["Physical Prop: Real Favorite Book in Apartment"]:::prop
    WEBCAM_CHECK["Stage 3 Webcam Check: SIFT + RANSAC vs book_reference.jpg (Host Fallback: Ctrl+Shift+O)"]:::cmd
    VICTORY(["VICTORY: WIPE ABORTED. SENDING EVIDENCE TO HEADQUARTERS."]):::victory

    DIGIT_1 --> CMD_OVERRIDE
    DIGIT_2 --> CMD_OVERRIDE
    DIGIT_3 --> CMD_OVERRIDE
    DIGIT_4 --> CMD_OVERRIDE
    CMD_OVERRIDE --> WEBCAM_CHECK
    USB_BOOK -->|"Reference Image"| WEBCAM_CHECK
    PROP_BOOK -->|"Held Up to Camera"| WEBCAM_CHECK
    WEBCAM_CHECK --> VICTORY
```

## Legend

| Color | Category | Examples |
| :--- | :--- | :--- |
| Amber | Physical Apartment Props | Stopped Clock (`02:14`), Mailbox (`319` + USB), Kitchen Mug (`8`), Knife Tag (`MORSE`), Computer (printed `static_frame.png`), Physical Book |
| Green | Laptop Terminal & Audio DSP | `HELP`, `TIME`, `AUDIO`, `MAIL`, `READ_USB`, `MORSE`, `OVERRIDE`, Webcam Check |
| Blue | USB Archive Files (`assets/usb_files/`) | `dining_table_02.jpg`, `murder_weapon.jpg`, `cipher_alphabet.png`, `signal_noise.wav`, `qr_spectrogram.png`, `favorite_book.jpg`, `EVIDENCE_01_VICTIM.jpg`, `qr_filter.png` |
| Purple | Mobile Companions (GitHub Pages) | `spectrogram.html` (Audio Waterfall) and `filter.html` (Optical Camera Filter) |
| Gold | Final Override Digits | `6` -> `8` -> `2` -> `4` (`6824`) |
