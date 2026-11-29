import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../services/api';

/**
 * 6 clear voice assistant states:
 * Ready | Listening | Processing | Clarification | Response | Unable to understand
 */
export function useVoiceAssistant({ isOnline, lang = 'ta' }) {
  const [voiceState, setVoiceState] = useState('Ready');
  const [capabilities, setCapabilities] = useState(null);
  const [transcript, setTranscript] = useState('');
  const [errorDetail, setErrorDetail] = useState('');
  const recognitionRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);

  useEffect(() => {
    api.getVoiceCapabilities().then(setCapabilities).catch(() => {});
  }, []);

  const stopSpeaking = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setVoiceState('Response');
  }, []);

  const speakText = useCallback(
    async (text, nextStateAfter = 'Response') => {
      if (!text) return;
      setVoiceState('Response');

      if (capabilities?.tts?.remote_endpoint_active) {
        try {
          const res = await api.synthesizeSpeech(text, lang === 'en' ? 'en' : 'ta');
          if (res.success && res.audio_base64) {
            const audio = new Audio(`data:${res.content_type};base64,${res.audio_base64}`);
            audio.onended = () => setVoiceState(nextStateAfter);
            audio.onerror = () => setVoiceState(nextStateAfter);
            await audio.play();
            return;
          }
        } catch {
          // fall through to browser synthesis fallback
        }
      }

      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = lang === 'en' ? 'en-IN' : 'ta-IN';
        utter.rate = 0.95;
        utter.onend = () => setVoiceState(nextStateAfter);
        utter.onerror = () => setVoiceState(nextStateAfter);
        window.speechSynthesis.speak(utter);
      } else {
        setVoiceState(nextStateAfter);
      }
    },
    [capabilities, lang]
  );

  const startListening = useCallback(async () => {
    setErrorDetail('');
    if (!isOnline) {
      setVoiceState('Unable to understand');
      setErrorDetail('Connection is unavailable. Please type your Tamil or Tanglish message below.');
      return;
    }

    if (capabilities?.asr?.remote_endpoint_active && navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const recorder = new MediaRecorder(stream);
        chunksRef.current = [];
        recorder.ondataavailable = (e) => {
          if (e.data.size > 0) chunksRef.current.push(e.data);
        };
        recorder.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop());
          setVoiceState('Processing');
          try {
            const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
            const fd = new FormData();
            fd.append('audio', blob, 'farmer-voice.webm');
            const res = await api.transcribeAudio(fd);
            if (res.success && res.transcript) {
              setTranscript(res.transcript);
              setVoiceState('Ready');
            } else {
              setVoiceState('Unable to understand');
              setErrorDetail(res.message || 'Could not transcribe audio. Please speak again or type below.');
            }
          } catch (err) {
            setVoiceState('Unable to understand');
            setErrorDetail(err.message || 'Unable to connect to speech transcription service.');
          }
        };
        mediaRecorderRef.current = recorder;
        recorder.start();
        setVoiceState('Listening');
        return;
      } catch (err) {
        if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
          setVoiceState('Unable to understand');
          setErrorDetail('Microphone permission was denied. Allow mic access or type below.');
          return;
        }
      }
    }

    const SpeechRecognition =
      typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);

    if (!SpeechRecognition) {
      setVoiceState('Ready');
      setErrorDetail(
        'Browser speech recognition is unavailable here and remote Tamil ASR is not configured. Please type in Tamil or Tanglish below.'
      );
      return;
    }

    try {
      const recognition = new SpeechRecognition();
      recognition.lang = lang === 'en' ? 'en-IN' : 'ta-IN';
      recognition.interimResults = true;
      recognition.continuous = false;

      recognition.onstart = () => setVoiceState('Listening');

      recognition.onresult = (event) => {
        setVoiceState('Processing');
        let text = '';
        for (let i = 0; i < event.results.length; i += 1) {
          text += event.results[i][0].transcript;
        }
        setTranscript(text.trim());
      };

      recognition.onerror = (event) => {
        setVoiceState('Unable to understand');
        if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
          setErrorDetail('Microphone permission denied. Enable mic access or type in Tamil/Tanglish.');
        } else {
          setErrorDetail(`Speech not captured (${event.error}). Please speak again or type below.`);
        }
      };

      recognition.onend = () => {
        setVoiceState((prev) => (prev === 'Listening' || prev === 'Processing' ? 'Ready' : prev));
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      setVoiceState('Unable to understand');
      setErrorDetail(err.message || 'Could not start speech recognition.');
    }
  }, [capabilities, isOnline, lang]);

  const stopListening = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop();
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
    }
    setVoiceState((prev) => (prev === 'Listening' ? 'Processing' : prev));
  }, []);

  return {
    voiceState,
    setVoiceState,
    capabilities,
    transcript,
    setTranscript,
    errorDetail,
    setErrorDetail,
    startListening,
    stopListening,
    speakText,
    stopSpeaking,
  };
}
