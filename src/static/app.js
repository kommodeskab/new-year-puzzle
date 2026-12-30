import { AudioLab, SoundFX } from "/static/audio_lab.js";

const sfx = new SoundFX();

const els = {
  timerDisplay: document.getElementById("timer-display"),
  bannerSubtitle: document.getElementById("banner-subtitle"),
  penaltyFlash: document.getElementById("penalty-flash"),
  morseFlash: document.getElementById("morse-flash"),
  terminalLog: document.getElementById("terminal-log"),
  terminalContainer: document.getElementById("terminal-container"),
  promptRow: document.getElementById("prompt-row"),
  promptLabel: document.getElementById("prompt-label"),
  terminalInput: document.getElementById("terminal-input"),
  slotDisplay: document.getElementById("slot-display"),

  audioModal: document.getElementById("audio-modal"),
  clarityPct: document.getElementById("clarity-pct"),
  signalLockBadge: document.getElementById("signal-lock-badge"),
  clarityBarFill: document.getElementById("clarity-bar-fill"),
  audioScope: document.getElementById("audio-scope"),

  imageModal: document.getElementById("image-modal"),
  imageModalTitle: document.getElementById("image-modal-title"),
  imageStatusBadge: document.getElementById("image-status-badge"),
  imageViewerImg: document.getElementById("image-viewer-img"),

  usbModal: document.getElementById("usb-modal"),
  usbListView: document.getElementById("usb-list-view"),
  usbFileView: document.getElementById("usb-file-view"),
  usbOpenFilename: document.getElementById("usb-open-filename"),
  usbOpenBadge: document.getElementById("usb-open-badge"),
  usbPreviewImg: document.getElementById("usb-preview-img"),
  usbAudioPlayer: document.getElementById("usb-audio-player"),
  usbAudioCanvas: document.getElementById("usb-audio-canvas"),
  usbAudioElement: document.getElementById("usb-audio-element"),

  overrideModal: document.getElementById("override-modal"),
  overrideTimerDisplay: document.getElementById("override-timer-display"),
  overrideInput: document.getElementById("override-input"),
  overrideError: document.getElementById("override-error"),

  webcamModal: document.getElementById("webcam-modal"),
  webcamPrompt: document.getElementById("webcam-prompt"),
  webcamVideo: document.getElementById("webcam-video"),
  webcamCapture: document.getElementById("webcam-capture"),
  webcamStatus: document.getElementById("webcam-status"),

  victoryOverlay: document.getElementById("victory-overlay"),
  gameoverOverlay: document.getElementById("gameover-overlay"),
};

let appState = null;
let audioLab = null;
let activeModal = null; // null | "audio" | "image" | "usb" | "webcam"
let activePrompt = null; // null | { command, label, slots }
let usbFiles = [];
let usbIndex = 0;
let usbViewingFile = false;
let webcamStream = null;
let webcamTimerId = null;
let usbAudioAnimId = null;
let lastSyncRemaining = 2400;
let lastSyncAtMs = performance.now();
const triggeredScares = new Set();
let morseRunId = 0;

function formatMMSS(totalSeconds) {
  const clamped = Math.max(0, Math.floor(totalSeconds));
  const mins = String(Math.floor(clamped / 60)).padStart(2, "0");
  const secs = String(clamped % 60).padStart(2, "0");
  return `${mins}:${secs}`;
}

function appendLog(text, variant = "", withPrefix = true) {
  const line = document.createElement("div");
  line.className = `log-line ${variant}`.trim();
  line.textContent = withPrefix ? `>> ${text}` : text;
  els.terminalLog.appendChild(line);
  els.terminalContainer.scrollTop = els.terminalContainer.scrollHeight;
}

