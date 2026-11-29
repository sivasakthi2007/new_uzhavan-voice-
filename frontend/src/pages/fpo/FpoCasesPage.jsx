import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, Clock } from 'lucide-react';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import { VERIFIED_SYMPTOM_GUIDES } from '../../data/visualCatalog';

const STATUSES = ['All', 'New', 'Under Review', 'Assigned', 'Waiting for Farmer', 'Resolved'];

export default function FpoCasesPage() {
  const [cases, setCases] = useState([]);
  const [experts, setExperts] = useState([]);
  const [statusFilter, setStatusFilter] = useState('All');
  const [search, setSearch] = useState('');
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(true);

  const [assignExpertId, setAssignExpertId] = useState('');
  const [assignNotes, setAssignNotes] = useState('');
  const [noteMessage, setNoteMessage] = useState('');
  const [isInternal, setIsInternal] = useState(true);
  const [newStatus, setNewStatus] = useState('Assigned');
  const [feedbackMsg, setFeedbackMsg] = useState('');

  const loadData = async () => {
    setLoading(true);
    try {
      const [caseList, expList] = await Promise.all([
        api.listCases({ status: statusFilter, search: search || undefined }),
        api.listExperts(),
      ]);
      setCases(caseList);
      setExperts(expList);
      if (expList.length > 0 && !assignExpertId) setAssignExpertId(String(expList[0].id));
      if (caseList.length > 0 && !selectedId) setSelectedId(caseList[0].id);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [statusFilter]);

  const activeCase = cases.find((c) => c.id === selectedId) || cases[0] || null;

  useEffect(() => {
    if (activeCase) {
      setNewStatus(activeCase.status);
    }
  }, [activeCase?.id]);

  const refreshSelected = (updated) => {
    setCases((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));
    setSelectedId(updated.id);
  };

  const handleAssignAndSave = async (e) => {
    e.preventDefault();
    if (!activeCase || !assignExpertId) return;
    let updated = await api.assignExpert(activeCase.id, {
      expert_id: Number(assignExpertId),
      assignment_notes: assignNotes || 'Assigned via FPO Console.',
      update_status_to: newStatus === 'Under Review' ? 'Under Review' : 'Assigned',
    });
    if (newStatus && newStatus !== updated.status) {
      updated = await api.updateCase(activeCase.id, { status: newStatus });
    }
    if (noteMessage.trim()) {
      updated = await api.addCaseUpdate(activeCase.id, {
        message: noteMessage.trim(),
        update_type: isInternal ? 'internal_note' : 'expert_advice',
        is_internal: isInternal,
      });
      setNoteMessage('');
    }
    setAssignNotes('');
    refreshSelected(updated);
    setFeedbackMsg('Expert assignment and case update saved.');
  };

  const handleStatusOnly = async () => {
    if (!activeCase) return;
    let updated = await api.updateCase(activeCase.id, { status: newStatus });
    if (noteMessage.trim()) {
      updated = await api.addCaseUpdate(activeCase.id, {
        message: noteMessage.trim(),
        update_type: isInternal ? 'internal_note' : 'expert_advice',
        is_internal: isInternal,
      });
      setNoteMessage('');
    }
    refreshSelected(updated);
    setFeedbackMsg(`Case updated (${newStatus}).`);
  };

  return (
    <div className="space-y-6">
      {/* Section Switcher + Search & Filter */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold text-uzhavan-text">Support & Experts</h1>
          <div className="inline-flex rounded-lg border border-uzhavan-border bg-white p-0.5">
            <Link
              to="/fpo/cases"
              className="rounded-md bg-uzhavan-primary-container px-3 py-1.5 text-xs font-semibold text-uzhavan-on-primary-container"
            >
              Support Cases ({cases.length})
            </Link>
            <Link
              to="/fpo/experts"
              className="rounded-md px-3 py-1.5 text-xs font-semibold text-uzhavan-muted-strong hover:text-uzhavan-text"
            >
              Expert Coordination
            </Link>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 w-full sm:w-auto">
          <div className="flex items-center gap-2 flex-1 sm:w-64 rounded-lg border border-uzhavan-border bg-uzhavan-bg px-3 min-h-[40px] focus-within:border-uzhavan-primary focus-within:bg-white">
            <Search className="h-4 w-4 text-uzhavan-muted shrink-0" />
            <input
              type="search"
              className="w-full min-w-0 bg-transparent py-1.5 text-sm text-uzhavan-text placeholder:text-uzhavan-muted focus:outline-none"
              placeholder="Search farmer or Case ID..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadData()}
            />
          </div>
          <select
            className="input-field w-auto py-2 min-h-[40px]"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            {STATUSES.map((st) => (
              <option key={st} value={st}>
                {st === 'All' ? 'All Statuses' : st}
              </option>
            ))}
          </select>
          <button type="button" onClick={loadData} className="btn-secondary py-2 min-h-[40px]">
            Filter
          </button>
        </div>
      </div>

      {feedbackMsg && (
        <div className="rounded-lg bg-uzhavan-leaf-soft px-4 py-2.5 text-xs font-semibold text-uzhavan-on-primary-container">
          {feedbackMsg}
        </div>
      )}

      {/* Split Operational Queue (7 cols) + Case Detail Inspector (5 cols) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        <section className="xl:col-span-7 card p-0 overflow-hidden">
          {loading ? (
            <div className="p-6 text-sm text-uzhavan-muted">Loading support cases...</div>
          ) : cases.length === 0 ? (
            <div className="p-6 text-sm text-uzhavan-muted">No support cases match this filter.</div>
          ) : (
            <>
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead className="bg-uzhavan-surface-low border-b border-uzhavan-border text-xs text-uzhavan-muted-strong">
                    <tr>
                      <th className="px-4 py-3 font-semibold">Case</th>
                      <th className="px-4 py-3 font-semibold">Farmer & Crop</th>
                      <th className="px-4 py-3 font-semibold">Priority</th>
                      <th className="px-4 py-3 font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-uzhavan-border text-sm">
                    {cases.map((cs) => {
                      const selected = activeCase?.id === cs.id;
                      return (
                        <tr
                          key={cs.id}
                          aria-selected={selected}
                          onClick={() => {
                            setSelectedId(cs.id);
                            setFeedbackMsg('');
                          }}
                          className={`cursor-pointer transition-colors ${
                            selected ? 'bg-uzhavan-primary-container' : 'hover:bg-uzhavan-surface-low'
                          }`}
                        >
                          <td className="px-4 py-3.5 mono-id text-uzhavan-text whitespace-nowrap">{cs.case_code}</td>
                          <td className="px-4 py-3.5">
                            <div className="font-semibold text-uzhavan-text">{cs.farmer_name}</div>
                            <div className="text-xs text-uzhavan-muted-strong">
                              {cs.crop_name} • {cs.farmer_village}
                            </div>
                          </td>
                          <td className="px-4 py-3.5">
                            <StatusBadge status={cs.priority} />
                          </td>
                          <td className="px-4 py-3.5">
                            <StatusBadge status={cs.status} />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="md:hidden divide-y divide-uzhavan-border">
                {cases.map((cs) => (
                  <button
                    key={cs.id}
                    type="button"
                    onClick={() => {
                      setSelectedId(cs.id);
                      setFeedbackMsg('');
                    }}
                    className={`w-full text-left p-4 space-y-1.5 ${
                      activeCase?.id === cs.id ? 'bg-uzhavan-primary-container' : 'bg-white'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="mono-id text-uzhavan-primary">{cs.case_code}</span>
                      <StatusBadge status={cs.status} />
                    </div>
                    <div className="text-sm font-semibold text-uzhavan-text">{cs.problem_title}</div>
                    <div className="text-xs text-uzhavan-muted-strong">
                      {cs.farmer_name} • {cs.crop_name} ({cs.farmer_village})
                    </div>
                  </button>
                ))}
              </div>
            </>
          )}
        </section>

        {/* Right: Case Detail Inspector */}
        {activeCase && (
          <aside aria-label="Selected Case Details" className="xl:col-span-5 card p-5 sm:p-6 space-y-5">
            <header className="flex flex-wrap items-start justify-between gap-2.5 pb-4 border-b border-uzhavan-border">
              <div className="flex items-center gap-3 min-w-0">
                {(() => {
                  const guide = VERIFIED_SYMPTOM_GUIDES.find((g) =>
                    (activeCase.crop_name || '').toLowerCase().includes(g.crop.toLowerCase())
                  );
                  return guide ? (
                    <img
                      src={guide.image}
                      alt={guide.titleEn}
                      className="h-12 w-14 rounded-lg object-cover border border-uzhavan-border shrink-0"
                    />
                  ) : (
                    <div className="h-11 w-11 shrink-0 rounded-full bg-uzhavan-primary-container text-uzhavan-on-primary-container border border-uzhavan-border flex items-center justify-center text-sm font-semibold">
                      {(activeCase.farmer_name || 'F').slice(0, 2).toUpperCase()}
                    </div>
                  );
                })()}
                <div className="min-w-0">
                  <div className="mono-id text-uzhavan-primary">{activeCase.case_code}</div>
                  <h2 className="text-base font-semibold text-uzhavan-text break-words">{activeCase.farmer_name}</h2>
                  <p className="text-xs text-uzhavan-muted-strong break-words">
                    {activeCase.crop_name} • {activeCase.farmer_village}, {activeCase.farmer_district}
                  </p>
                </div>
              </div>
              <StatusBadge status={activeCase.status} />
            </header>

            {/* Transcript & Extracted Context */}
            <div className="space-y-3">
              <div className="rounded-lg bg-uzhavan-bg border border-uzhavan-border p-3.5 text-sm text-uzhavan-text">
                {activeCase.original_message}
              </div>
              <div className="text-xs text-uzhavan-muted-strong space-y-1">
                <div>
                  <strong className="text-uzhavan-primary">Symptoms:</strong>{' '}
                  {(activeCase.symptoms || []).join(', ') || 'Not specified'}
                </div>
                <div>
                  <strong className="text-uzhavan-primary">Extracted Details:</strong>{' '}
                  {Object.entries(activeCase.extracted_details || {})
                    .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
                    .join(' • ') || 'None'}
                </div>
                {Object.keys(activeCase.follow_up_answers || {}).length > 0 && (
                  <div>
                    <strong className="text-uzhavan-primary">Follow-up Answers:</strong>{' '}
                    {Object.entries(activeCase.follow_up_answers)
                      .map(([k, v]) => `${k}: ${v}`)
                      .join(' • ')}
                  </div>
                )}
              </div>
            </div>

            {/* Operational Controls */}
            <form onSubmit={handleAssignAndSave} className="space-y-3.5 pt-4 border-t border-uzhavan-border">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <label className="flex flex-col gap-1">
                  <span className="text-xs font-semibold text-uzhavan-muted-strong">Assign Expert</span>
                  <select
                    className="input-field py-2 min-h-[40px]"
                    value={assignExpertId}
                    onChange={(e) => setAssignExpertId(e.target.value)}
                  >
                    {experts.map((ex) => (
                      <option key={ex.id} value={ex.id}>
                        {ex.full_name} ({ex.availability_status})
                      </option>
                    ))}
                  </select>
                </label>

                <label className="flex flex-col gap-1">
                  <span className="text-xs font-semibold text-uzhavan-muted-strong">Status</span>
                  <select
                    className="input-field py-2 min-h-[40px]"
                    value={newStatus}
                    onChange={(e) => setNewStatus(e.target.value)}
                  >
                    {STATUSES.filter((s) => s !== 'All').map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <label className="flex flex-col gap-1">
                <span className="text-xs font-semibold text-uzhavan-muted-strong">Assignment Note (Optional)</span>
                <input
                  className="input-field py-2 min-h-[40px]"
                  placeholder="Instruction for agricultural expert..."
                  value={assignNotes}
                  onChange={(e) => setAssignNotes(e.target.value)}
                />
              </label>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-uzhavan-muted-strong">Notes / Farmer Guidance</span>
                  <label className="inline-flex items-center gap-1.5 text-xs text-uzhavan-text cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isInternal}
                      onChange={(e) => setIsInternal(e.target.checked)}
                      className="h-4 w-4 accent-uzhavan-primary rounded"
                    />
                    <span>Internal note</span>
                  </label>
                </div>
                <textarea
                  rows={2}
                  className="input-field resize-none"
                  placeholder={isInternal ? 'Internal FPO coordination note...' : 'Visible guidance for farmer...'}
                  value={noteMessage}
                  onChange={(e) => setNoteMessage(e.target.value)}
                />
              </div>

              <div className="flex flex-wrap items-center justify-end gap-2.5 pt-1">
                <button type="button" onClick={handleStatusOnly} className="btn-secondary">
                  Save Status / Note
                </button>
                <button type="submit" className="btn-primary">
                  Assign & Notify
                </button>
              </div>
            </form>

            {/* Case Timeline */}
            <div className="space-y-2 pt-4 border-t border-uzhavan-border">
              <h3 className="text-xs font-semibold text-uzhavan-muted-strong flex items-center gap-1.5">
                <Clock className="h-3.5 w-3.5 text-uzhavan-primary" />
                <span>Case Timeline ({(activeCase.updates || []).length})</span>
              </h3>
              <ul className="divide-y divide-uzhavan-border max-h-56 overflow-y-auto">
                {(activeCase.updates || []).map((u) => (
                  <li
                    key={u.id}
                    className={`py-2.5 text-xs ${
                      u.is_internal ? 'pl-3 border-l-2 border-l-uzhavan-yellow' : ''
                    }`}
                  >
                    <div className="flex flex-wrap justify-between gap-1 text-uzhavan-muted mb-0.5">
                      <span className="font-semibold text-uzhavan-text">
                        {u.author_name} ({u.author_role}) {u.is_internal ? '• Internal' : ''}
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
          </aside>
        )}
      </div>
    </div>
  );
}
