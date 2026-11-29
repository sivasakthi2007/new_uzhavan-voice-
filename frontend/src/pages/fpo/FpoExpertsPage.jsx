import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Stethoscope, Plus, Phone } from 'lucide-react';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';

export default function FpoExpertsPage() {
  const [experts, setExperts] = useState([]);
  const [form, setForm] = useState({
    full_name: '',
    tamil_name: '',
    specialization: '',
    organization: '',
    phone: '',
    district_coverage: '',
    availability_status: 'available',
  });

  const loadExperts = () => api.listExperts().then(setExperts);

  useEffect(() => {
    loadExperts();
  }, []);

  const handleAdd = async (e) => {
    e.preventDefault();
    await api.createExpert(form);
    setForm({
      full_name: '',
      tamil_name: '',
      specialization: '',
      organization: '',
      phone: '',
      district_coverage: '',
      availability_status: 'available',
    });
    loadExperts();
  };

  const toggleAvailability = async (exp) => {
    const next = exp.availability_status === 'available' ? 'busy' : 'available';
    await api.updateExpert(exp.id, { availability_status: next });
    loadExperts();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-uzhavan-text">Support & Experts</h1>
          <p className="text-xs text-uzhavan-muted">Manage TNAU / KVK / Horticulture specialists, availability, and assigned caseload.</p>
        </div>
        <div className="inline-flex rounded-lg border border-uzhavan-border bg-white p-0.5">
          <Link
            to="/fpo/cases"
            className="rounded-md px-3 py-1.5 text-xs font-semibold text-uzhavan-muted-strong hover:text-uzhavan-text"
          >
            Support Cases
          </Link>
          <Link
            to="/fpo/experts"
            className="rounded-md bg-uzhavan-primary-container px-3 py-1.5 text-xs font-semibold text-uzhavan-on-primary-container"
          >
            Expert Coordination
          </Link>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {experts.map((exp) => (
          <div key={exp.id} className="card space-y-2">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <h2 className="font-semibold text-uzhavan-text flex items-center gap-2">
                  <Stethoscope className="h-4 w-4 text-uzhavan-primary shrink-0" />
                  <span className="truncate">{exp.full_name}</span>
                </h2>
                {exp.tamil_name && <p className="text-xs text-uzhavan-muted">{exp.tamil_name}</p>}
              </div>
              <StatusBadge status={exp.availability_status} />
            </div>
            <p className="text-sm text-uzhavan-text">{exp.specialization}</p>
            <p className="text-xs text-uzhavan-muted">
              {exp.organization} • Districts: {exp.district_coverage}
            </p>
            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-uzhavan-border text-xs">
              <span className="inline-flex items-center gap-1 text-uzhavan-muted">
                <Phone className="h-3.5 w-3.5" /> {exp.phone}
              </span>
              <span className="tabular-nums">
                Assigned: <strong>{exp.assigned_cases_count}</strong> • Pending:{' '}
                <strong className="text-uzhavan-primary">{exp.pending_cases_count}</strong>
              </span>
              <button
                type="button"
                onClick={() => toggleAvailability(exp)}
                className="btn-secondary py-1 px-2.5 text-xs min-h-[34px]"
              >
                Toggle Status
              </button>
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={handleAdd} className="card space-y-4">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Plus className="h-4 w-4 text-uzhavan-primary" />
          <span>Add Agricultural Expert</span>
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <input
            required
            className="input-field"
            placeholder="Full Name *"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
          <input
            className="input-field"
            placeholder="Tamil Name"
            value={form.tamil_name}
            onChange={(e) => setForm({ ...form, tamil_name: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="Specialization *"
            value={form.specialization}
            onChange={(e) => setForm({ ...form, specialization: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="Organization (e.g., TNAU KVK) *"
            value={form.organization}
            onChange={(e) => setForm({ ...form, organization: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="Phone *"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="District Coverage *"
            value={form.district_coverage}
            onChange={(e) => setForm({ ...form, district_coverage: e.target.value })}
          />
        </div>
        <button type="submit" className="btn-primary">
          Save Expert
        </button>
      </form>
    </div>
  );
}
