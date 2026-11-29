/**
 * Optional Tamil voice guidance for farmers with limited reading ability.
 * Uses browser speechSynthesis safely and fails silently where speech output is unsupported.
 */
export function speakTamilCue(text) {
  if (!text || typeof window === 'undefined' || !('speechSynthesis' in window)) {
    return;
  }
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = 'ta-IN';
    utter.rate = 0.92;
    window.speechSynthesis.speak(utter);
  } catch {
    // Silent no-op when audio device is unavailable
  }
}