function triggerPenaltyFlash() {
  els.penaltyFlash.classList.remove("active");
  void els.penaltyFlash.offsetWidth;
  els.penaltyFlash.classList.add("active");
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function stopMorseSignal() {
  morseRunId += 1;
  sfx.stopMorseBeep();
  els.morseFlash?.classList.remove("on");
}

async function playMorseSignal(sequence) {
  stopMorseSignal();
  const runId = morseRunId;
  const DOT_MS = 180;
  const DASH_MS = 540;
  const SYMBOL_GAP_MS = 220;
  const LETTER_GAP_MS = 900;

  const letters = String(sequence || "")
    .trim()
    .split(/\s{2,}/)
    .filter(Boolean);

  for (let li = 0; li < letters.length; li += 1) {
    if (runId !== morseRunId) return;
    const symbols = letters[li].trim().split(/\s+/).filter(Boolean);
    for (let si = 0; si < symbols.length; si += 1) {
      if (runId !== morseRunId) return;
      const dur = symbols[si] === "." ? DOT_MS : DASH_MS;
      els.morseFlash.classList.add("on");
      sfx.morseBeep(dur);
      await sleep(dur);
      if (runId !== morseRunId) return;
      els.morseFlash.classList.remove("on");
      if (si < symbols.length - 1) {
        await sleep(SYMBOL_GAP_MS);
      }
    }
    if (li < letters.length - 1) {
      await sleep(LETTER_GAP_MS);
    }
  }
}

function focusTerminal() {
  if (appState?.victory || appState?.game_over) return;
  if (activeModal === "override") {
    els.overrideInput.focus();
  } else if (!activeModal) {
    els.terminalInput.focus();
  }
}

function setTimerText(formatted) {
  els.timerDisplay.textContent = formatted;
  if (els.overrideTimerDisplay) {
    els.overrideTimerDisplay.textContent = formatted;
  }
}

function updateSlotDisplay() {
  if (!activePrompt) return;
  const raw = els.terminalInput.value.slice(0, activePrompt.slots);
  els.terminalInput.value = raw;
  const chars = [];
  for (let i = 0; i < activePrompt.slots; i += 1) {
    chars.push(raw[i] ?? "_");
  }
  els.slotDisplay.textContent = chars.join(" ");
}

function setSubPrompt(promptInfo) {
  activePrompt = promptInfo;
  els.terminalInput.value = "";
  if (promptInfo) {
    els.promptLabel.textContent = promptInfo.label;
    els.promptLabel.classList.remove("hidden");
    els.slotDisplay.classList.remove("hidden");
    els.terminalInput.classList.add("masked");
    updateSlotDisplay();
  } else {
    els.promptLabel.textContent = "";
    els.promptLabel.classList.add("hidden");
    els.slotDisplay.classList.add("hidden");
    els.terminalInput.classList.remove("masked");
  }
  focusTerminal();
}

function appendHelpList(title, commands) {
  const card = document.createElement("div");
  card.className = "terminal-card help-card";

  const heading = document.createElement("div");
  heading.className = "help-card-title";
  heading.textContent = title || "Tilgængelige kommandoer";
  card.appendChild(heading);

  const list = document.createElement("ul");
  list.className = "help-command-list";
  (commands || []).forEach((cmd) => {
    const item = document.createElement("li");
    item.className = "help-command-item";

    const marker = document.createElement("span");
    marker.className = "help-command-marker";
    marker.textContent = "▸";

    const name = document.createElement("span");
    name.className = "help-command-name";
    name.textContent = cmd;

    item.appendChild(marker);
    item.appendChild(name);
    list.appendChild(item);
  });

  card.appendChild(list);
  els.terminalLog.appendChild(card);
  els.terminalContainer.scrollTop = els.terminalContainer.scrollHeight;
}

function createUnlockPills(commands) {
  const pills = document.createElement("div");
  pills.className = "unlock-command-pills";
  (commands || []).forEach((cmd) => {
    const pill = document.createElement("span");
    pill.className = "unlock-command-pill";
    pill.textContent = `▸ ${cmd}`;
    pills.appendChild(pill);
  });
  return pills;
}

function appendUnlockCard(commands, subtitle = "") {
  const card = document.createElement("div");
  card.className = "terminal-card unlock-card";

  const header = document.createElement("div");
  header.className = "unlock-card-header";

  const badge = document.createElement("span");
  badge.className = "unlock-badge";
  badge.textContent = "★";

  const title = document.createElement("span");
  title.className = "unlock-title";
  title.textContent =
    commands.length === 1 ? "NY KOMMANDO LÅST OP" : "NYE KOMMANDOER LÅST OP";

  header.appendChild(badge);
  header.appendChild(title);

  if (subtitle) {
    const sub = document.createElement("span");
    sub.className = "unlock-subtitle";
    sub.textContent = subtitle;
    header.appendChild(sub);
  }

  card.appendChild(header);
  card.appendChild(createUnlockPills(commands));
  els.terminalLog.appendChild(card);
  els.terminalContainer.scrollTop = els.terminalContainer.scrollHeight;
}

function notifyCommandsUnlocked(commands, subtitle = "", playSound = true) {
  if (!Array.isArray(commands) || commands.length === 0) return;
  appendUnlockCard(commands, subtitle);
  if (playSound) {
    sfx.commandUnlocked();
  }
}

function notifyUsbUnlocked() {
  notifyCommandsUnlocked(["LÆS_USB"], "USB-ENHED TILSLUTTET", true);
}

function syncState(newState) {
  if (!newState) return;
  const hadState = appState !== null;
  const wasUsb = Boolean(appState?.usb_detected);
  const wasGameOver = Boolean(appState?.game_over);
  const wasVictory = Boolean(appState?.victory);

  appState = newState;
  lastSyncRemaining = newState.remaining_seconds;
  lastSyncAtMs = performance.now();
  setTimerText(formatMMSS(lastSyncRemaining));

  if (hadState && !wasUsb && newState.usb_detected) {
    notifyUsbUnlocked();
  } else if (hadState && wasUsb && !newState.usb_detected && activeModal === "usb") {
    closeAllModals();
  }

  if (newState.victory) {
    stopMorseSignal();
    closeAllModals();
    document.body.classList.add("victory");
    els.victoryOverlay.classList.remove("hidden");
    els.bannerSubtitle.textContent = "";
    if (!wasVictory) {
      sfx.victoryFanfare();
    }
  } else if (newState.game_over) {
    stopMorseSignal();
    closeAllModals();
    document.body.classList.add("game-over");
    els.gameoverOverlay.classList.remove("hidden");
    els.bannerSubtitle.textContent = "";
    if (!wasGameOver) {
      sfx.wipeFailAlarm();
    }
  }
}

function setupAudioSliders(config) {
  const keys = [
    ["playbackRate", (v) => `${Number(v).toFixed(2)}x`],
    ["lowPassHz", (v) => `${Math.round(v)} Hz`],
    ["highPassHz", (v) => `${Math.round(v)} Hz`],
    ["noiseGate", (v) => `${Math.round(v)}%`],
  ];

  for (const [key, fmt] of keys) {
    const spec = config[key];
    const slider = document.getElementById(`slider-${key}`);
    const label = document.getElementById(`val-${key}`);
    slider.min = spec.min;
    slider.max = spec.max;
    slider.step = spec.step;
    slider.value = spec.initial;
    label.textContent = fmt(spec.initial);

    slider.oninput = () => {
      label.textContent = fmt(slider.value);
      audioLab?.setValue(key, slider.value);
    };
  }
}

async function openAudioModal(audioUrl) {
  activeModal = "audio";
  els.audioModal.classList.remove("hidden");
  await audioLab.open(audioUrl, els.audioScope);
}

function triggerOnceScare(key) {
  if (triggeredScares.has(key)) return false;
  triggeredScares.add(key);
  sfx.playJumpscare();
  triggerPenaltyFlash();
  return true;
}

let imageLoadSeq = 0;

function clearImageEl(imgEl) {
  imageLoadSeq += 1;
  imgEl.dataset.loadToken = String(imageLoadSeq);
  imgEl.onload = null;
  imgEl.onerror = null;
  imgEl.style.visibility = "hidden";
  imgEl.removeAttribute("src");
}

function loadImageCleanly(imgEl, url, onReady = null) {
  clearImageEl(imgEl);
  const token = String(imageLoadSeq);
  imgEl.dataset.loadToken = token;

  const finalUrl = url.includes("/qr_") ? `${url}?t=${Date.now()}` : url;
  imgEl.onload = async () => {
    if (imgEl.dataset.loadToken !== token) return;
    try {
      await imgEl.decode();
    } catch {
      // Ignore decode rejection on already-rendered frames.
    }
    if (imgEl.dataset.loadToken !== token) return;
    imgEl.style.visibility = "visible";
    if (onReady) onReady();
  };
  imgEl.src = finalUrl;
}

function openImageModal(imageUrl, title, badgeText = "", scare = false) {
  activeModal = "image";
  els.imageModalTitle.textContent = title;
  if (badgeText) {
    els.imageStatusBadge.textContent = badgeText;
    els.imageStatusBadge.classList.remove("hidden");
  } else {
    els.imageStatusBadge.classList.add("hidden");
  }
  els.imageModal.classList.remove("hidden");
  loadImageCleanly(els.imageViewerImg, imageUrl, scare ? () => triggerOnceScare(imageUrl) : null);
}

function renderUsbList() {
  els.usbListView.innerHTML = "";
  usbFiles.forEach((file, idx) => {
    const row = document.createElement("div");
    row.className = `usb-row ${idx === usbIndex ? "selected" : ""}`;
    const nameSpan = document.createElement("span");
    nameSpan.textContent = `${idx === usbIndex ? "> " : "  "}${file.filename}`;
    row.appendChild(nameSpan);

    if (file.badge) {
      const badge = document.createElement("span");
      badge.className = "evidence-badge";
      badge.textContent = file.badge;
      row.appendChild(badge);
    }
    row.onclick = () => {
      usbIndex = idx;
      renderUsbList();
      openSelectedUsbFile();
    };
    els.usbListView.appendChild(row);
  });
}

function stopUsbAudio() {
  if (usbAudioAnimId) {
    cancelAnimationFrame(usbAudioAnimId);
    usbAudioAnimId = null;
  }
  els.usbAudioElement.pause();
  els.usbAudioElement.removeAttribute("src");
  els.usbAudioElement.load();
}

function openSelectedUsbFile() {
  const file = usbFiles[usbIndex];
  if (!file) return;
  usbViewingFile = true;
  els.usbListView.classList.add("hidden");
  els.usbFileView.classList.remove("hidden");
  els.usbOpenFilename.textContent = file.filename;

  if (file.badge) {
    els.usbOpenBadge.textContent = file.badge;
    els.usbOpenBadge.classList.remove("hidden");
  } else {
    els.usbOpenBadge.classList.add("hidden");
  }

  if (file.type === "audio") {
    clearImageEl(els.usbPreviewImg);
    els.usbPreviewImg.classList.add("hidden");
    els.usbAudioPlayer.classList.remove("hidden");
    els.usbAudioElement.src = file.url;
    els.usbAudioElement.play().catch(() => {});
    drawUsbAudioPulse();
  } else {
    stopUsbAudio();
    els.usbAudioPlayer.classList.add("hidden");
    els.usbPreviewImg.classList.remove("hidden");
    loadImageCleanly(
      els.usbPreviewImg,
      file.url,
      file.scare ? () => triggerOnceScare(file.url) : null,
    );
  }
}

function drawUsbAudioPulse() {
  const ctx = els.usbAudioCanvas.getContext("2d");
  let phase = 0;
  const tick = () => {
    if (!usbViewingFile || activeModal !== "usb") return;
    phase += 0.12;
    ctx.fillStyle = "#020503";
    ctx.fillRect(0, 0, els.usbAudioCanvas.width, els.usbAudioCanvas.height);
    ctx.strokeStyle = "#00ff41";
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let x = 0; x < els.usbAudioCanvas.width; x += 4) {
      const y =
        els.usbAudioCanvas.height / 2 +
        Math.sin(x * 0.04 + phase) * 28 * Math.sin(x * 0.011 - phase * 0.4) +
        (Math.random() - 0.5) * 14;
      if (x === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
    usbAudioAnimId = requestAnimationFrame(tick);
  };
  usbAudioAnimId = requestAnimationFrame(tick);
}

function closeUsbFileToList() {
  usbViewingFile = false;
  stopUsbAudio();
  clearImageEl(els.usbPreviewImg);
  els.usbFileView.classList.add("hidden");
  els.usbListView.classList.remove("hidden");
}

function openUsbModal(files) {
  activeModal = "usb";
  usbFiles = files;
  usbIndex = 0;
  usbViewingFile = false;
  els.usbFileView.classList.add("hidden");
  els.usbListView.classList.remove("hidden");
  renderUsbList();
  els.usbModal.classList.remove("hidden");
}

function openOverrideModal() {
  activeModal = "override";
  els.overrideInput.value = "";
  els.overrideError.textContent = "";
  els.overrideError.classList.add("hidden");
  setTimerText(els.timerDisplay.textContent);
  els.overrideModal.classList.remove("hidden");
  els.overrideInput.focus();
}

function closeOverrideModal() {
  els.overrideModal.classList.add("hidden");
  els.overrideInput.value = "";
  els.overrideError.textContent = "";
  els.overrideError.classList.add("hidden");
}

function triggerOverrideShake() {
  const box = els.overrideModal.querySelector(".override-modal-box");
  if (!box) return;
  box.classList.remove("shake");
  void box.offsetWidth;
  box.classList.add("shake");
}

async function openWebcamModal(promptText = "") {
  activeModal = "webcam";
  if (promptText && els.webcamPrompt) {
    els.webcamPrompt.textContent = promptText;
  }
  els.webcamStatus.textContent = "STARTER KAMERA...";
  els.webcamStatus.classList.remove("locked");
  els.webcamModal.classList.remove("hidden");

  try {
    webcamStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    els.webcamVideo.srcObject = webcamStream;
    els.webcamStatus.textContent = "SCANNER...";

    const intervalMs = appState?.webcam_poll_interval_ms || 750;
    webcamTimerId = setInterval(captureAndVerifyBook, intervalMs);
  } catch {
    els.webcamStatus.textContent = "KAMERA IKKE TILGÆNGELIGT";
  }
}

async function captureAndVerifyBook() {
  if (activeModal !== "webcam" || !webcamStream || els.webcamVideo.readyState < 2) return;
  const ctx = els.webcamCapture.getContext("2d");
  ctx.drawImage(els.webcamVideo, 0, 0, els.webcamCapture.width, els.webcamCapture.height);
  const dataUrl = els.webcamCapture.toDataURL("image/jpeg", 0.85);

  try {
    const resp = await fetch("/api/verify-book", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: dataUrl }),
    });
    if (!resp.ok) return;
    const data = await resp.json();
    if (data.verified) {
      els.webcamStatus.textContent = "GODKENDT";
      els.webcamStatus.classList.add("locked");
      syncState(data.state);
    }
  } catch {
    // Ignore transient frame upload errors.
  }
}

