import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from './AuthContext';
import { api } from '../services/api';
import { listAudioInputDevices, startAudioMonitor } from '../utils/audioPipeline';

const GlobalVoiceContext = createContext(null);

function voiceDebugLog(event, meta = {}) {
  if (typeof import.meta !== 'undefined' && import.meta.env?.DEV) {
    // Structured dev-only lifecycle logs (never logs API keys, tokens, or raw audio)
    console.debug(`[KuralAI:${event}]`, meta);
  }
}

/**
 * Kural AI Voice Interaction States:
 * idle | requesting_permission | listening | speech_detected | waiting_finish |
 * auto_sending | understanding | executing | speaking | listening_again |
 * waiting_confirmation | error | recovering
 */
export function GlobalVoiceProvider({ children }) {
  const { user, lang, setLang, isOnline } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [voiceModeEnabled, setVoiceModeEnabled] = useState(false);
  const [panelOpen, setPanelOpen] = useState(false);
  const [status, setStatus] = useState('idle');
  const [transcript, setTranscript] = useState('');
  const [interimTranscript, setInterimTranscript] = useState('');
  const [recognizedText, setRecognizedText] = useState('');
  const [messages, setMessages] = useState([]);
  const [activeFormDraft, setActiveFormDraft] = useState(null);
  const [pendingConfirmation, setPendingConfirmation] = useState(null);
  const [lastAction, setLastAction] = useState(null);
  const [lastListingRefreshTick, setLastListingRefreshTick] = useState(0);
  const [errorMsg, setErrorMsg] = useState('');

  const [devices, setDevices] = useState([]);
  const [micPermission, setMicPermission] = useState('prompt');
  const [micActive, setMicActive] = useState(false);
  const [actualAudioSettings, setActualAudioSettings] = useState(null);
  const [audioMetrics, setAudioMetrics] = useState({
    inputLevel: 0,
    clipping: false,
    isTooNoisy: false,
    speechActive: false,
  });

  const [settings, setSettings] = useState({
    interactionMode: 'push_to_talk',
    speechLangMode: lang === 'en' ? 'en' : 'ta',
    audioProfile: 'normal',
    deviceId: '',
    voiceOutputEnabled: true,
    speechRate: 0.95,
    silenceThresholdMs: 850,
  });

  const sessionIdRef = useRef(`kural-${Date.now()}`);
  const audioMonitorRef = useRef(null);
  const recognitionRef = useRef(null);
  const abortControllerRef = useRef(null);
  const lastSpokenRef = useRef('');
  const latestMetricsRef = useRef(audioMetrics);

  // Auto-submit, interim promotion & deduplication refs
  const finalSegmentsRef = useRef([]);
  const interimTextRef = useRef('');
  const silenceTimerRef = useRef(null);
  const isSubmittingRef = useRef(false);
  const lastSubmittedRef = useRef({ text: '', ts: 0 });
  const noSpeechRetriesRef = useRef(0);
  const voiceModeRef = useRef(voiceModeEnabled);
  voiceModeRef.current = voiceModeEnabled;
  const settingsRef = useRef(settings);
  settingsRef.current = settings;

  const updateSettings = useCallback(
    (patch) => {
      setSettings((prev) => ({ ...prev, ...patch }));
      if (patch.speechLangMode && setLang) {
        setLang(patch.speechLangMode === 'en' ? 'en' : 'ta');
      }
    },
    [setLang]
  );

  const clearPendingAutoSubmit = useCallback(() => {
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }
  }, []);

  const stopSpeaking = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setStatus((prev) => (prev === 'speaking' ? 'idle' : prev));
  }, []);

  const stopAudioCapture = useCallback(() => {
    clearPendingAutoSubmit();
    if (recognitionRef.current) {
      const rec = recognitionRef.current;
      recognitionRef.current = null;
      try {
        rec.onend = null;
        rec.onerror = null;
        rec.stop();
        voiceDebugLog('recognition_end', { reason: 'manual_stop' });
      } catch {
        // ignore
      }
    }
    if (audioMonitorRef.current) {
      audioMonitorRef.current.stop();
      audioMonitorRef.current = null;
      voiceDebugLog('audio_stream', { state: 'stopped' });
    }
    setMicActive(false);
    setInterimTranscript('');
    interimTextRef.current = '';
    setStatus((prev) =>
      ['listening', 'speech_detected', 'waiting_finish', 'listening_again'].includes(prev) ? 'idle' : prev
    );
  }, [clearPendingAutoSubmit]);

  const cancelRequest = useCallback(() => {
    clearPendingAutoSubmit();
    isSubmittingRef.current = false;
    noSpeechRetriesRef.current = 0;
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    stopAudioCapture();
    stopSpeaking();
    setStatus('recovering');
    setErrorMsg('');
    setTimeout(() => {
      setStatus((prev) => (prev === 'recovering' ? 'idle' : prev));
    }, 300);
  }, [clearPendingAutoSubmit, stopAudioCapture, stopSpeaking]);

  useEffect(() => {
    if (!user || !voiceModeEnabled) {
      stopAudioCapture();
      stopSpeaking();
    }
  }, [user, voiceModeEnabled, stopAudioCapture, stopSpeaking]);

  const startListeningRef = useRef(null);

  const speakResponse = useCallback(
    (text, fallbackStatus = 'idle', allowResumeContinuous = false) => {
      if (!text) {
        setStatus(fallbackStatus);
        return;
      }
      lastSpokenRef.current = text;

      const onDone = () => {
        voiceDebugLog('tts_completed', { allowResumeContinuous });
        if (
          allowResumeContinuous &&
          voiceModeRef.current &&
          settingsRef.current.interactionMode === 'continuous' &&
          fallbackStatus === 'idle' &&
          startListeningRef.current
        ) {
          setStatus('listening_again');
          setTimeout(() => {
            if (voiceModeRef.current && startListeningRef.current) {
              startListeningRef.current();
            }
          }, 250);
        } else {
          setStatus(fallbackStatus);
        }
      };

      if (!settingsRef.current.voiceOutputEnabled) {
        onDone();
        return;
      }

      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        try {
          window.speechSynthesis.cancel();
          const utter = new SpeechSynthesisUtterance(text);
          utter.lang = settingsRef.current.speechLangMode === 'en' ? 'en-IN' : 'ta-IN';
          utter.rate = settingsRef.current.speechRate;
          voiceDebugLog('tts_started', { lang: utter.lang });
          setStatus('speaking');
          utter.onend = onDone;
          utter.onerror = () => {
            voiceDebugLog('tts_failed', { reason: 'speechSynthesis_error' });
            onDone();
          };
          window.speechSynthesis.speak(utter);
        } catch {
          voiceDebugLog('tts_failed', { reason: 'exception' });
          onDone();
        }
      } else {
        onDone();
      }
    },
    []
  );

  const sendCommand = useCallback(
    async (text, opts = {}) => {
      const cmd = (text ?? transcript).trim();
      if (!cmd && opts.confirm_action === undefined) return;
      if (!user) return;

      const now = Date.now();
      if (
        opts.autoSubmitted &&
        (isSubmittingRef.current ||
          (lastSubmittedRef.current.text === cmd && now - lastSubmittedRef.current.ts < 2500))
      ) {
        return;
      }

      if (!isOnline) {
        setStatus('error');
        setErrorMsg(
          lang === 'ta'
            ? 'இணைய இணைப்பு இல்லை. மீண்டும் இணைந்த பின் முயற்சிக்கவும்.'
            : 'Connection offline. Please reconnect to use Kural AI.'
        );
        return;
      }

      clearPendingAutoSubmit();
      if (opts.autoSubmitted) {
        stopAudioCapture();
      }

      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      const controller = new AbortController();
      abortControllerRef.current = controller;
      isSubmittingRef.current = true;
      if (cmd) {
        lastSubmittedRef.current = { text: cmd, ts: now };
      }

      setErrorMsg('');
      setStatus(opts.autoSubmitted ? 'auto_sending' : 'understanding');
      if (cmd) {
        setRecognizedText(cmd);
        setMessages((prev) => [...prev.slice(-16), { role: 'user', text: cmd }]);
      }

      voiceDebugLog('ai_request_started', {
        autoSubmitted: Boolean(opts.autoSubmitted),
        route: location.pathname,
      });

      try {
        setStatus('understanding');
        const res = await api.jarvisTurn(
          {
            message: cmd,
            session_id: sessionIdRef.current,
            current_route: location.pathname + location.search,
            current_tab: new URLSearchParams(location.search).get('tab'),
            channel: 'smartphone_web',
            asr_confidence: opts.asr_confidence ?? null,
            audio_quality: latestMetricsRef.current,
            confirm_action: opts.confirm_action ?? null,
            farmer_id: user.farmer_id || null,
          },
          { signal: controller.signal }
        );

        abortControllerRef.current = null;
        isSubmittingRef.current = false;
        finalSegmentsRef.current = [];
        interimTextRef.current = '';
        setInterimTranscript('');

        voiceDebugLog('ai_response_received', {
          tool: res.tool_used,
          status: res.status,
          category: res.action_category,
        });

        const replyText = lang === 'en' ? res.reply_en : res.reply_ta;
        setMessages((prev) => [
          ...prev.slice(-16),
          {
            role: 'assistant',
            text: replyText,
            tool: res.tool_used,
            category: res.action_category,
          },
        ]);
        setLastAction(res.tool_used || null);
        setActiveFormDraft(res.active_form || null);
        setPendingConfirmation(res.pending_confirmation || null);

        if (res.form_patch?.submitted) {
          setLastListingRefreshTick((n) => n + 1);
        }

        if (res.navigation?.path) {
          setStatus('executing');
          navigate(res.navigation.path);
        }

        const nextIdleState =
          res.requires_confirmation || res.status === 'clarification' || res.confidence_warning
            ? 'waiting_confirmation'
            : 'idle';

        setTranscript('');
        speakResponse(replyText, nextIdleState, !res.requires_confirmation);
        return res;
      } catch (err) {
        isSubmittingRef.current = false;
        if (err.name === 'AbortError') {
          return;
        }
        if (cmd) setTranscript(cmd);
        setStatus('error');
        setErrorMsg(
          err.message ||
            (lang === 'ta'
              ? 'கோரிக்கையைச் செயல்படுத்த முடியவில்லை. மீண்டும் முயற்சிக்கவும்.'
              : 'Unable to process voice command. Your text is preserved below to retry.')
        );
      }
    },
    [
      clearPendingAutoSubmit,
      isOnline,
      lang,
      location.pathname,
      location.search,
      navigate,
      speakResponse,
      stopAudioCapture,
      transcript,
      user,
    ]
  );

  const scheduleAutoSubmit = useCallback(
    (finalText, confidence) => {
      clearPendingAutoSubmit();
      const cleaned = (finalText || '').trim();
      if (!cleaned) return;

      // Only gate genuinely very low ASR confidence (< 0.45) when non-zero confidence is reported
      const lowConf = typeof confidence === 'number' && confidence > 0 && confidence < 0.45;
      if (lowConf) {
        setStatus('waiting_confirmation');
        setErrorMsg(
          lang === 'ta'
            ? `குரல் தெளிவாக இல்லை ('${cleaned}'). கீழே சரிபார்த்து அனுப்பவும்.`
            : `Uncertain recognition ('${cleaned}'). Review/edit below and press Send.`
        );
        return;
      }

      setStatus('waiting_finish');
      const delay = Math.max(400, Math.min(2500, settingsRef.current.silenceThresholdMs || 850));
      silenceTimerRef.current = setTimeout(() => {
        silenceTimerRef.current = null;
        const combined =
          finalSegmentsRef.current.join(' ').trim() || interimTextRef.current.trim() || cleaned;
        if (!isSubmittingRef.current && combined) {
          voiceDebugLog('auto_submit_triggered', { length: combined.length });
          sendCommand(combined, { asr_confidence: confidence, autoSubmitted: true });
        }
      }, delay);
    },
    [clearPendingAutoSubmit, lang, sendCommand]
  );

  const startListening = useCallback(async () => {
    if (!user) return;
    // Prevent duplicate recognition sessions
    stopAudioCapture();
    clearPendingAutoSubmit();
    finalSegmentsRef.current = [];
    interimTextRef.current = '';
    setInterimTranscript('');
    setErrorMsg('');
    setPanelOpen(true);
    setVoiceModeEnabled(true);
    stopSpeaking();
    setStatus('requesting_permission');

    try {
      const monitor = await startAudioMonitor({
        profileId: settings.audioProfile,
        deviceId: settings.deviceId,
        onMetrics: (m) => {
          latestMetricsRef.current = m;
          setAudioMetrics(m);
          setStatus((prev) => {
            if (prev === 'listening' && m.speechActive) return 'speech_detected';
            if (prev === 'speech_detected' && !m.speechActive) return 'waiting_finish';
            return prev;
          });
        },
      });
      audioMonitorRef.current = monitor;
      setMicPermission(monitor.permission);
      setActualAudioSettings(monitor.actualSettings);
      voiceDebugLog('mic_permission', { state: monitor.permission });
      voiceDebugLog('audio_stream', {
        supported: monitor.supported,
        settings: monitor.actualSettings,
      });
      if (monitor.supported && monitor.permission === 'granted') {
        setMicActive(true);
      }
      listAudioInputDevices().then(setDevices);
    } catch (err) {
      setMicActive(false);
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        setMicPermission('denied');
        voiceDebugLog('mic_permission', { state: 'denied' });
        setStatus('error');
        setErrorMsg(
          lang === 'ta'
            ? 'மைக்ரோஃபோன் அனுமதி மறுக்கப்பட்டது. உலாவி அமைப்பில் அனுமதி வழங்கவும் அல்லது கீழே தட்டச்சு செய்யவும்.'
            : 'Microphone permission denied. Allow mic access in browser settings or type below.'
        );
        return;
      }
      if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        setMicPermission('unavailable');
        voiceDebugLog('mic_permission', { state: 'unavailable' });
        setStatus('error');
        setErrorMsg(
          lang === 'ta'
            ? 'மைக்ரோஃபோன் சாதனம் கிடைக்கவில்லை. கீழே தட்டச்சு செய்யலாம்.'
            : 'No microphone device found. Type your Tamil/Tanglish command below.'
        );
        return;
      }
    }

    const SpeechRecognition =
      typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
    if (!SpeechRecognition) {
      stopAudioCapture();
      setStatus('error');
      setErrorMsg(
        lang === 'ta'
          ? 'இந்த உலாவியில் நேரடி குரல் உணர்தல் இல்லை. கீழே தமிழ்/Tanglish-ல் தட்டச்சு செய்யவும்.'
          : 'Browser SpeechRecognition unavailable here. Type your Tamil/Tanglish command below.'
      );
      return;
    }

    try {
      const recognition = new SpeechRecognition();
      // Tanglish uses en-IN for far better Tamil+English mixed recognition; Tamil uses ta-IN
      recognition.lang = settings.speechLangMode === 'ta' ? 'ta-IN' : 'en-IN';
      recognition.interimResults = true;
      recognition.continuous = true;

      recognition.onstart = () => {
        setMicActive(true);
        setStatus('listening');
        voiceDebugLog('recognition_started', { lang: recognition.lang });
      };

      recognition.onresult = (event) => {
        noSpeechRetriesRef.current = 0;
        clearPendingAutoSubmit();
        setStatus('speech_detected');
        let interim = '';
        let bestConf = null;

        for (let i = event.resultIndex || 0; i < event.results.length; i += 1) {
          const seg = event.results[i][0].transcript;
          if (typeof event.results[i][0].confidence === 'number' && event.results[i][0].confidence > 0) {
            bestConf = event.results[i][0].confidence;
          }
          if (event.results[i].isFinal) {
            const cleanSeg = seg.trim();
            if (cleanSeg) {
              finalSegmentsRef.current = [...finalSegmentsRef.current, cleanSeg];
              voiceDebugLog('final_transcript', { length: cleanSeg.length, confidence: bestConf });
            }
          } else {
            interim += seg;
          }
        }

        const cleanInterim = interim.trim();
        interimTextRef.current = cleanInterim;
        if (cleanInterim) {
          voiceDebugLog('interim_transcript', { length: cleanInterim.length });
        }

        const combinedFinal = finalSegmentsRef.current.join(' ').trim();
        const displayFull = [combinedFinal, cleanInterim].filter(Boolean).join(' ').trim();
        setInterimTranscript(cleanInterim);
        setTranscript(displayFull);
        if (displayFull) {
          setRecognizedText(displayFull);
        }

        if (combinedFinal && !cleanInterim) {
          scheduleAutoSubmit(combinedFinal, bestConf);
        }
      };

      recognition.onspeechend = () => {
        const candidate = finalSegmentsRef.current.join(' ').trim() || interimTextRef.current.trim();
        if (candidate) {
          scheduleAutoSubmit(candidate, null);
        }
      };

      recognition.onerror = (event) => {
        voiceDebugLog('recognition_error', { error: event.error });
        if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
          clearPendingAutoSubmit();
          setMicPermission('denied');
          setMicActive(false);
          setStatus('error');
          setErrorMsg(
            lang === 'ta' ? 'மைக்ரோஃபோன் அனுமதி மறுக்கப்பட்டது.' : 'Microphone permission denied.'
          );
          return;
        }

        if (event.error === 'no-speech') {
          // If interim/final speech was already captured before silence, submit it instead of failing!
          const captured = finalSegmentsRef.current.join(' ').trim() || interimTextRef.current.trim();
          if (captured.length >= 2) {
            if (!finalSegmentsRef.current.length) {
              finalSegmentsRef.current = [captured];
            }
            scheduleAutoSubmit(captured, null);
            return;
          }

          // Otherwise do NOT get stuck in waiting_confirmation; show friendly non-fatal message
          setMicActive(false);
          if (
            settingsRef.current.interactionMode === 'continuous' &&
            noSpeechRetriesRef.current < 1 &&
            voiceModeRef.current
          ) {
            noSpeechRetriesRef.current += 1;
            setStatus('listening_again');
            setTimeout(() => {
              if (voiceModeRef.current && startListeningRef.current) {
                startListeningRef.current();
              }
            }, 350);
            return;
          }
          setStatus('idle');
          setErrorMsg(
            lang === 'ta'
              ? 'குரல் கேட்கவில்லை. மைக் பட்டனைத் தட்டிப் பேசவும் அல்லது தட்டச்சு செய்யவும்.'
              : 'No speech detected. Tap the mic to speak again or type below.'
          );
          return;
        }

        clearPendingAutoSubmit();
        setMicActive(false);
        setStatus('error');
        setErrorMsg(
          lang === 'ta'
            ? `குரல் உணர்தல் நிறுத்தப்பட்டது (${event.error}). மீண்டும் முயற்சிக்கவும்.`
            : `Speech recognition error (${event.error}). Tap mic to retry.`
        );
      };

      recognition.onend = () => {
        voiceDebugLog('recognition_ended', { hasFinal: finalSegmentsRef.current.length > 0 });
        setMicActive(false);
        const candidate = finalSegmentsRef.current.join(' ').trim() || interimTextRef.current.trim();
        if (candidate && !silenceTimerRef.current && !isSubmittingRef.current) {
          if (!finalSegmentsRef.current.length) {
            finalSegmentsRef.current = [candidate];
          }
          scheduleAutoSubmit(candidate, null);
        } else if (!silenceTimerRef.current && !isSubmittingRef.current) {
          setStatus((prev) =>
            ['listening', 'speech_detected', 'waiting_finish'].includes(prev) ? 'idle' : prev
          );
        }
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      setMicActive(false);
      setStatus('error');
      setErrorMsg(err.message || 'Unable to start speech recognition');
    }
  }, [
    clearPendingAutoSubmit,
    lang,
    scheduleAutoSubmit,
    settings.audioProfile,
    settings.deviceId,
    settings.speechLangMode,
    stopAudioCapture,
    stopSpeaking,
    user,
  ]);

  startListeningRef.current = startListening;

  const toggleVoiceMode = useCallback(() => {
    setVoiceModeEnabled((prev) => {
      const next = !prev;
      if (next) {
        setPanelOpen(true);
      } else {
        stopAudioCapture();
        stopSpeaking();
      }
      return next;
    });
  }, [stopAudioCapture, stopSpeaking]);

  const clearHistory = useCallback(async () => {
    clearPendingAutoSubmit();
    finalSegmentsRef.current = [];
    interimTextRef.current = '';
    noSpeechRetriesRef.current = 0;
    setMessages([]);
    setTranscript('');
    setInterimTranscript('');
    setRecognizedText('');
    setActiveFormDraft(null);
    setPendingConfirmation(null);
    setLastAction(null);
    setErrorMsg('');
    setStatus('idle');
    try {
      await api.resetJarvisSession(sessionIdRef.current);
    } catch {
      // ignore
    }
  }, [clearPendingAutoSubmit]);

  return (
    <GlobalVoiceContext.Provider
      value={{
        voiceModeEnabled,
        toggleVoiceMode,
        panelOpen,
        setPanelOpen,
        status,
        transcript,
        setTranscript,
        interimTranscript,
        recognizedText,
        messages,
        activeFormDraft,
        pendingConfirmation,
        lastAction,
        lastListingRefreshTick,
        errorMsg,
        devices,
        micPermission,
        micActive,
        actualAudioSettings,
        audioMetrics,
        settings,
        updateSettings,
        startListening,
        stopListening: stopAudioCapture,
        stopSpeaking,
        cancelRequest,
        repeatLastResponse: () => speakResponse(lastSpokenRef.current),
        sendCommand,
        confirmPending: (ok) => sendCommand('', { confirm_action: ok }),
        clearHistory,
      }}
    >
      {children}
    </GlobalVoiceContext.Provider>
  );
}

export function useGlobalVoice() {
  return useContext(GlobalVoiceContext);
}
