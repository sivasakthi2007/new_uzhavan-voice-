import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { History, MessageSquare, Plus, IndianRupee } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';

export default function FarmMemoryPage() {
  const { user, lang } = useAuth();
  const [memory, setMemory] = useState(null);
  const [ledger, setLedger] = useState({ entries: [], crop_summary: [] });
  const [ledgerForm, setLedgerForm] = useState({
    crop_name: 'Paddy',
    entry_type: 'expense',
    category: 'Seeds & Fertilizer',
    amount: '',
    entry_date: new Date().toISOString().slice(0, 10),
    notes: '',
  });
  const [loading, setLoading] = useState(true);
  const [noteTitle, setNoteTitle] = useState('');
  const [noteDetail, setNoteDetail] = useState('');
  const [saving, setSaving] = useState(false);

  const loadMemory = () => {
    if (!user?.farmer_id) return;
    setLoading(true);
    Promise.all([api.getFarmerMemory(user.farmer_id), api.getCropLedger({ farmer_id: user.farmer_id })])
      .then(([mem, led]) => {
        setMemory(mem);
        setLedger(led);
      })
      .finally(() => setLoading(false));
  };

  const handleSaveLedger = async (e) => {
    e.preventDefault();
    if (!user?.farmer_id || !ledgerForm.amount) return;
    await api.addCropLedgerEntry({
      farmer_id: user.farmer_id,
      ...ledgerForm,
      amount: Number(ledgerForm.amount),
    });
    setLedgerForm((prev) => ({ ...prev, amount: '', notes: '' }));
    loadMemory();
  };

  useEffect(() => {
    loadMemory();
  }, [user]);

  const handleSaveObservation = async (e) => {
    e.preventDefault();
    if (!noteTitle.trim() || !user?.farmer_id) return;
    setSaving(true);
    try {
      await api.saveMemoryNote({
        farmer_id: user.farmer_id,
        entity_type: 'farmer_note',
        title: noteTitle.trim(),
        details: { observation: noteDetail.trim() },
      });
      setNoteTitle('');
      setNoteDetail('');
      loadMemory();
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="card text-sm text-uzhavan-muted">Loading Farm Memory...</div>;

  const farmer = memory?.farmer;
  const crops = memory?.crops || [];
  const supportCases = memory?.support_cases || [];
  const conversations = memory?.conversations || [];
  const totalAcres = (memory?.farms || []).reduce((acc, f) => acc + Number(f.total_area_acres || 0), 0);

  return (
    <div className="space-y-6">
      {/* Clean Farmer Profile Header (Stitch 03._farm_memory) */}
      <section className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-3 min-w-0">
          <div className="h-12 w-12 shrink-0 rounded-full bg-uzhavan-primary-container text-uzhavan-on-primary-container border border-uzhavan-border flex items-center justify-center text-sm font-semibold">
            {(farmer?.tamil_name || farmer?.full_name || 'F').slice(0, 2).toUpperCase()}
          </div>
          <div className="min-w-0">
            <h1 className="text-lg font-semibold text-uzhavan-text break-words">
              {farmer?.tamil_name || farmer?.full_name}
            </h1>
            <p className="text-xs sm:text-sm text-uzhavan-muted-strong break-words">
              {farmer?.village}, {farmer?.district} • {totalAcres || 0} Acres
            </p>
          </div>
        </div>
        {farmer?.fpo_member_code && (
          <span className="mono-id text-uzhavan-primary bg-uzhavan-primary-container px-2.5 py-1 rounded-full shrink-0">
            {farmer.fpo_member_code}
          </span>
        )}
      </section>

      {/* Active Crops Strip */}
      <section className="space-y-2.5">
        <h2 className="text-xs font-semibold text-uzhavan-muted-strong">
          {lang === 'ta' ? 'தற்போதைய பயிர்கள் (Active Crops)' : 'Active Crops'}
        </h2>
        {crops.length === 0 ? (
          <div className="card text-sm text-uzhavan-muted">
            No crops recorded yet. <Link to="/farmer/farm" className="text-uzhavan-primary font-semibold underline">Add a crop</Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {crops.map((c) => (
              <div key={c.id} className="card p-4 space-y-1">
                <div className="text-base font-semibold text-uzhavan-primary">
                  {c.crop_name_ta ? `${c.crop_name_ta} (${c.crop_name})` : c.crop_name} {c.variety || ''}
                </div>
                <div className="text-sm text-uzhavan-muted-strong tabular-nums">
                  {c.area_acres} Acres • {c.crop_stage || c.status}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Historical Cases & Expert Recommendations Timeline */}
      <section className="space-y-3">
        <h2 className="text-xs font-semibold text-uzhavan-muted-strong flex items-center gap-1.5">
          <History className="h-3.5 w-3.5 text-uzhavan-primary" />
          <span>{lang === 'ta' ? 'பயிர் வரலாறு (Case Timeline)' : 'Reported Issues & Case Timeline'}</span>
        </h2>

        {supportCases.length === 0 ? (
          <div className="card text-sm text-uzhavan-muted">No support cases recorded yet.</div>
        ) : (
          <div className="space-y-3">
            {supportCases.map((cs) => (
              <article key={cs.id} className="card p-4 space-y-2.5">
                <header className="flex items-start justify-between gap-2">
                  <div className="min-w-0 space-y-0.5">
                    <div className="mono-id text-uzhavan-muted-strong">
                      {cs.case_code} • {cs.created_at ? new Date(cs.created_at).toLocaleDateString() : ''}
                    </div>
                    <h3 className="text-sm font-semibold text-uzhavan-text">{cs.problem_title}</h3>
                  </div>
                  <StatusBadge status={cs.status} />
                </header>
                <p className="text-sm text-uzhavan-muted-strong">
                  {cs.verified_guidance_summary || `Crop: ${cs.crop_name}`}
                </p>
                <div className="pt-2 border-t border-uzhavan-border flex items-center justify-between gap-2 text-xs">
                  <span className="text-uzhavan-muted-strong">{cs.crop_name}</span>
                  <Link to="/farmer/support" className="font-semibold text-uzhavan-primary hover:underline">
                    View Follow-ups
                  </Link>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Previous Conversations */}
      <section className="space-y-2.5">
        <h2 className="text-xs font-semibold text-uzhavan-muted-strong flex items-center gap-1.5">
          <MessageSquare className="h-3.5 w-3.5 text-uzhavan-primary" />
          <span>{lang === 'ta' ? 'முந்தைய உரையாடல்கள்' : 'Previous Conversations'} ({conversations.length})</span>
        </h2>
        {conversations.length === 0 ? (
          <div className="card text-sm text-uzhavan-muted">No conversations recorded yet.</div>
        ) : (
          <div className="card p-0 overflow-hidden divide-y divide-uzhavan-border">
            {conversations.map((cv) => (
              <div key={cv.id} className="p-3.5 flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="text-sm font-semibold text-uzhavan-text truncate">{cv.title}</div>
                  <div className="text-xs text-uzhavan-muted">
                    {cv.updated_at ? new Date(cv.updated_at).toLocaleDateString() : ''} • {cv.status}
                  </div>
                </div>
                <Link to={`/farmer/voice?conv=${cv.id}`} className="btn-secondary text-xs py-1.5 min-h-[36px] shrink-0">
                  Resume
                </Link>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Add Observation */}
      <form onSubmit={handleSaveObservation} className="card space-y-3">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Plus className="h-4 w-4 text-uzhavan-primary" />
          <span>{lang === 'ta' ? 'பண்ணை குறிப்பு சேர்க்க' : 'Add Farm Observation'}</span>
        </h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <input
            required
            className="input-field"
            placeholder="Title (e.g., Applied organic vermicompost)"
            value={noteTitle}
            onChange={(e) => setNoteTitle(e.target.value)}
          />
          <input
            className="input-field"
            placeholder="Details / Crop Plot"
            value={noteDetail}
            onChange={(e) => setNoteDetail(e.target.value)}
          />
        </div>
        <button type="submit" disabled={saving} className="btn-primary">
          {saving ? 'Saving...' : 'Save to Farm Memory'}
        </button>
      </form>

      {/* P1 Crop-Wise Income & Expense Ledger */}
      <section className="card space-y-4">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <IndianRupee className="h-4 w-4 text-uzhavan-primary" />
          <span>{lang === 'ta' ? 'பயிர் வாரியான வரவு & செலவு கணக்கு' : 'Crop-Wise Income & Expense Ledger'}</span>
        </h2>

        {ledger.crop_summary?.length > 0 && (
          <div className="grid gap-3 sm:grid-cols-2 text-xs tabular-nums">
            {ledger.crop_summary.map((cs) => (
              <div key={cs.crop_name} className="card-tonal space-y-1">
                <div className="font-semibold text-uzhavan-text text-sm">{cs.crop_name}</div>
                <div className="flex justify-between">
                  <span className="text-uzhavan-muted">Income: ₹{cs.total_income}</span>
                  <span className="text-uzhavan-muted">Expense: ₹{cs.total_expense}</span>
                </div>
                <div className={`font-bold ${cs.net_profit >= 0 ? 'text-uzhavan-primary' : 'text-uzhavan-danger'}`}>
                  Net Profit / Balance: ₹{cs.net_profit}
                </div>
              </div>
            ))}
          </div>
        )}

        <form onSubmit={handleSaveLedger} className="grid gap-2.5 sm:grid-cols-5 border-t border-uzhavan-border pt-3">
          <input
            required
            className="input-field"
            placeholder="Crop (e.g., Paddy)"
            value={ledgerForm.crop_name}
            onChange={(e) => setLedgerForm({ ...ledgerForm, crop_name: e.target.value })}
          />
          <select
            className="input-field"
            value={ledgerForm.entry_type}
            onChange={(e) => setLedgerForm({ ...ledgerForm, entry_type: e.target.value })}
          >
            <option value="expense">Expense (-)</option>
            <option value="income">Income (+)</option>
          </select>
          <input
            required
            className="input-field"
            placeholder="Category (Seeds / Harvest Sale)"
            value={ledgerForm.category}
            onChange={(e) => setLedgerForm({ ...ledgerForm, category: e.target.value })}
          />
          <input
            required
            type="number"
            min="1"
            className="input-field"
            placeholder="Amount ₹ *"
            value={ledgerForm.amount}
            onChange={(e) => setLedgerForm({ ...ledgerForm, amount: e.target.value })}
          />
          <button type="submit" className="btn-secondary">
            Add Entry
          </button>
        </form>

        {ledger.entries?.length > 0 && (
          <div className="divide-y divide-uzhavan-border text-xs">
            {ledger.entries.slice(0, 8).map((en) => (
              <div key={en.id} className="py-2 flex justify-between gap-2 tabular-nums">
                <span>
                  <strong>{en.crop_name}</strong> • {en.category} ({en.entry_date})
                </span>
                <span className={en.entry_type === 'income' ? 'font-semibold text-uzhavan-primary' : 'font-semibold text-uzhavan-text'}>
                  {en.entry_type === 'income' ? '+' : '−'}₹{en.amount}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