function closeWebcamModal() {
  if (webcamTimerId) {
    clearInterval(webcamTimerId);
    webcamTimerId = null;
  }
  if (webcamStream) {
    webcamStream.getTracks().forEach((t) => t.stop());
    webcamStream = null;
  }
  els.webcamVideo.srcObject = null;
  els.webcamModal.classList.add("hidden");
}

function closeAllModals() {
  if (audioLab?.isOpen) audioLab.close();
  els.audioModal.classList.add("hidden");
  clearImageEl(els.imageViewerImg);
  els.imageModal.classList.add("hidden");
  stopUsbAudio();
  clearImageEl(els.usbPreviewImg);
  els.usbModal.classList.add("hidden");
  closeOverrideModal();
  closeWebcamModal();
  activeModal = null;
  focusTerminal();
}

async function submitCommand(command, value = null) {
  const resp = await fetch("/api/command", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ command, value }),
  });
  const data = await resp.json();

  const willScare = Boolean(data.scare) && !triggeredScares.has(data.image_url);
  if (data.sfx === "accepted" && !willScare) sfx.commandAccepted();
  else if (data.sfx === "unlocked") sfx.commandUnlocked();
  else if (data.sfx === "error") sfx.errorBuzzer();
  else if (data.sfx === "penalty") {
    sfx.errorBuzzer();
    triggerPenaltyFlash();
  }

  if (activeModal === "override" && !data.ok) {
    if (data.state) syncState(data.state);
    els.overrideInput.value = "";
    els.overrideError.textContent = (data.lines && data.lines[0]) || "UGYLDIG KODE";
    els.overrideError.classList.remove("hidden");
    triggerOverrideShake();
    els.overrideInput.focus();
    return;
  }

  if (data.plain_lines) {
    data.plain_lines.forEach((line) => appendLog(line, "", false));
  }
  if (data.action === "show_help") {
    appendHelpList(data.help_title || "Tilgængelige kommandoer", data.commands || []);
  } else if (Array.isArray(data.unlocked_commands) && data.unlocked_commands.length > 0) {
    if (data.status_line) {
      appendLog(data.status_line, "success", true);
    }
    notifyCommandsUnlocked(data.unlocked_commands, data.unlock_subtitle || "", false);
  } else if (data.lines) {
    data.lines.forEach((line) => appendLog(line, data.ok ? "" : "error", true));
  }

  if (data.state) syncState(data.state);

  if (data.action === "prompt") {
    setSubPrompt({
      command: data.prompt_command,
      label: data.prompt_label,
      slots: data.slots,
    });
    return;
  }

  setSubPrompt(null);

  if (data.action === "open_audio") {
    await openAudioModal(data.audio_url);
  } else if (data.action === "open_image") {
    openImageModal(data.image_url, data.title, "", Boolean(data.scare));
  } else if (data.action === "open_usb") {
    openUsbModal(data.files);
  } else if (data.action === "open_override") {
    openOverrideModal();
  } else if (data.action === "play_morse") {
    playMorseSignal(data.morse_sequence);
  } else if (data.action === "open_webcam") {
    closeOverrideModal();
    await openWebcamModal(data.webcam_prompt || "");
  }
}

