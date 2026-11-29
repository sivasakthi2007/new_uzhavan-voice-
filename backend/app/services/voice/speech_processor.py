"""Speech input processing layer supporting N-best ASR hypotheses, word confidence, and uncertainty flags."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SpeechWordToken:
    word: str
    confidence: Optional[float] = None
    start_sec: Optional[float] = None
    end_sec: Optional[float] = None


@dataclass
class SpeechHypothesis:
    transcript: str
    confidence: Optional[float] = None
    language: Optional[str] = None
    words: List[SpeechWordToken] = field(default_factory=list)


@dataclass
class ProcessedSpeechInput:
    original_transcript: str
    asr_agreement_score: float
    mean_word_confidence: Optional[float]
    detected_language: Optional[str]
    uncertain_words: List[Dict[str, Any]]
    requires_asr_confirmation: bool
    confirmation_prompt_ta: Optional[str]
    hypotheses_count: int


class SpeechRecognitionProcessor:
    """
    Processes ASR outputs gracefully whether the provider returns a single transcript
    or rich N-best hypotheses + word-level confidences + timestamps.
    Never silently replaces an uncertain word with a guessed agricultural term.
    """

    LOW_WORD_CONFIDENCE_THRESHOLD = 0.60

    def process(
        self,
        transcript: str,
        hypotheses: Optional[List[Dict[str, Any]]] = None,
        word_confidences: Optional[List[Dict[str, Any]]] = None,
        detected_language: Optional[str] = None,
    ) -> ProcessedSpeechInput:
        raw_text = (transcript or "").strip()
        parsed_hyps: List[SpeechHypothesis] = []

        if hypotheses:
            for h in hypotheses:
                t = (h.get("transcript") or h.get("text") or "").strip()
                if t:
                    parsed_hyps.append(
                        SpeechHypothesis(
                            transcript=t,
                            confidence=h.get("confidence"),
                            language=h.get("language"),
                        )
                    )

        if not parsed_hyps and raw_text:
            parsed_hyps.append(SpeechHypothesis(transcript=raw_text, language=detected_language))

        primary = parsed_hyps[0].transcript if parsed_hyps else raw_text

        # Agreement across N-best hypotheses (1.0 when single transcript is returned)
        agreement = 1.0
        if len(parsed_hyps) > 1:
            base_tokens = set(primary.lower().split())
            if base_tokens:
                overlaps = []
                for h in parsed_hyps[1:4]:
                    other_tokens = set(h.transcript.lower().split())
                    union = base_tokens | other_tokens
                    overlaps.append(len(base_tokens & other_tokens) / max(1, len(union)))
                agreement = round(sum(overlaps) / len(overlaps), 4)

        # Evaluate word-level confidence if exposed by ASR provider
        uncertain_words: List[Dict[str, Any]] = []
        conf_values: List[float] = []
        if word_confidences:
            for item in word_confidences:
                word = str(item.get("word") or "").strip()
                conf = item.get("confidence")
                if conf is not None:
                    conf_f = float(conf)
                    conf_values.append(conf_f)
                    if word and conf_f < self.LOW_WORD_CONFIDENCE_THRESHOLD:
                        uncertain_words.append(
                            {
                                "word": word,
                                "confidence": round(conf_f, 3),
                                "start_sec": item.get("start_sec"),
                                "end_sec": item.get("end_sec"),
                            }
                        )

        mean_conf = round(sum(conf_values) / len(conf_values), 4) if conf_values else None
        # Also mark low agreement across N-best when multiple divergent hypotheses exist
        low_asr = bool(uncertain_words) or (mean_conf is not None and mean_conf < 0.55) or (
            len(parsed_hyps) > 1 and agreement < 0.45
        )

        confirm_prompt = None
        if uncertain_words:
            words_str = ", ".join(f"'{u['word']}'" for u in uncertain_words[:3])
            confirm_prompt = (
                f"நீங்கள் சொன்ன {words_str} என்ற சொல்லைச் சரியாகப் புரிந்துகொள்ள முடியவில்லை. "
                "அதைச் சற்றுத் தெளிவாக உறுதிப்படுத்த முடியுமா?"
            )
        elif low_asr:
            confirm_prompt = (
                "நீங்கள் சொன்னதைச் சரியாகப் புரிந்துகொள்ள முடியவில்லை. "
                "இன்னொரு முறை மெதுவாகச் சொல்ல முடியுமா?"
            )

        return ProcessedSpeechInput(
            original_transcript=primary,
            asr_agreement_score=agreement,
            mean_word_confidence=mean_conf,
            detected_language=detected_language or (parsed_hyps[0].language if parsed_hyps else None),
            uncertain_words=uncertain_words,
            requires_asr_confirmation=low_asr,
            confirmation_prompt_ta=confirm_prompt,
            hypotheses_count=len(parsed_hyps),
        )
