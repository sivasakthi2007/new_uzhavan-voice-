import React, { useEffect, useState } from 'react';
import { Truck, Plus, CheckCircle2, PackageCheck, IndianRupee } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import { LogisticsFlowDiagram } from '../../components/visual/WorkflowDiagrams';

export default function TransporterPortalPage() {
  const { lang } = useAuth();
  const [profile, setProfile] = useState(null);
  const [vehicles, setVehicles] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [costDrafts, setCostDrafts] = useState({});
  const [assignVehMap, setAssignVehMap] = useState({});
  const [vehForm, setVehForm] = useState({
    vehicle_number: '',
    vehicle_type: 'mini_truck',
    capacity_kg: '3000',
    notes: '',
  });
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const loadAll = async () => {
    try {
      const [trList, vList, jList] = await Promise.all([
        api.listTransporters(),
        api.listVehicles(),
        api.listTransportJobs(),
      ]);
      setProfile(trList[0] || null);
      setVehicles(vList);
      setJobs(jList);
      if (vList.length > 0) {
        setAssignVehMap((prev) => {
          const next = { ...prev };
          jList.forEach((j) => {
            if (!next[j.id]) next[j.id] = String(vList[0].id);
          });
          return next;
        });
      }
    } catch (e) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAddVehicle = async (e) => {
    e.preventDefault();
    setErr('');
    setMsg('');
    try {
      await api.addVehicle({
        vehicle_number: vehForm.vehicle_number,
        vehicle_type: vehForm.vehicle_type,
        capacity_kg: Number(vehForm.capacity_kg),
        notes: vehForm.notes || null,
      });
      setVehForm({ vehicle_number: '', vehicle_type: 'mini_truck', capacity_kg: '3000', notes: '' });
      setMsg('Vehicle registered.');
      await loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const handleAssignSelf = async (job) => {
    const vid = assignVehMap[job.id];
    if (!vid) return;
    setErr('');
    setMsg('');
    try {
      await api.assignTransportVehicle(job.id, {
        vehicle_id: Number(vid),
        scheduled_pickup_at: job.scheduled_pickup_at || new Date(Date.now() + 86400000).toISOString().slice(0, 16),
      });
      setMsg(`Assigned vehicle to ${job.job_code}.`);
      await loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const handleAdvanceStatus = async (job, nextStatus) => {
    setErr('');
    setMsg('');
    try {
      await api.updateTransportJobStatus(job.id, {
        job_status: nextStatus,
        actual_transport_cost: costDrafts[job.id] !== undefined ? Number(costDrafts[job.id]) : undefined,
      });
      setMsg(`Job ${job.job_code} updated to ${nextStatus}.`);
      await loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-uzhavan-text">
            {lang === 'ta' ? 'போக்குவரத்து & வாகன செயல்பாடு' : 'Transporter Fleet & Dispatch Operations'}
          </h1>
          <p className="text-xs text-uzhavan-muted-strong">
            Manage vehicle capacities, accept transport requests, confirm loading, and complete deliveries.
          </p>
        </div>
        {profile && (
          <div className="flex items-center gap-2 text-xs">
            <span className="mono-id text-uzhavan-primary">{profile.transporter_code}</span>
            <StatusBadge status={profile.verification_status} />
          </div>
        )}
      </div>

      <LogisticsFlowDiagram lang={lang} />

      {err && <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-xs text-uzhavan-danger-text">{err}</div>}
      {msg && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-xs font-semibold text-uzhavan-on-primary-container flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{msg}</span>
        </div>
      )}

      {/* Active Transport Jobs */}
      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <PackageCheck className="h-4 w-4 text-uzhavan-primary" />
          <span>Assigned & Open Transport Jobs ({jobs.length})</span>
        </h2>

        {jobs.length === 0 ? (
          <div className="card text-sm text-uzhavan-muted">No transport jobs queued right now.</div>
        ) : (
          <div className="space-y-3">
            {jobs.map((j) => (
              <article key={j.id} className="card space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="mono-id text-uzhavan-primary">
                      {j.job_code} • Order {j.order_code}
                    </div>
                    <h3 className="text-base font-semibold text-uzhavan-text">
                      {j.crop_name} — {j.cargo_weight_kg} kg
                    </h3>
                    <p className="text-xs text-uzhavan-muted-strong">
                      Pickup: {j.pickup_location} → Drop: {j.drop_location}
                    </p>
                  </div>
                  <StatusBadge status={j.job_status} />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs card-tonal tabular-nums">
                  <div>
                    <div className="text-uzhavan-muted">Assigned Vehicle</div>
                    <div className="font-semibold">
                      {j.vehicle_number ? `${j.vehicle_number} (${j.vehicle_capacity_kg} kg)` : 'Pending assignment'}
                    </div>
                  </div>
                  <div>
                    <div className="text-uzhavan-muted">Scheduled Pickup</div>
                    <div className="font-semibold">{j.scheduled_pickup_at || 'Not set'}</div>
                  </div>
                  <div>
                    <div className="text-uzhavan-muted">Estimated / Actual Cost</div>
                    <div className="font-semibold text-uzhavan-primary">
                      Est ₹{j.estimated_transport_cost} • Actual ₹{j.actual_transport_cost}
                    </div>
                  </div>
                </div>

                {j.job_status === 'requested' && vehicles.length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-2 border-t border-uzhavan-border">
                    <select
                      className="input-field w-56 min-h-[38px] py-1 text-xs"
                      value={assignVehMap[j.id] || ''}
                      onChange={(e) => setAssignVehMap({ ...assignVehMap, [j.id]: e.target.value })}
                    >
                      {vehicles.map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.vehicle_number} ({v.vehicle_type} • {v.capacity_kg} kg)
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => handleAssignSelf(j)}
                      className="btn-primary py-1.5 px-3 text-xs min-h-[38px]"
                    >
                      Assign Vehicle & Accept Pickup
                    </button>
                  </div>
                )}

                {['vehicle_assigned', 'pickup_scheduled', 'loading_confirmed', 'in_transit'].includes(j.job_status) && (
                  <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-uzhavan-border">
                    <div className="flex items-center gap-1.5 text-xs">
                      <IndianRupee className="h-3.5 w-3.5 text-uzhavan-primary" />
                      <input
                        type="number"
                        min="0"
                        className="input-field w-32 min-h-[38px] py-1 text-xs"
                        placeholder="Actual Cost ₹"
                        value={costDrafts[j.id] ?? j.estimated_transport_cost}
                        onChange={(e) => setCostDrafts({ ...costDrafts, [j.id]: e.target.value })}
                      />
                    </div>
                    {['vehicle_assigned', 'pickup_scheduled'].includes(j.job_status) && (
                      <button
                        type="button"
                        onClick={() => handleAdvanceStatus(j, 'loading_confirmed')}
                        className="btn-secondary py-1.5 px-3 text-xs min-h-[38px]"
                      >
                        Confirm Loading
                      </button>
                    )}
                    {j.job_status === 'loading_confirmed' && (
                      <button
                        type="button"
                        onClick={() => handleAdvanceStatus(j, 'in_transit')}
                        className="btn-secondary py-1.5 px-3 text-xs min-h-[38px]"
                      >
                        Start Transit Dispatch
                      </button>
                    )}
                    {['loading_confirmed', 'in_transit'].includes(j.job_status) && (
                      <button
                        type="button"
                        onClick={() => handleAdvanceStatus(j, 'delivered')}
                        className="btn-primary py-1.5 px-3 text-xs min-h-[38px]"
                      >
                        Confirm Delivery & Log Cost
                      </button>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Fleet / Vehicles */}
      <section className="card space-y-4">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Truck className="h-4 w-4 text-uzhavan-primary" />
          <span>Registered Vehicles & Capacity ({vehicles.length})</span>
        </h2>

        <div className="grid gap-3 sm:grid-cols-2">
          {vehicles.map((v) => (
            <div key={v.id} className="card-tonal flex items-center justify-between gap-2 text-xs">
              <div>
                <div className="font-semibold text-uzhavan-text mono-id">{v.vehicle_number}</div>
                <div className="text-uzhavan-muted capitalize">
                  {v.vehicle_type.replace('_', ' ')} • Capacity: <strong>{v.capacity_kg} kg</strong>
                </div>
              </div>
              <StatusBadge status={v.availability_status} />
            </div>
          ))}
        </div>

        <form onSubmit={handleAddVehicle} className="grid gap-2.5 sm:grid-cols-4 pt-3 border-t border-uzhavan-border">
          <input
            required
            className="input-field"
            placeholder="Vehicle No (e.g. TN-49-XY-1020) *"
            value={vehForm.vehicle_number}
            onChange={(e) => setVehForm({ ...vehForm, vehicle_number: e.target.value })}
          />
          <select
            className="input-field"
            value={vehForm.vehicle_type}
            onChange={(e) => setVehForm({ ...vehForm, vehicle_type: e.target.value })}
          >
            <option value="mini_truck">Mini Truck</option>
            <option value="tractor">Tractor Trailer</option>
            <option value="lorry">Lorry</option>
            <option value="tempo">Tempo</option>
          </select>
          <input
            required
            type="number"
            min="100"
            className="input-field"
            placeholder="Capacity (kg) *"
            value={vehForm.capacity_kg}
            onChange={(e) => setVehForm({ ...vehForm, capacity_kg: e.target.value })}
          />
          <button type="submit" className="btn-primary">
            <Plus className="h-4 w-4" />
            <span>Add Vehicle</span>
          </button>
        </form>
      </section>
    </div>
  );
}
