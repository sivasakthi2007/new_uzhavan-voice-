import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Send, Stethoscope, Clock, History } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import { SupportEscalationDiagram } from '../../components/visual/WorkflowDiagrams';
import SupportNetworkPanel from '../../components/support/SupportNetworkPanel';
import { VERIFIED_SYMPTOM_GUIDES } from '../../data/visualCatalog';

export default function MySupportPage() {
  const { user, lang } = useAuth();
  const [cases, setCases] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [followupText, setFollowupText] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  const loadCases = async () => {
    if (!user?.farmer_id) return;
    setLoading(true);
    try {
      const list = await api.listCases({ farmer_id: user.farmer_id });
      setCases(list);
      if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCases();
  }, [user]);

  const activeCase = cases.find((c) => c.id === selectedId) || cases[0] || null;

  const handleFollowUp = async (e) => {
    e.preventDefault();
    if (!activeCase || !followupText.trim()) return;
    setSending(true);
    setError('');
    try {
      const updated = await api.addCaseUpdate(activeCase.id, {
        message: followupText.trim(),
        update_type: 'farmer_followup',
        is_internal: false,
      });
      setCases((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));
      setFollowupText('');
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-uzhavan-text">
            {lang === 'ta' ? 'என் உதவி வழக்குகள் (My Support)' : 'My Support Cases'}
          </h1>
          <p className="text-xs text-uzhavan-muted-strong">
            Track FPO and agricultural expert responses and submit follow-ups.
          </p>
        </div>
        <Link to="/farmer/memory" className="btn-secondary text-xs py-2 min-h-[38px]">
          <History className="h-4 w-4 text-uzhavan-primary" />
          <span>{lang === 'ta' ? 'பண்ணை நினைவகம்' : 'Farm Memory'}</span>
        </Link>
      </div>

      <SupportEscalationDiagram lang={lang} />

      <SupportNetworkPanel />

      {error && (
        <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-sm text-uzhavan-danger-text">{error}</div>
      )}

      {loading ? (
        <div className="card text-sm text-uzhavan-muted">Loading support cases...</div>
      ) : cases.length === 0 ? (
        <div className="card text-sm text-uzhavan-muted">
          No support cases yet. Speak in Vivasayi Kural and tap Refer to Expert to open a case.
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="card p-0 overflow-hidden self-start">
            <div className="px-4 py-2.5 border-b border-uzhavan-border bg-uzhavan-surface-low text-xs font-semibold text-uzhavan-text">
              Support Cases ({cases.length})
            </div>
            <div className="divide-y divide-uzhavan-border">
              {cases.map((cs) => (
                <button
                  key={cs.id}
                  type="button"
                  onClick={() => setSelectedId(cs.id)}
                  className={`w-full text-left p-3.5 transition-colors ${
                    activeCase?.id === cs.id ? 'bg-uzhavan-primary-container' : 'bg-white hover:bg-uzhavan-surface-low'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="mono-id text-uzhavan-primary">{cs.case_code}</span>
                    <StatusBadge status={cs.status} />
                  </div>
                  <div className="font-semibold text-sm text-uzhavan-text mt-1">{cs.problem_title}</div>
                  <div className="text-xs text-uzhavan-muted-strong mt-0.5">
                    {cs.crop_name} • {cs.created_at ? new Date(cs.created_at).toLocaleDateString() : ''}
                  </div>
                </button>
              ))}
            </div>
          </div>

          {activeCase && (
            <div className="lg:col-span-2 card space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-uzhavan-border pb-3">
                <div className="flex items-center gap-3 min-w-0">
                  {(() => {
                    const guide = VERIFIED_SYMPTOM_GUIDES.find((g) =>
                      (activeCase.crop_name || '').toLowerCase().includes(g.crop.toLowerCase())
                    );
                    return guide ? (
                      <img
                        src={guide.image}
                        alt={guide.titleEn}
                        className="h-14 w-16 rounded-lg object-cover border border-uzhavan-border shrink-0"
                      />
                    ) : null;
                  })()}
                  <div className="min-w-0">
                    <div className="mono-id text-uzhavan-primary">{activeCase.case_code}</div>
                    <h2 className="text-base font-semibold text-uzhavan-text">{activeCase.problem_title}</h2>
                    <p className="text-xs text-uzhavan-muted-strong">Crop: {activeCase.crop_name}</p>
                  </div>
                </div>
                <StatusBadge status={activeCase.status} />
              </div>

              <div className="card-tonal text-sm space-y-1.5">
                <div className="text-xs font-semibold text-uzhavan-muted-strong">Original Farmer Message</div>
                <p className="text-uzhavan-text">{activeCase.original_message}</p>
                {activeCase.verified_guidance_summary && (
                  <p className="text-xs text-uzhavan-primary pt-1.5 border-t border-uzhavan-border">
                    <strong>Verified Guidance:</strong> {activeCase.verified_guidance_summary}
                  </p>
                )}
              </div>

              {activeCase.assigned_experts?.length > 0 && (
                <div className="border-b border-uzhavan-border pb-3 text-xs space-y-1">
                  <div className="font-semibold text-uzhavan-primary flex items-center gap-1.5">
                    <Stethoscope className="h-4 w-4 shrink-0" />
                    <span>Assigned Agricultural Expert</span>
                  </div>
                  {activeCase.assigned_experts.map((ae) => (
                    <div key={ae.assignment_id} className="text-uzhavan-text">
                      <strong>{ae.expert_name}</strong> — {ae.specialization} ({ae.organization})
                    </div>
                  ))}
                </div>
              )}

              <div className="space-y-2">
                <h3 className="text-xs font-semibold text-uzhavan-muted-strong flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5 text-uzhavan-primary" />
                  <span>Case Timeline & Follow-ups</span>
                </h3>
                <ul className="divide-y divide-uzhavan-border max-h-72 overflow-y-auto">
                  {(activeCase.updates || []).map((u) => (
                    <li key={u.id} className="py-2.5 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-1 text-uzhavan-muted mb-1">
                        <span className="font-semibold text-uzhavan-text">
                          {u.author_name} ({u.author_role})
                        </span>
                        <span className="mono-id">
                          {u.created_at ? new Date(u.created_at).toLocaleDateString() : ''}
                        </span>
                      </div>
                      <p className="text-sm text-uzhavan-text">{u.message}</p>
                    </li>
                  ))}
                </ul>
              </div>

              <form onSubmit={handleFollowUp} className="pt-3 border-t border-uzhavan-border space-y-2">
                <label className="block text-xs font-semibold text-uzhavan-text">
                  {lang === 'ta' ? 'தொடர் தகவல் அனுப்பு (Submit Follow-up)' : 'Submit Follow-up Update'}
                </label>
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    required
                    className="input-field flex-1"
                    placeholder="e.g., Leaf yellowing reduced after draining standing water..."
                    value={followupText}
                    onChange={(e) => setFollowupText(e.target.value)}
                  />
                  <button type="submit" disabled={sending} className="btn-primary shrink-0">
                    <Send className="h-4 w-4" />
                    <span>{sending ? 'Sending...' : 'Send Follow-up'}</span>
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
