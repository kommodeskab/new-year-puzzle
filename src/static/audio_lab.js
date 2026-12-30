export class SoundFX {
  constructor() {
    this.ctx = null;
    this.jumpscareUrl = "/assets/jumpscare.mp3";
    this.jumpscareRawBytes = null;
    this.jumpscareBuffer = null;
    this._activeMorseOsc = null;
  }

  async preloadJumpscare(url = "/assets/jumpscare.mp3") {
    this.jumpscareUrl = url;
    try {
      const resp = await fetch(url);
      if (resp.ok) {
        this.jumpscareRawBytes = await resp.arrayBuffer();
      }
    } catch {
      // Fallback to HTMLAudioElement on demand.
    }
  }

  ensureContext() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      this.ctx = new AudioCtx();
    }
    if (this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  keyTick() {
    const ctx = this.ensureContext();
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "square";
    osc.frequency.setValueAtTime(1150, now);
    gain.gain.setValueAtTime(0.02, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.022);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.025);
  }

  commandAccepted() {
    const ctx = this.ensureContext();
    const now = ctx.currentTime;
    [660, 990].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, now + idx * 0.07);
      gain.gain.setValueAtTime(0.08, now + idx * 0.07);
      gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.07 + 0.11);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + idx * 0.07);
      osc.stop(now + idx * 0.07 + 0.12);
    });
  }

  commandUnlocked() {
    const ctx = this.ensureContext();
    const now = ctx.currentTime;
    [523.25, 659.25, 1046.5].forEach((freq, idx) => {
      const t = now + idx * 0.075;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, t);
      gain.gain.setValueAtTime(0.11, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.24);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.26);
    });
  }

  errorBuzzer() {
    const ctx = this.ensureContext();
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sawtooth";
    osc.frequency.setValueAtTime(145, now);
    osc.frequency.linearRampToValueAtTime(95, now + 0.32);
    gain.gain.setValueAtTime(0.16, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.34);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.35);
  }

  victoryFanfare() {
    const ctx = this.ensureContext();
    const now = ctx.currentTime;
    const notes = [523.25, 659.25, 783.99, 1046.5];
    notes.forEach((freq, idx) => {
      const t = now + idx * 0.12;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, t);
      gain.gain.setValueAtTime(0.14, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.45);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.48);
    });
  }

  wipeFailAlarm() {
    const ctx = this.ensureContext();
    const now = ctx.currentTime;
    for (let i = 0; i < 3; i += 1) {
      const t = now + i * 0.35;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(220, t);
      osc.frequency.linearRampToValueAtTime(110, t + 0.28);
      gain.gain.setValueAtTime(0.18, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.3);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.31);
    }
  }

  async playJumpscare() {
    try {
      const ctx = this.ensureContext();
      if (!this.jumpscareBuffer) {
        if (!this.jumpscareRawBytes) {
          await this.preloadJumpscare(this.jumpscareUrl);
        }
        if (this.jumpscareRawBytes) {
          this.jumpscareBuffer = await ctx.decodeAudioData(this.jumpscareRawBytes.slice(0));
        }
      }
      if (this.jumpscareBuffer) {
        const src = ctx.createBufferSource();
        src.buffer = this.jumpscareBuffer;
        const gain = ctx.createGain();
        gain.gain.value = 1.0;
        src.connect(gain);
        gain.connect(ctx.destination);
        src.start();
        return;
      }
    } catch {
      // Fall back to standard HTML5 Audio playback.
    }
    const audio = new Audio(this.jumpscareUrl);
    audio.volume = 1.0;
    audio.play().catch(() => {});
  }

  stopMorseBeep() {
    if (this._activeMorseOsc) {
      try {
        this._activeMorseOsc.stop();
        this._activeMorseOsc.disconnect();
      } catch {
        // Ignore already stopped oscillator.
      }
      this._activeMorseOsc = null;
    }
  }

  morseBeep(durationMs, freq = 750) {
    this.stopMorseBeep();
    const ctx = this.ensureContext();
    const now = ctx.currentTime;
    const durSec = Math.max(0.04, durationMs / 1000);
    const ramp = 0.008;

    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, now);
    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(0.45, now + ramp);
    gain.gain.setValueAtTime(0.45, Math.max(now + ramp, now + durSec - ramp));
    gain.gain.linearRampToValueAtTime(0.001, now + durSec);

    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + durSec + 0.01);
    this._activeMorseOsc = osc;
  }
}