async function handleTerminalSubmit() {
  if (appState?.victory || appState?.game_over) return;

  if (activePrompt) {
    const val = els.terminalInput.value.slice(0, activePrompt.slots);
    const chars = [];
    for (let i = 0; i < activePrompt.slots; i += 1) {
      chars.push(val[i] ?? "_");
    }
    appendLog(`${activePrompt.label} ${chars.join(" ")}`);
    const cmd = activePrompt.command;
    await submitCommand(cmd, val);
    return;
  }

  const rawCmd = els.terminalInput.value.trim();
  els.terminalInput.value = "";
  appendLog(rawCmd);
  if (rawCmd !== "") {
    await submitCommand(rawCmd, null);
  }
}

async function triggerHostEndpoint(endpoint) {
  const resp = await fetch(endpoint, { method: "POST" });
  const data = await resp.json();
  if (endpoint.endsWith("/reset")) {
    stopMorseSignal();
    triggeredScares.clear();
    els.terminalLog.innerHTML = "";
    document.body.classList.remove("victory", "game-over");
    els.victoryOverlay.classList.add("hidden");
    els.gameoverOverlay.classList.add("hidden");
    els.bannerSubtitle.textContent = 'SKRIV "HJÆLP" FOR AT SE TILGÆNGELIGE KOMMANDOER';
    setSubPrompt(null);
    closeAllModals();
  }
  syncState(data.state);
}

