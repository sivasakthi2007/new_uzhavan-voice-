import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import {
  ArrowLeft,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Pencil,
  Send,
  RotateCcw,
  BookmarkCheck,
  UserCheck,
  BookOpen,
  ExternalLink,
  Keyboard,
  AlertCircle,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { useVoiceAssistant } from '../../hooks/useVoiceAssistant';
import VisualCategoryTile from '../../components/visual/VisualCategoryTile';
import { SupportEscalationDiagram } from '../../components/visual/WorkflowDiagrams';
import { VERIFIED_SYMPTOM_GUIDES } from '../../data/visualCatalog';

const STATE_BADGE = {
  Ready: 'bg-uzhavan-primary-container text-uzhavan-on-primary-container',
  Listening: 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container',
  Processing: 'bg-uzhavan-surface-low text-uzhavan-text',
  Clarification: 'bg-uzhavan-yellow-soft text-uzhavan-yellow-text',
  Response: 'bg-uzhavan-primary-container text-uzhavan-on-primary-container',
  'Unable to understand': 'bg-uzhavan-danger-soft text-uzhavan-danger-text',
};

export default function VivasayiKuralPage() {
  const { user, lang, isOnline } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const [conversationId, setConversationId] = useState(
    searchParams.get('conv') ? Number(searchParams.get('conv')) : null
  );
  const [messages, setMessages] = useState([]);
  const [latestTurn, setLatestTurn] = useState(null);
  const [extractedEntities, setExtractedEntities] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [savingCase, setSavingCase] = useState(false);
  const [savingMemory, setSavingMemory] = useState(false);
  const [memorySaved, setMemorySaved] = useState(false);
  const [createdCase, setCreatedCase] = useState(null);
  const [showTextEditor, setShowTextEditor] = useState(true);
  const [error, setError] = useState('');
  const [transcriptBeforeEdit, setTranscriptBeforeEdit] = useState('');
  const [selectedGuide, setSelectedGuide] = useState(null);

  const voice = useVoiceAssistant({ isOnline, lang });

  useEffect(() => {
    const promptParam = searchParams.get('prompt');
    if (promptParam && !voice.transcript) {
      voice.setTranscript(promptParam);
    }
  }, [searchParams]);

  useEffect(() => {
    const convParam = searchParams.get('conv');
    if (convParam) {
      const cid = Number(convParam);
      setConversationId(cid);
      api
        .getConversation(cid)
        .then((data) => {
          setMessages(data.messages || []);
          setExtractedEntities(data.extracted_entities || {});
          const lastAssistant = [...(data.messages || [])].reverse().find((m) => m.sender === 'assistant');
          if (lastAssistant) {
            setLatestTurn({
              safety_structure: lastAssistant.safety_payload,
              citations: lastAssistant.citations || [],
              offer_expert_support: Boolean(lastAssistant.citations?.length),
            });
            voice.setVoiceState('Response');
          }
        })
        .catch(() => {});
    }
  }, [searchParams]);

  useEffect(() => {
    if (voice.voiceState === 'Processing' && voice.transcript) {
      setTranscriptBeforeEdit(voice.transcript);
    }
  }, [voice.voiceState, voice.transcript]);

  const handleSend = async (overrideMessage = null) => {
    const textToSend = (overrideMessage !== null ? overrideMessage : voice.transcript).trim();
    if (!textToSend || !user?.farmer_id) return;

    if (!isOnline) {
      voice.setVoiceState('Unable to understand');
      setError('Connection is offline. Please reconnect to submit.');
      return;
    }

    setError('');
    setSubmitting(true);
    setMemorySaved(false);
    voice.setVoiceState('Processing');

    try {
      const correctedFrom =
        transcriptBeforeEdit && transcriptBeforeEdit !== textToSend ? transcriptBeforeEdit : null;

      const res = await api.sendConversationTurn({
        message: textToSend,
        farmer_id: user.farmer_id,
        conversation_id: conversationId,
        transcript_corrected_from: correctedFrom,
        input_mode: correctedFrom || transcriptBeforeEdit ? 'voice' : 'text',
      });

      setConversationId(res.conversation_id);
      setSearchParams({ conv: String(res.conversation_id) }, { replace: true });
      setExtractedEntities(res.extracted_entities || {});
      setLatestTurn(res);

      const convDetail = await api.getConversation(res.conversation_id);
      setMessages(convDetail.messages || []);

      voice.setTranscript('');
      setTranscriptBeforeEdit('');

      if (res.nlp?.decision_tier === 'low' || res.nlp?.semantic_intent === 'UNKNOWN_INTENT') {
        voice.setVoiceState('Unable to understand');
      } else if (res.nlp?.next_action === 'ask_clarification') {
        voice.setVoiceState('Clarification');
      } else {
        voice.setVoiceState('Response');
      }
    } catch (err) {
      setError(err.message);
      voice.setVoiceState('Unable to understand');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveToMemory = async () => {
    if (!user?.farmer_id || messages.length === 0) return;
    setSavingMemory(true);
    try {
      await api.saveMemoryNote({
        farmer_id: user.farmer_id,
        entity_type: 'crop_observation',
        title: extractedEntities.crop_name
          ? `${extractedEntities.crop_name} consultation`
          : 'Vivasayi Kural consultation',
        details: extractedEntities,
      });
      setMemorySaved(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingMemory(false);
    }
  };

  const handleSaveSupportCase = async () => {
    if (!user?.farmer_id || messages.length === 0) return;
    setSavingCase(true);
    setError('');
    try {
      const firstFarmerMsg = messages.find((m) => m.sender === 'farmer')?.original_text || 'Crop support request';
      const cropName = extractedEntities.crop_name || 'Paddy';
      const symptoms = extractedEntities.reported_symptoms || [];
      const followUps = {};
      if (extractedEntities.crop_age) followUps.crop_age = extractedEntities.crop_age;
      if (extractedEntities.symptom_duration) followUps.symptom_duration = extractedEntities.symptom_duration;
      if (extractedEntities.symptom_distribution) {
        followUps.symptom_distribution = extractedEntities.symptom_distribution;
      }

      const guidanceSummary =
        latestTurn?.safety_structure?.verified_guidance?.join(' ') ||
        'Submitted from Vivasayi Kural for FPO expert inspection.';

      const created = await api.createCase({
        farmer_id: user.farmer_id,
        conversation_id: conversationId,
        crop_name: cropName,
        problem_title: `${cropName}: ${symptoms.join(', ') || firstFarmerMsg.slice(0, 70)}`,
        original_message: firstFarmerMsg,
        transcript: firstFarmerMsg,
        normalized_summary: messages.find((m) => m.sender === 'farmer')?.normalized_text || firstFarmerMsg,
        extracted_details: extractedEntities,
        symptoms,
        follow_up_answers: followUps,
        verified_guidance_summary: guidanceSummary,
        requires_expert: true,
        priority: 'high',
      });
      setCreatedCase(created);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingCase(false);
    }
  };

  const startNewConversation = () => {
    setConversationId(null);
    setMessages([]);
    setLatestTurn(null);
    setExtractedEntities({});
    setCreatedCase(null);
    setMemorySaved(false);
    setSearchParams({}, { replace: true });
    voice.setVoiceState('Ready');
  };

  const isListening = voice.voiceState === 'Listening';
  const lastAssistantMsg = [...messages].reverse().find((m) => m.sender === 'assistant');
  const activeClarificationField = latestTurn?.nlp?.clarification_field;

  const quickChips =
    activeClarificationField === 'symptom_distribution'
      ? ['சில செடிகளில் மட்டும்', 'எல்லா செடிகளிலும்']
      : activeClarificationField === 'crop_name'
      ? ['நெல்', 'வாழை', 'தக்காளி', 'நிலக்கடலை']
      : activeClarificationField === 'crop_age'
      ? ['35 நாட்கள்', 'மூணு நாள்', '2 வாரங்கள்']
      : [];

  return (
    <div className="space-y-5">
      {/* Contextual Task Header */}
      <div className="card py-3 px-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <Link
            to="/farmer/home"
            aria-label="Back to Farmer Home"
            className="inline-flex items-center justify-center w-9 h-9 rounded-full hover:bg-uzhavan-surface-low text-uzhavan-text shrink-0"
          >
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <div className="min-w-0">
            <h1 className="text-base font-semibold text-uzhavan-text truncate">
              {lang === 'ta' ? 'விவசாயி குரல்' : 'Vivasayi Kural'}
            </h1>
            <p className="text-xs text-uzhavan-primary font-medium truncate">
              {extractedEntities.crop_name
                ? `${extractedEntities.crop_name}${
                    extractedEntities.crop_age || extractedEntities.symptom_duration
                      ? ` • ${extractedEntities.crop_age || extractedEntities.symptom_duration}`
                      : ''
                  }`
                : lang === 'ta'
                ? 'தமிழ் & Tanglish குரல் ஆலோசனை'
                : 'Tamil & Tanglish Voice Assistant'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
              STATE_BADGE[voice.voiceState] || STATE_BADGE.Ready
            }`}
          >
            <span className="h-2 w-2 rounded-full bg-current opacity-80" />
            <span>{voice.voiceState}</span>
          </span>
          {conversationId && (
            <button
              type="button"
              onClick={startNewConversation}
              className="inline-flex items-center justify-center w-9 h-9 rounded-full border border-uzhavan-border bg-white text-uzhavan-muted-strong hover:bg-uzhavan-surface-low"
              title="New conversation"
              aria-label="New conversation"
            >
              <RotateCcw className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      {/* Error / Mic Permission Banner */}
      {(voice.errorDetail || error) && (
        <div className="rounded-xl bg-uzhavan-danger-soft p-3.5 text-xs text-uzhavan-danger-text flex items-start gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{error || voice.errorDetail}</span>
        </div>
      )}

      {/* Spacious Conversation Stream */}
      <div className="space-y-4">
        {messages.length === 0 ? (
          <div className="space-y-4">
            <div className="card text-center py-6 space-y-3">
              <p className="text-base font-semibold text-uzhavan-text">
                {lang === 'ta'
                  ? 'உங்கள் பயிர் பிரச்சனையைக் குரலிலோ எழுத்திலோ சொல்லுங்கள்.'
                  : 'Speak or type your crop issue in Tamil or Tanglish.'}
              </p>
              <div className="flex flex-wrap justify-center gap-2 pt-1">
                {['En nel payir yellow ah maaruthu.', 'என் நெல் பயிர் மஞ்சளா மாறுது'].map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => voice.setTranscript(sample)}
                    className="rounded-full border border-uzhavan-border bg-uzhavan-surface-low px-3.5 py-2 text-xs font-medium text-uzhavan-text hover:bg-uzhavan-primary-container"
                  >
                    {sample}
                  </button>
                ))}
              </div>
            </div>

            {/* Verified Crop Symptom Reference Plates (TNAU / ICAR) */}
            <section className="space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xs font-semibold text-uzhavan-muted-strong">
                  {lang === 'ta'
                    ? 'அங்கீகரிக்கப்பட்ட பயிர் நோய் அறிகுறிகள் (TNAU படம்)'
                    : 'Verified Crop Symptom Reference (Tap to Check)'}
                </h2>
                <span className="text-[11px] text-uzhavan-primary font-medium">TNAU / ICAR Verified</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {VERIFIED_SYMPTOM_GUIDES.map((g) => (
                  <VisualCategoryTile
                    key={g.docCode}
                    image={g.image}
                    title={lang === 'ta' ? g.titleTa : g.titleEn}
                    subtitle={lang === 'ta' ? g.descTa : g.descEn}
                    badge={g.crop}
                    selected={selectedGuide?.docCode === g.docCode}
                    onClick={() => setSelectedGuide(selectedGuide?.docCode === g.docCode ? null : g)}
                  />
                ))}
              </div>

              {selectedGuide && (
                <div className="card space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <img
                        src={selectedGuide.image}
                        alt={selectedGuide.titleEn}
                        className="h-16 w-20 rounded-lg object-cover border border-uzhavan-border shrink-0"
                      />
                      <div className="min-w-0">
                        <div className="mono-id text-uzhavan-primary">{selectedGuide.docCode} • {selectedGuide.sourceOrg}</div>
                        <h3 className="text-base font-semibold text-uzhavan-text">
                          {lang === 'ta' ? selectedGuide.titleTa : selectedGuide.titleEn}
                        </h3>
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={submitting}
                      onClick={() => handleSend(selectedGuide.voicePrompt)}
                      className="btn-primary text-xs py-2 min-h-[38px] shrink-0"
                    >
                      {lang === 'ta' ? 'குரல் ஆலோசனை தொடங்கு' : 'Start Guided Diagnosis'}
                    </button>
                  </div>
                  <ul className="list-disc pl-5 text-xs text-uzhavan-text space-y-1">
                    {(lang === 'ta' ? selectedGuide.verifiedStepsTa : selectedGuide.verifiedStepsEn).map((step) => (
                      <li key={step}>{step}</li>
                    ))}
                  </ul>
                </div>
              )}
            </section>

            <SupportEscalationDiagram lang={lang} />
          </div>
        ) : (
          messages.map((m, idx) => {
            const isFarmer = m.sender === 'farmer';
            const isLastAssistant = !isFarmer && idx === messages.length - 1;
            const isClarification = isLastAssistant && latestTurn?.nlp?.next_action === 'ask_clarification';

            if (isFarmer) {
              return (
                <div key={m.id} className="flex flex-col items-end gap-1">
                  <div className="max-w-[90%] bg-uzhavan-primary text-white rounded-xl rounded-tr-sm px-4 py-3.5 space-y-2">
                    <p className="text-base leading-relaxed">{m.original_text}</p>
                    <div className="flex justify-end">
                      <button
                        type="button"
                        onClick={() => {
                          voice.setTranscript(m.original_text);
                          setShowTextEditor(true);
                        }}
                        className="inline-flex items-center gap-1 rounded bg-uzhavan-primary-hover px-2 py-0.5 text-xs font-semibold text-white"
                      >
                        <Pencil className="h-3 w-3" />
                        <span>திருத்து</span>
                      </button>
                    </div>
                  </div>
                </div>
              );
            }

            if (isClarification) {
              return (
                <div key={m.id} className="flex flex-col items-start gap-2">
                  <span className="text-xs font-semibold text-uzhavan-primary">விவசாயி குரல் • கேள்வி</span>
                  <div className="w-full card space-y-4">
                    <p className="text-lg font-semibold text-uzhavan-text leading-relaxed whitespace-pre-line">
                      {m.original_text}
                    </p>

                    <button
                      type="button"
                      onClick={() => voice.speakText(m.original_text)}
                      className="w-full sm:w-auto inline-flex items-center gap-2.5 rounded-lg bg-uzhavan-primary-container px-3.5 py-2 text-xs font-semibold text-uzhavan-on-primary-container hover:bg-uzhavan-leaf-soft"
                    >
                      <Volume2 className="h-4 w-4 text-uzhavan-primary" />
                      <span>தமிழில் கேட்கவும்</span>
                    </button>

                    {quickChips.length > 0 && (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        {quickChips.map((chip) => (
                          <button
                            key={chip}
                            type="button"
                            disabled={submitting}
                            onClick={() => handleSend(chip)}
                            className="min-h-[48px] px-4 py-2.5 rounded-lg bg-uzhavan-surface-low text-left text-sm font-semibold text-uzhavan-text hover:bg-uzhavan-primary-container transition-colors"
                          >
                            {chip}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              );
            }

            return (
              <div key={m.id} className="flex flex-col items-start gap-1">
                <div className="max-w-[92%] bg-uzhavan-surface-low rounded-xl rounded-tl-sm px-4 py-3.5 space-y-2.5">
                  <p className="text-base text-uzhavan-text whitespace-pre-line leading-relaxed">{m.original_text}</p>
                  <div className="flex items-center gap-2.5">
                    <button
                      type="button"
                      onClick={() => voice.speakText(m.original_text)}
                      className="inline-flex items-center gap-1.5 rounded-full bg-uzhavan-primary px-3 py-1.5 text-xs font-semibold text-white"
                    >
                      <Volume2 className="h-3.5 w-3.5" />
                      <span>தமிழில் கேட்கவும்</span>
                    </button>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Extracted Context Summary (Plain-language, no fake confidence numbers) */}
      {Object.keys(extractedEntities).length > 0 && (
        <div className="card-tonal space-y-1.5">
          <div className="text-xs font-semibold text-uzhavan-muted-strong">
            {lang === 'ta' ? 'அமைப்பு புரிந்துகொண்ட விவரம்' : 'Understood Farm Details'}
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            {Object.entries(extractedEntities).map(([k, v]) =>
              v && (!Array.isArray(v) || v.length > 0) && typeof v !== 'object' ? (
                <span key={k} className="rounded-full bg-white border border-uzhavan-border px-3 py-1">
                  <span className="text-uzhavan-muted">{k.replace('_', ' ')}:</span>{' '}
                  <strong className="text-uzhavan-text">{String(v)}</strong>
                </span>
              ) : Array.isArray(v) && v.length > 0 ? (
                <span key={k} className="rounded-full bg-white border border-uzhavan-border px-3 py-1">
                  <span className="text-uzhavan-muted">{k.replace('_', ' ')}:</span>{' '}
                  <strong className="text-uzhavan-text">{v.join(', ')}</strong>
                </span>
              ) : null
            )}
          </div>
        </div>
      )}

      {/* Verified Sources & Agricultural Safety */}
      {latestTurn?.citations?.length > 0 && (
        <div className="card space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-uzhavan-text">
            <BookOpen className="h-4 w-4 text-uzhavan-primary" />
            <span>Verified Agricultural Guidance (TNAU / ICAR)</span>
          </div>
          <div className="divide-y divide-uzhavan-border text-xs">
            {latestTurn.citations.map((cit) => (
              <div key={cit.doc_code} className="py-2.5 first:pt-0 last:pb-0 space-y-1">
                <div className="font-semibold text-uzhavan-text">{cit.title}</div>
                <div className="text-uzhavan-muted">
                  {cit.issuing_organization} • {cit.publication_date}
                </div>
                <p className="text-uzhavan-text">{cit.excerpt}</p>
                <a
                  href={cit.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-uzhavan-primary font-semibold hover:underline"
                >
                  Source Reference <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            ))}
          </div>
          {latestTurn.safety_structure?.safety_disclaimer && (
            <p className="text-xs text-uzhavan-muted pt-2 border-t border-uzhavan-border">
              {latestTurn.safety_structure.safety_disclaimer}
            </p>
          )}
        </div>
      )}

      {/* Save to Farm Memory & Expert Referral Actions */}
      {messages.length > 0 && (
        <div className="card flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="space-y-0.5">
            <h2 className="text-sm font-semibold text-uzhavan-text">
              {lang === 'ta' ? 'பண்ணை நினைவகம் & நிபுணர் உதவி' : 'Save & Expert Support'}
            </h2>
            <p className="text-xs text-uzhavan-muted-strong">
              Save this consultation to Farm Memory or refer to an FPO agricultural expert.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={savingMemory || memorySaved}
              onClick={handleSaveToMemory}
              className="btn-secondary"
            >
              <BookmarkCheck className="h-4 w-4 text-uzhavan-primary" />
              <span>{memorySaved ? 'Saved to Farm Memory' : 'Save to Farm Memory'}</span>
            </button>

            {createdCase ? (
              <button type="button" onClick={() => navigate('/farmer/support')} className="btn-primary">
                <UserCheck className="h-4 w-4" />
                <span>Saved ({createdCase.case_code})</span>
              </button>
            ) : (
              <button
                type="button"
                disabled={savingCase}
                onClick={handleSaveSupportCase}
                className="btn-primary"
              >
                <UserCheck className="h-4 w-4" />
                <span>{savingCase ? 'Saving Case...' : 'Refer to Expert'}</span>
              </button>
            )}
          </div>
        </div>
      )}

      {/* Editable Transcript Input + Voice Control Dock */}
      <div className="card space-y-3">
        {showTextEditor && (
          <div className="space-y-1.5">
            <label className="block text-xs font-semibold text-uzhavan-muted-strong">
              {lang === 'ta'
                ? 'பேச்சு உரை / எழுத்து (தேவைப்பட்டால் திருத்தி அனுப்பவும்)'
                : 'Recognized Speech Transcript (editable)'}
            </label>
            <div className="flex flex-col sm:flex-row gap-2">
              <textarea
                rows={2}
                value={voice.transcript}
                onChange={(e) => voice.setTranscript(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    if (voice.transcript.trim() && !submitting) handleSend();
                  }
                }}
                placeholder={
                  lang === 'ta'
                    ? 'தமிழ் அல்லது Tanglish-ல் பேசவும் / தட்டச்சு செய்யவும்...'
                    : 'Speak or type in Tamil or Tanglish...'
                }
                className="input-field flex-1 resize-none"
              />
              <button
                type="button"
                disabled={!voice.transcript.trim() || submitting}
                onClick={() => handleSend()}
                className="btn-subtle-accent shrink-0 px-5"
              >
                <Send className="h-4 w-4" />
                <span>{submitting ? 'Sending...' : 'Confirm'}</span>
              </button>
            </div>
          </div>
        )}

        <div className="flex items-center justify-between gap-3 pt-1">
          <button
            type="button"
            disabled={!lastAssistantMsg}
            onClick={() =>
              voice.voiceState === 'Response' && typeof window !== 'undefined' && window.speechSynthesis?.speaking
                ? voice.stopSpeaking()
                : lastAssistantMsg && voice.speakText(lastAssistantMsg.original_text)
            }
            aria-label="Listen to response"
            className="inline-flex items-center justify-center w-12 h-12 shrink-0 rounded-full bg-uzhavan-surface-low text-uzhavan-text hover:bg-uzhavan-primary-container disabled:opacity-40"
            title="Listen to response"
          >
            {typeof window !== 'undefined' && window.speechSynthesis?.speaking ? (
              <VolumeX className="h-5 w-5" />
            ) : (
              <Volume2 className="h-5 w-5" />
            )}
          </button>

          <button
            type="button"
            disabled={submitting}
            onClick={isListening ? voice.stopListening : voice.startListening}
            aria-label={isListening ? 'Stop listening' : 'Tap to speak answer'}
            className={`flex-1 inline-flex items-center justify-center gap-2 min-h-[52px] px-5 py-2.5 rounded-full font-semibold text-sm transition-colors ${
              isListening
                ? 'bg-uzhavan-danger text-white'
                : 'bg-uzhavan-primary text-white hover:bg-uzhavan-primary-hover'
            }`}
          >
            {isListening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
            <span>
              {isListening
                ? lang === 'ta'
                  ? 'நிறுத்து'
                  : 'Stop'
                : lang === 'ta'
                ? 'பேசவும்'
                : 'Speak'}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setShowTextEditor((prev) => !prev)}
            aria-label="Toggle text editor"
            className="inline-flex items-center justify-center w-12 h-12 shrink-0 rounded-full bg-uzhavan-surface-low text-uzhavan-text hover:bg-uzhavan-primary-container"
            title="Edit or type text"
          >
            <Keyboard className="h-5 w-5" />
          </button>
        </div>
      </div>
    </div>
  );
}