export class AudioLab {
  constructor(sfx, config, onClarityUpdate) {
    this.sfx = sfx;
    this.config = config;
    this.onClarityUpdate = onClarityUpdate;
    this.isOpen = false;
    this.audioBuffer = null;
    this.source = null;
    this.highPass = null;
    this.lowPass = null;
    this.voiceGain = null;
    this.analyser = null;
    this.humOsc1 = null;
    this.humOsc2 = null;
    this.humGain = null;
    this.noiseSource = null;
    this.hissGain = null;
    this.crackleGain = null;
    this.rafId = null;

    this.values = {
      playbackRate: config.playbackRate.initial,
      lowPassHz: config.lowPassHz.initial,
      highPassHz: config.highPassHz.initial,
      noiseGate: config.noiseGate.initial,
    };
  }

  setValue(key, val) {
    this.values[key] = Number(val);
    this._applyParameters();
  }

  _computeStatus() {
    const keys = ["playbackRate", "lowPassHz", "highPassHz", "noiseGate"];
    let totalScore = 0;
    let allLocked = true;

    for (const key of keys) {
      const spec = this.config[key];
      const val = this.values[key];
      const diff = Math.abs(val - spec.target);
      if (diff > spec.tolerance) {
        allLocked = false;
      }
      const span = Math.max(spec.max - spec.min, 1e-6);
      const normErr = Math.min(1, diff / (span * 0.45));
      totalScore += Math.max(0, 1 - normErr);
    }

    const clarityPct = allLocked ? 100 : Math.round((totalScore / keys.length) * 96);
    return { clarityPct, locked: allLocked };
  }