function setupEventListeners() {
  document.addEventListener("contextmenu", (e) => e.preventDefault());

  window.addEventListener("beforeunload", (e) => {
    if (appState && appState.started && !appState.victory && !appState.game_over) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  document.addEventListener("click", () => focusTerminal());

  els.terminalInput.addEventListener("input", () => {
    sfx.keyTick();
    if (appState && !appState.started) {
      fetch("/api/start", { method: "POST" })
        .then((r) => r.json())
        .then((st) => syncState(st))
        .catch(() => {});
    }
    if (activePrompt) updateSlotDisplay();
  });

  els.overrideInput.addEventListener("input", () => {
    els.overrideInput.value = els.overrideInput.value.replace(/\D/g, "").slice(0, 4);
    sfx.keyTick();
  });

  document.addEventListener("keydown", async (e) => {
    if (e.key === "F5" || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "r")) {
      e.preventDefault();
      return;
    }

    // Discreet host hotkeys
    if (e.ctrlKey && e.shiftKey) {
      const k = e.key.toUpperCase();
      if (k === "O") {
        e.preventDefault();
        await triggerHostEndpoint("/api/host/override-book");
        return;
      }
      if (k === "U") {
        e.preventDefault();
        await triggerHostEndpoint("/api/host/simulate-usb");
        return;
      }
      if (k === "T") {
        e.preventDefault();
        await triggerHostEndpoint("/api/host/add-time");
        return;
      }
      if (k === "X") {
        e.preventDefault();
        await triggerHostEndpoint("/api/host/reset");
        return;
      }
    }

    if (activeModal) {
      const keyLower = e.key.toLowerCase();
      if (activeModal === "usb") {
        if (!usbViewingFile) {
          if (e.key === "ArrowUp") {
            e.preventDefault();
            usbIndex = (usbIndex - 1 + usbFiles.length) % usbFiles.length;
            renderUsbList();
            return;
          }
          if (e.key === "ArrowDown") {
            e.preventDefault();
            usbIndex = (usbIndex + 1) % usbFiles.length;
            renderUsbList();
            return;
          }
          if (e.key === "Enter") {
            e.preventDefault();
            openSelectedUsbFile();
            return;
          }
        }
        if (activeModal === "override") {
        if (e.key === "Enter") {
          e.preventDefault();
          await submitCommand("AFBRYD", els.overrideInput.value);
          return;
        }
        if (keyLower === "q" || e.key === "Escape") {
          e.preventDefault();
          closeAllModals();
          return;
        }
        return;
      }

      if (keyLower === "q" || e.key === "Escape") {
          e.preventDefault();
          if (usbViewingFile) closeUsbFileToList();
          else closeAllModals();
          return;
        }
        return;
      }

      if (activeModal === "override") {
        if (e.key === "Enter") {
          e.preventDefault();
          await submitCommand("AFBRYD", els.overrideInput.value);
          return;
        }
        if (keyLower === "q" || e.key === "Escape") {
          e.preventDefault();
          closeAllModals();
          return;
        }
        return;
      }

      if (keyLower === "q" || e.key === "Escape") {
        e.preventDefault();
        closeAllModals();
        return;
      }
      return;
    }

    if (activePrompt && e.key === "Escape") {
      e.preventDefault();
      setSubPrompt(null);
      return;
    }

    if (e.key === "Enter") {
      e.preventDefault();
      await handleTerminalSubmit();
    }
  });
}

function startTimers() {
  setInterval(() => {
    if (!appState) return;
    if (!appState.started || appState.victory || appState.game_over) {
      setTimerText(formatMMSS(lastSyncRemaining));
      return;
    }
    const elapsedSec = (performance.now() - lastSyncAtMs) / 1000;
    const currentRemaining = Math.max(0, lastSyncRemaining - elapsedSec);
    setTimerText(formatMMSS(currentRemaining));
    if (currentRemaining <= 0 && !appState.game_over) {
      fetch("/api/state")
        .then((r) => r.json())
        .then((st) => syncState(st))
        .catch(() => {});
    }
  }, 250);

  // Silent USB status polling
  setInterval(async () => {
    if (!appState || appState.victory || appState.game_over) return;
    try {
      const resp = await fetch("/api/usb-status");
      const data = await resp.json();
      const wasUsb = Boolean(appState.usb_detected);
      appState.usb_detected = data.usb_detected;
      appState.available_commands = data.available_commands;
      if (!wasUsb && data.usb_detected) {
        notifyUsbUnlocked();
      } else if (wasUsb && !data.usb_detected && activeModal === "usb") {
        closeAllModals();
      }
    } catch {
      // Ignore transient network poll error.
    }
  }, 500);
}

async function init() {
  setupEventListeners();
  sfx.preloadJumpscare("/assets/jumpscare.mp3");
  const resp = await fetch("/api/state");
  const state = await resp.json();

  audioLab = new AudioLab(sfx, state.audio_lab, (clarityPct, locked) => {
    els.clarityPct.textContent = `${clarityPct}%`;
    els.clarityBarFill.style.width = `${clarityPct}%`;
    if (locked) {
      els.signalLockBadge.textContent = "KLAR";
      els.signalLockBadge.classList.add("locked");
    } else {
      els.signalLockBadge.textContent = "FORVRÆNGET";
      els.signalLockBadge.classList.remove("locked");
    }
  });
  setupAudioSliders(state.audio_lab);
  syncState(state);
  startTimers();
  focusTerminal();
}

init();
