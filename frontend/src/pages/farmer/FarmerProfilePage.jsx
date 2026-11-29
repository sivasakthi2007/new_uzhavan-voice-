import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { User, CheckCircle2, History } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';

export default function FarmerProfilePage() {
  const { user, setLang, refreshMe } = useAuth();
  const [form, setForm] = useState({
    full_name: '',
    tamil_name: '',
    phone: '',
    village: '',
    taluk: '',
    district: '',
    preferred_language: 'ta',
  });
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!user?.farmer_id) return;
    api.getFarmer(user.farmer_id).then((f) => {
      setForm({
        full_name: f.full_name || '',
        tamil_name: f.tamil_name || '',
        phone: f.phone || '',
        village: f.village || '',
        taluk: f.taluk || '',
        district: f.district || '',
        preferred_language: f.preferred_language || 'ta',
      });
    });
  }, [user]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaved(false);
    setError('');
    try {
      await api.updateFarmer(user.farmer_id, form);
      setLang(form.preferred_language);
      await refreshMe();
      setSaved(true);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-5 max-w-2xl">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-uzhavan-text flex items-center gap-2">
            <User className="h-5 w-5 text-uzhavan-primary" />
            <span>Farmer Profile (சுயவிவரம்)</span>
          </h1>
          <p className="text-xs text-uzhavan-muted-strong">Update your contact details, village, and preferred language.</p>
        </div>
        <Link to="/farmer/memory" className="btn-secondary text-xs py-2 min-h-[38px]">
          <History className="h-4 w-4 text-uzhavan-primary" />
          <span>Farm Memory</span>
        </Link>
      </div>

      {error && (
        <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-sm text-uzhavan-danger-text">{error}</div>
      )}
      {saved && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-sm text-uzhavan-on-primary-container flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4" />
          <span>Profile updated in database.</span>
        </div>
      )}

      <form onSubmit={handleSave} className="card grid gap-4 sm:grid-cols-2">
        <div>
          <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Full Name</label>
          <input
            required
            className="input-field"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Tamil Name (தமிழ் பெயர்)</label>
          <input
            className="input-field"
            value={form.tamil_name}
            onChange={(e) => setForm({ ...form, tamil_name: e.target.value })}
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Phone</label>
          <input
            required
            className="input-field"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Preferred Language</label>
          <select
            className="input-field"
            value={form.preferred_language}
            onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
          >
            <option value="ta">தமிழ் (Tamil)</option>
            <option value="en">English</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Village</label>
          <input
            required
            className="input-field"
            value={form.village}
            onChange={(e) => setForm({ ...form, village: e.target.value })}
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">Taluk</label>
          <input
            className="input-field"
            value={form.taluk}
            onChange={(e) => setForm({ ...form, taluk: e.target.value })}
          />
        </div>
        <div className="sm:col-span-2">
          <label className="block text-xs font-medium text-uzhavan-muted-strong mb-1">District</label>
          <input
            required
            className="input-field"
            value={form.district}
            onChange={(e) => setForm({ ...form, district: e.target.value })}
          />
        </div>
        <div className="sm:col-span-2">
          <button type="submit" className="btn-primary">
            Save Profile Changes
          </button>
        </div>
      </form>
    </div>
  );
}