  _createNoiseBuffer(ctx) {
    const bufferSize = ctx.sampleRate * 2;
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i += 1) {
      data[i] = Math.random() * 2 - 1;
    }
    return buffer;
  }

  async open(audioUrl, canvasEl) {
    this.close();
    this.isOpen = true;
    const ctx = this.sfx.ensureContext();

    if (!this.audioBuffer) {
      const resp = await fetch(audioUrl);
      const arr = await resp.arrayBuffer();
      this.audioBuffer = await ctx.decodeAudioData(arr);
    }
    if (!this.isOpen) return;

    this.analyser = ctx.createAnalyser();
    this.analyser.fftSize = 1024;
    this.analyser.connect(ctx.destination);

    this.highPass = ctx.createBiquadFilter();
    this.highPass.type = "highpass";
    this.lowPass = ctx.createBiquadFilter();
    this.lowPass.type = "lowpass";
    this.voiceGain = ctx.createGain();

    this.source = ctx.createBufferSource();
    this.source.buffer = this.audioBuffer;
    this.source.loop = true;
    this.source.connect(this.highPass);
    this.highPass.connect(this.lowPass);
    this.lowPass.connect(this.voiceGain);
    this.voiceGain.connect(this.analyser);

    // Live interference layers fade completely when sliders enter target tolerance.
    this.humGain = ctx.createGain();
    this.humOsc1 = ctx.createOscillator();
    this.humOsc2 = ctx.createOscillator();
    this.humOsc1.frequency.value = 110;
    this.humOsc2.frequency.value = 165;
    this.humOsc1.connect(this.humGain);
    this.humOsc2.connect(this.humGain);
    this.humGain.connect(this.analyser);

    const noiseBuffer = this._createNoiseBuffer(ctx);
    this.noiseSource = ctx.createBufferSource();
    this.noiseSource.buffer = noiseBuffer;
    this.noiseSource.loop = true;

    const hissFilter = ctx.createBiquadFilter();
    hissFilter.type = "highpass";
    hissFilter.frequency.value = 3400;
    this.hissGain = ctx.createGain();
    this.noiseSource.connect(hissFilter);
    hissFilter.connect(this.hissGain);
    this.hissGain.connect(this.analyser);

    this.crackleGain = ctx.createGain();
    this.noiseSource.connect(this.crackleGain);
    this.crackleGain.connect(this.analyser);

    this.source.start();
    this.humOsc1.start();
    this.humOsc2.start();
    this.noiseSource.start();

    this._applyParameters();
    this._drawScope(canvasEl);
  }

  _applyParameters() {
    if (!this.isOpen || !this.source || !this.sfx.ctx) return;

    const now = this.sfx.ctx.currentTime;
    const { clarityPct, locked } = this._computeStatus();
    if (this.onClarityUpdate) {
      this.onClarityUpdate(clarityPct, locked);
    }

    if (locked) {
      this.source.playbackRate.setTargetAtTime(1.0, now, 0.04);
      this.highPass.frequency.setTargetAtTime(120, now, 0.04);
      this.lowPass.frequency.setTargetAtTime(6000, now, 0.04);
      this.voiceGain.gain.setTargetAtTime(1.0, now, 0.04);
      this.humGain.gain.setTargetAtTime(0.0, now, 0.04);
      this.hissGain.gain.setTargetAtTime(0.0, now, 0.04);
      this.crackleGain.gain.setTargetAtTime(0.0, now, 0.04);
      return;
    }

    const hpTarget = this.config.highPassHz.target;
    const lpTarget = this.config.lowPassHz.target;
    const ngTarget = this.config.noiseGate.target;

    this.source.playbackRate.setTargetAtTime(this.values.playbackRate, now, 0.04);
    this.highPass.frequency.setTargetAtTime(this.values.highPassHz, now, 0.04);
    this.lowPass.frequency.setTargetAtTime(this.values.lowPassHz, now, 0.04);

    const gateNorm = Math.max(0.15, 1.0 - Math.abs(this.values.noiseGate - ngTarget) / 75);
    this.voiceGain.gain.setTargetAtTime(gateNorm * 0.9, now, 0.04);

    const lowHum = this.values.highPassHz < hpTarget ? (hpTarget - this.values.highPassHz) / hpTarget : 0.06;
    const highHiss = this.values.lowPassHz > lpTarget ? (this.values.lowPassHz - lpTarget) / 4800 : 0.04;
    const crackle = Math.abs(this.values.noiseGate - ngTarget) / 160 + 0.03;

    this.humGain.gain.setTargetAtTime(Math.min(0.18, lowHum * 0.14), now, 0.04);
    this.hissGain.gain.setTargetAtTime(Math.min(0.24, highHiss * 0.2), now, 0.04);
    this.crackleGain.gain.setTargetAtTime(Math.min(0.16, crackle * 0.14), now, 0.04);
  }

  _drawScope(canvasEl) {
    if (!this.isOpen || !this.analyser) return;
    const ctx2d = canvasEl.getContext("2d");
    const bufferLen = this.analyser.fftSize;
    const data = new Uint8Array(bufferLen);

    const render = () => {
      if (!this.isOpen || !this.analyser) return;
      this.analyser.getByteTimeDomainData(data);
      ctx2d.fillStyle = "#020503";
      ctx2d.fillRect(0, 0, canvasEl.width, canvasEl.height);

      ctx2d.strokeStyle = "#00ff41";
      ctx2d.lineWidth = 2;
      ctx2d.beginPath();
      const sliceWidth = canvasEl.width / bufferLen;
      let x = 0;
      for (let i = 0; i < bufferLen; i += 1) {
        const v = data[i] / 128.0;
        const y = (v * canvasEl.height) / 2;
        if (i === 0) ctx2d.moveTo(x, y);
        else ctx2d.lineTo(x, y);
        x += sliceWidth;
      }
      ctx2d.lineTo(canvasEl.width, canvasEl.height / 2);
      ctx2d.stroke();
      this.rafId = requestAnimationFrame(render);
    };

    this.rafId = requestAnimationFrame(render);
  }

  close() {
    this.isOpen = false;
    if (this.rafId) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
    [this.source, this.humOsc1, this.humOsc2, this.noiseSource].forEach((node) => {
      if (node) {
        try {
          node.stop();
          node.disconnect();
        } catch {
          // Ignore already stopped nodes.
        }
      }
    });
    if (this.analyser) {
      try {
        this.analyser.disconnect();
      } catch {
        // Ignore disconnect error.
      }
    }
    this.source = null;
    this.humOsc1 = null;
    this.humOsc2 = null;
    this.noiseSource = null;
    this.analyser = null;
  }
}
