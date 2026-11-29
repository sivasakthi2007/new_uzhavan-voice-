/**
 * Noise-Resilient Browser Audio Capture, WebRTC Constraint Verification & VAD Monitor (Phase 3)
 * - Requests echoCancellation, noiseSuppression, autoGainControl per environment profile
 * - Inspects actual MediaStreamTrack.getSettings() (never assumes constraints were granted)
 * - Measures real-time RMS input level, clipping, noise-floor estimate & speech VAD
 */

export const AUDIO_PROFILES = {
  normal: {
    id: 'normal',
    labelTa: 'சாதாரண சூழல்',
    labelEn: 'Normal Environment',
    echoCancellation: true,
    noiseSuppression: true,
    autoGainControl: true,
    vadThreshold: 0.015,
    silenceHangoverMs: 1600,
    noisyThreshold: 0.075,
  },
  outdoor_wind: {
    id: 'outdoor_wind',
    labelTa: 'வெளிப்புறம் / காற்று',
    labelEn: 'Outdoor / Wind',
    echoCancellation: true,
    noiseSuppression: true,
    autoGainControl: true,
    vadThreshold: 0.032,
    silenceHangoverMs: 1900,
    noisyThreshold: 0.095,
  },
  machinery_tractor: {
    id: 'machinery_tractor',
    labelTa: 'டிராக்டர் / இயந்திர சத்தம்',
    labelEn: 'Machinery / Tractor',
    echoCancellation: true,
    noiseSuppression: true,
    autoGainControl: false,
    vadThreshold: 0.048,
    silenceHangoverMs: 2100,
    noisyThreshold: 0.12,
  },
  crowded: {
    id: 'crowded',
    labelTa: 'கூட்டமான இடம் / சந்தை',
    labelEn: 'Crowded / Market',
    echoCancellation: true,
    noiseSuppression: true,
    autoGainControl: true,
    vadThreshold: 0.036,
    silenceHangoverMs: 1800,
    noisyThreshold: 0.10,
  },
  quiet: {
    id: 'quiet',
    labelTa: 'அமைதியான அறை',
    labelEn: 'Quiet Environment',
    echoCancellation: true,
    noiseSuppression: false,
    autoGainControl: true,
    vadThreshold: 0.010,
    silenceHangoverMs: 1400,
    noisyThreshold: 0.055,
  },
};

export async function listAudioInputDevices() {
  if (typeof navigator === 'undefined' || !navigator.mediaDevices?.enumerateDevices) {
    return [];
  }
  try {
    const devices = await navigator.mediaDevices.enumerateDevices();
    return devices
      .filter((d) => d.kind === 'audioinput')
      .map((d, idx) => ({
        deviceId: d.deviceId,
        label: d.label || `Microphone ${idx + 1}`,
      }));
  } catch {
    return [];
  }
}

export async function startAudioMonitor({
  profileId = 'normal',
  deviceId = '',
  onMetrics,
} = {}) {
  if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
    return {
      supported: false,
      permission: 'unsupported',
      actualSettings: {
        echoCancellation: null,
        noiseSuppression: null,
        autoGainControl: null,
      },
      stop: () => {},
    };
  }

  const profile = AUDIO_PROFILES[profileId] || AUDIO_PROFILES.normal;
  const audioConstraints = {
    echoCancellation: profile.echoCancellation,
    noiseSuppression: profile.noiseSuppression,
    autoGainControl: profile.autoGainControl,
  };
  if (deviceId) {
    audioConstraints.deviceId = { exact: deviceId };
  }

  const stream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraints });
  const track = stream.getAudioTracks()[0];
  const rawSettings = track?.getSettings ? track.getSettings() : {};

  const actualSettings = {
    echoCancellation:
      typeof rawSettings.echoCancellation === 'boolean' ? rawSettings.echoCancellation : null,
    noiseSuppression:
      typeof rawSettings.noiseSuppression === 'boolean' ? rawSettings.noiseSuppression : null,
    autoGainControl:
      typeof rawSettings.autoGainControl === 'boolean' ? rawSettings.autoGainControl : null,
    sampleRate: rawSettings.sampleRate || null,
    deviceLabel: track?.label || 'Default Microphone',
  };

  let audioCtx = null;
  let rafId = null;
  let stopped = false;

  const AudioContextClass =
    typeof window !== 'undefined' && (window.AudioContext || window.webkitAudioContext);

  if (AudioContextClass) {
    try {
      audioCtx = new AudioContextClass();
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 512;
      source.connect(analyser);

      const buf = new Float32Array(analyser.fftSize);
      let noiseFloor = 0.01;
      let speechStartTs = null;
      let lastSpeechTs = null;

      const tick = () => {
        if (stopped) return;
        analyser.getFloatTimeDomainData(buf);
        let sumSq = 0;
        let peak = 0;
        for (let i = 0; i < buf.length; i += 1) {
          const v = Math.abs(buf[i]);
          if (v > peak) peak = v;
          sumSq += buf[i] * buf[i];
        }
        const rms = Math.sqrt(sumSq / buf.length);
        const clipping = peak >= 0.98;
        if (rms < profile.vadThreshold) {
          noiseFloor = noiseFloor * 0.95 + rms * 0.05;
        }
        const now = Date.now();
        const speechActive = rms >= Math.max(profile.vadThreshold, noiseFloor * 1.6);
        if (speechActive) {
          if (!speechStartTs) speechStartTs = now;
          lastSpeechTs = now;
        }
        const silenceDurationMs = lastSpeechTs ? Math.max(0, now - lastSpeechTs) : 0;
        const speechDurationMs = speechStartTs && lastSpeechTs ? Math.max(0, lastSpeechTs - speechStartTs) : 0;

        if (onMetrics) {
          onMetrics({
            inputLevel: Math.min(100, Math.round(rms * 450)),
            rms: Number(rms.toFixed(4)),
            clipping,
            noiseFloorEstimate: Number(noiseFloor.toFixed(4)),
            isTooNoisy: clipping || noiseFloor > profile.noisyThreshold,
            speechActive,
            speechDurationMs,
            silenceDurationMs,
          });
        }
        rafId = requestAnimationFrame(tick);
      };
      rafId = requestAnimationFrame(tick);
    } catch {
      // Ignore AudioContext init failure in restricted environments
    }
  }

  return {
    supported: true,
    permission: 'granted',
    stream,
    actualSettings,
    stop: () => {
      stopped = true;
      if (rafId) cancelAnimationFrame(rafId);
      stream.getTracks().forEach((t) => t.stop());
      if (audioCtx && audioCtx.state !== 'closed') {
        audioCtx.close().catch(() => {});
      }
    },
  };
}
