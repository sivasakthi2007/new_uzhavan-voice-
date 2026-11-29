import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Boxes, Plus, ShieldCheck, Scale } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import VisualCategoryTile from '../../components/visual/VisualCategoryTile';
import { MARKET_CROP_CATEGORIES, resolveCropImage } from '../../data/visualCatalog';

export default function FpoAggregationPage() {
  const { lang } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') || 'lots';
  const [activeTab, setActiveTab] = useState(
    ['contributions', 'lots', 'allocation', 'reconciliation'].includes(initialTab) ? initialTab : 'lots'
  );
  const [groups, setGroups] = useState([]);
  const [farmers, setFarmers] = useState([]);
  const [crops, setCrops] = useState([]);
  const [orders, setOrders] = useState([]);
  const [cropFilter, setCropFilter] = useState('all');
  const [reconciliation, setReconciliation] = useState(null);
  const [verifyDrafts, setVerifyDrafts] = useState({});
  const [allocDraft, setAllocDraft] = useState({ order_id: '', aggregation_item_id: '', allocated_quantity_kg: '' });
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const [form, setForm] = useState({
    crop_name: 'Paddy',
    variety: 'ADT 45',
    village: 'Orathanadu',
    district: 'Thanjavur',
    target_quantity_kg: '3000',
    target_harvest_date: '2027-02-15',
    selected_farmer_id: '',
    committed_quantity_kg: '1000',
    notes: '',
  });

  const loadAll = async () => {
    const [gList, fList, cList, oList] = await Promise.all([
      api.listAggregations(),
      api.listFarmers(),
      api.listCrops(),
      api.listOrders(),
    ]);
    setGroups(gList);
    setFarmers(fList);
    setCrops(cList);
    setOrders(oList);
    if (fList.length > 0 && !form.selected_farmer_id) {
      setForm((prev) => ({ ...prev, selected_farmer_id: String(fList[0].id) }));
    }
    if (oList.length > 0 && !allocDraft.order_id) {
      setAllocDraft((prev) => ({ ...prev, order_id: String(oList[0].id) }));
    }
    if (reconciliation) {
      api.getAggregationReconciliation(reconciliation.group_id).then(setReconciliation).catch(() => {});
    } else if (gList.length > 0) {
      api.getAggregationReconciliation(gList[0].id).then(setReconciliation).catch(() => {});
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const switchTab = (tabId) => {
    setActiveTab(tabId);
    setSearchParams(tabId === 'lots' ? {} : { tab: tabId }, { replace: true });
  };

  const inspectGroup = async (groupId, nextTab = 'reconciliation') => {
    setErr('');
    const rec = await api.getAggregationReconciliation(groupId);
    setReconciliation(rec);
    if (rec.farmer_lots?.length > 0) {
      setAllocDraft((prev) => ({
        ...prev,
        aggregation_item_id: String(rec.farmer_lots[0].aggregation_item_id),
      }));
    }
    if (nextTab) switchTab(nextTab);
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    const matchingCrop = crops.find(
      (c) =>
        String(c.farmer_id) === form.selected_farmer_id &&
        c.crop_name.toLowerCase().includes(form.crop_name.toLowerCase())
    );
    await api.createAggregation({
      crop_name: form.crop_name,
      variety: form.variety,
      village: form.village,
      district: form.district,
      target_quantity_kg: Number(form.target_quantity_kg),
      target_harvest_date: form.target_harvest_date,
      notes: form.notes,
      items: form.selected_farmer_id
        ? [
            {
              farmer_id: Number(form.selected_farmer_id),
              crop_id: matchingCrop?.id || null,
              expected_quantity_kg: Number(form.committed_quantity_kg),
              committed_quantity_kg: Number(form.committed_quantity_kg),
              harvest_date: form.target_harvest_date,
            },
          ]
        : [],
    });
    loadAll();
  };

  const handleStatusChange = async (groupId, status) => {
    await api.updateAggregation(groupId, { status });
    loadAll();
  };

  const handleVerifyItem = async (lot) => {
    setErr('');
    setMsg('');
    const d = verifyDrafts[lot.aggregation_item_id] || {};
    try {
      const updated = await api.verifyAggregationItem(lot.aggregation_item_id, {
        verified_quantity_kg: Number(d.verified_quantity_kg ?? lot.verified_quantity_kg ?? lot.committed_quantity_kg),
        grade: d.grade || lot.grade || 'A',
        moisture_pct: d.moisture_pct ? Number(d.moisture_pct) : lot.moisture_pct,
        verification_status: d.verification_status || 'verified',
        inspector_notes: d.inspector_notes || 'Quality verified at FPO hub.',
      });
      setReconciliation(updated);
      setMsg(`Quality verified for ${lot.farmer_name}.`);
      loadAll();
    } catch (e) {
      setErr(e.message);
    }
  };

  const handleAllocateOrder = async (e) => {
    e.preventDefault();
    if (!reconciliation || !allocDraft.order_id || !allocDraft.aggregation_item_id) return;
    setErr('');
    setMsg('');
    try {
      const updated = await api.allocateAggregationOrder(reconciliation.group_id, {
        order_id: Number(allocDraft.order_id),
        allocations: [
          {
            aggregation_item_id: Number(allocDraft.aggregation_item_id),
            allocated_quantity_kg: Number(allocDraft.allocated_quantity_kg),
          },
        ],
      });
      setReconciliation(updated);
      setAllocDraft((prev) => ({ ...prev, allocated_quantity_kg: '' }));
      setMsg('Farmer harvest allocated to buyer order.');
      loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const totalContributions = groups.reduce((acc, g) => acc + (g.items?.length || 0), 0);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text">Crop Aggregation, Quality & Allocation</h1>
        <p className="text-xs text-uzhavan-muted">
          Pool farmer harvest lots, verify quality/weights, allocate quantities to buyer orders, and reconcile variance.
        </p>
      </div>

      <HorizontalTabs
        lang={lang}
        activeTab={activeTab}
        onChange={switchTab}
        ariaLabel="FPO aggregation workflow tabs"
        tabs={[
          { id: 'contributions', labelTa: 'விவசாயி பங்களிப்பு', labelEn: 'Farmer Contributions', count: totalContributions },
          { id: 'lots', labelTa: 'பயிர் தொகுப்புகள்', labelEn: 'Aggregated Lots', count: groups.length },
          { id: 'allocation', labelTa: 'வாங்குபவர் ஒதுக்கீடு', labelEn: 'Buyer Allocation', count: reconciliation?.allocations?.length || 0 },
          { id: 'reconciliation', labelTa: 'சமன்பாடு & தரம்', labelEn: 'Reconciliation', count: reconciliation?.farmer_lots?.length || 0 },
        ]}
      />

      {activeTab === 'lots' && (
      <div className="flex flex-wrap gap-1.5">
        {MARKET_CROP_CATEGORIES.map((cat) => (
          <button
            key={cat.key}
            type="button"
            onClick={() => {
              setCropFilter(cat.filterValue);
              if (cat.filterValue !== 'all') {
                setForm((prev) => ({ ...prev, crop_name: cat.filterValue }));
              }
            }}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold border transition-colors min-h-[36px] ${
              cropFilter === cat.filterValue
                ? 'border-uzhavan-primary bg-uzhavan-primary text-white'
                : 'border-uzhavan-border bg-white text-uzhavan-text hover:border-uzhavan-primary'
            }`}
          >
            {cat.titleEn}
          </button>
        ))}
      </div>
      )}

      {err && <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-xs text-uzhavan-danger-text">{err}</div>}
      {msg && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-xs font-semibold text-uzhavan-on-primary-container">
          {msg}
        </div>
      )}

      {activeTab === 'lots' && (
      <div className="grid gap-4 md:grid-cols-2">
        {groups
          .filter((g) => cropFilter === 'all' || g.crop_name.toLowerCase().includes(cropFilter.toLowerCase()))
          .map((g) => (
            <div key={g.id} className="card space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-uzhavan-primary">{g.group_code}</div>
                  <h2 className="font-semibold text-uzhavan-text truncate">
                    {g.crop_name} ({g.variety || 'Standard'})
                  </h2>
                  <p className="text-xs text-uzhavan-muted">
                    {g.village}, {g.district} • Harvest: {g.target_harvest_date}
                  </p>
                </div>
                <StatusBadge status={g.status} />
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between gap-2 text-xs text-uzhavan-text tabular-nums">
                  <span>
                    Collected: <strong>{g.collected_quantity_kg} kg</strong> / Target:{' '}
                    <strong>{g.target_quantity_kg} kg</strong>
                  </span>
                  <button
                    type="button"
                    onClick={() => inspectGroup(g.id)}
                    className="text-uzhavan-primary font-semibold hover:underline"
                  >
                    Reconcile & Allocate
                  </button>
                </div>
                <div className="h-2 w-full rounded-full bg-uzhavan-surface-low overflow-hidden border border-uzhavan-border">
                  <div
                    className="h-full bg-uzhavan-primary transition-all duration-300"
                    style={{
                      width: `${Math.min(100, Math.round(((Number(g.collected_quantity_kg) || 0) / Math.max(1, Number(g.target_quantity_kg) || 1)) * 100))}%`,
                    }}
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5 pt-2 border-t border-uzhavan-border">
                {['planning', 'collecting', 'ready', 'dispatched', 'completed'].map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => handleStatusChange(g.id, st)}
                    className={`rounded-md px-2.5 py-1 text-xs border transition-colors ${
                      g.status === st
                        ? 'bg-uzhavan-primary text-white border-uzhavan-primary'
                        : 'bg-white text-uzhavan-text border-uzhavan-border hover:bg-uzhavan-bg'
                    }`}
                  >
                    {st}
                  </button>
                ))}
              </div>
            </div>
          ))}
      </div>
      )}

      {/* P0-B Reconciliation tab */}
      {activeTab === 'reconciliation' && reconciliation && (
        <section className="card space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
            <div className="flex items-center gap-2">
              <Scale className="h-4 w-4 text-uzhavan-primary" />
              <h2 className="text-sm font-semibold text-uzhavan-text">
                Reconciliation & Order Allocation — {reconciliation.group_code} ({reconciliation.crop_name})
              </h2>
            </div>
            <div className="text-xs tabular-nums text-uzhavan-muted-strong">
              Expected vs Actual Variance:{' '}
              <strong className="text-uzhavan-text">{reconciliation.expected_vs_actual_variance_kg} kg</strong> •
              Remaining Unallocated:{' '}
              <strong className="text-uzhavan-primary">{reconciliation.remaining_unallocated_kg} kg</strong>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs tabular-nums">
            <div className="card-tonal p-3">
              <div className="text-uzhavan-muted">Expected</div>
              <div className="font-semibold text-uzhavan-text">{reconciliation.total_expected_kg} kg</div>
            </div>
            <div className="card-tonal p-3">
              <div className="text-uzhavan-muted">Committed</div>
              <div className="font-semibold text-uzhavan-text">{reconciliation.total_committed_kg} kg</div>
            </div>
            <div className="card-tonal p-3">
              <div className="text-uzhavan-muted">Quality Verified</div>
              <div className="font-semibold text-uzhavan-primary">{reconciliation.total_verified_kg} kg</div>
            </div>
            <div className="card-tonal p-3">
              <div className="text-uzhavan-muted">Allocated</div>
              <div className="font-semibold text-uzhavan-text">{reconciliation.total_allocated_kg} kg</div>
            </div>
            <div className="rounded-xl bg-uzhavan-leaf-soft p-3">
              <div className="text-uzhavan-on-primary-container">Remaining</div>
              <div className="font-bold text-uzhavan-primary">{reconciliation.remaining_unallocated_kg} kg</div>
            </div>
          </div>

          <div className="space-y-2.5">
            <h3 className="text-xs font-semibold text-uzhavan-muted-strong flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4 text-uzhavan-primary" />
              <span>Farmer-Wise Quality Verification</span>
            </h3>
            {reconciliation.farmer_lots?.map((lot) => (
              <div key={lot.aggregation_item_id} className="card-tonal text-xs space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <strong className="text-uzhavan-text">{lot.farmer_name}</strong> • Expected:{' '}
                    {lot.expected_quantity_kg} kg • Committed: {lot.committed_quantity_kg} kg • Allocated:{' '}
                    {lot.allocated_quantity_kg} kg • Remaining: <strong>{lot.remaining_quantity_kg} kg</strong>
                  </div>
                  <StatusBadge status={lot.verification_status} />
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    type="number"
                    className="input-field w-28 min-h-[36px] py-1 text-xs"
                    placeholder="Verified kg"
                    value={verifyDrafts[lot.aggregation_item_id]?.verified_quantity_kg ?? (lot.verified_quantity_kg ?? lot.committed_quantity_kg)}
                    onChange={(e) =>
                      setVerifyDrafts({
                        ...verifyDrafts,
                        [lot.aggregation_item_id]: {
                          ...verifyDrafts[lot.aggregation_item_id],
                          verified_quantity_kg: e.target.value,
                        },
                      })
                    }
                  />
                  <input
                    type="number"
                    step="0.1"
                    className="input-field w-24 min-h-[36px] py-1 text-xs"
                    placeholder="Moisture %"
                    value={verifyDrafts[lot.aggregation_item_id]?.moisture_pct ?? (lot.moisture_pct ?? '')}
                    onChange={(e) =>
                      setVerifyDrafts({
                        ...verifyDrafts,
                        [lot.aggregation_item_id]: {
                          ...verifyDrafts[lot.aggregation_item_id],
                          moisture_pct: e.target.value,
                        },
                      })
                    }
                  />
                  <select
                    className="input-field w-24 min-h-[36px] py-1 text-xs"
                    value={verifyDrafts[lot.aggregation_item_id]?.grade ?? lot.grade}
                    onChange={(e) =>
                      setVerifyDrafts({
                        ...verifyDrafts,
                        [lot.aggregation_item_id]: { ...verifyDrafts[lot.aggregation_item_id], grade: e.target.value },
                      })
                    }
                  >
                    <option value="A">Grade A</option>
                    <option value="B">Grade B</option>
                    <option value="C">Grade C</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => handleVerifyItem(lot)}
                    className="btn-secondary py-1 px-3 text-xs min-h-[36px]"
                  >
                    Verify Lot
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* P0-B Buyer Allocation tab */}
      {activeTab === 'allocation' && reconciliation && (
        <section className="card space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
            <h2 className="text-sm font-semibold text-uzhavan-text">
              Allocate Harvest Lots to Orders — {reconciliation.group_code} ({reconciliation.crop_name})
            </h2>
            <div className="text-xs text-uzhavan-primary font-semibold tabular-nums">
              Remaining Unallocated: {reconciliation.remaining_unallocated_kg} kg
            </div>
          </div>

          <form onSubmit={handleAllocateOrder} className="grid gap-2.5 sm:grid-cols-4 pt-1">
            <select
              required
              className="input-field"
              value={allocDraft.order_id}
              onChange={(e) => setAllocDraft({ ...allocDraft, order_id: e.target.value })}
            >
              {orders.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.order_code} ({o.crop_name} • {o.quantity_kg} kg)
                </option>
              ))}
            </select>
            <select
              required
              className="input-field"
              value={allocDraft.aggregation_item_id}
              onChange={(e) => setAllocDraft({ ...allocDraft, aggregation_item_id: e.target.value })}
            >
              {reconciliation.farmer_lots?.map((l) => (
                <option key={l.aggregation_item_id} value={l.aggregation_item_id}>
                  {l.farmer_name} ({l.remaining_quantity_kg} kg left)
                </option>
              ))}
            </select>
            <input
              required
              type="number"
              min="1"
              className="input-field"
              placeholder="Allocate Qty (kg)"
              value={allocDraft.allocated_quantity_kg}
              onChange={(e) => setAllocDraft({ ...allocDraft, allocated_quantity_kg: e.target.value })}
            />
            <button type="submit" disabled={orders.length === 0} className="btn-primary">
              Allocate to Order
            </button>
          </form>

          {reconciliation.allocations?.length > 0 && (
            <div className="text-xs border-t border-uzhavan-border pt-2 space-y-1">
              <div className="font-semibold text-uzhavan-text">Farmer-Wise Order Allocations</div>
              {reconciliation.allocations.map((a) => (
                <div key={a.id} className="flex flex-wrap justify-between gap-2 text-uzhavan-muted-strong tabular-nums">
                  <span>
                    {a.order_code} ← <strong>{a.farmer_name}</strong>: {a.allocated_quantity_kg} kg @ ₹
                    {a.agreed_price_per_kg}/kg
                  </span>
                  <span className="font-semibold text-uzhavan-primary">Gross ₹{a.gross_amount}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {activeTab === 'contributions' && (
        <div className="space-y-5">
          <section className="card space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text">Farmer-Wise Pool Contributions</h2>
            <div className="space-y-2 text-xs">
              {groups.flatMap((g) =>
                (g.items || []).map((it) => (
                  <div key={it.id} className="card-tonal flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <strong className="text-uzhavan-primary">{g.group_code}</strong> • {g.crop_name} • Committed:{' '}
                      <strong>{it.committed_quantity_kg} kg</strong>
                    </div>
                    <button
                      type="button"
                      onClick={() => inspectGroup(g.id, 'reconciliation')}
                      className="text-uzhavan-primary font-semibold hover:underline"
                    >
                      Verify / Reconcile →
                    </button>
                  </div>
                ))
              )}
            </div>
          </section>

      <form onSubmit={handleCreate} className="card space-y-4">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Plus className="h-4 w-4 text-uzhavan-primary" />
          <span>Create Crop Aggregation Group</span>
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <input
            required
            className="input-field"
            placeholder="Crop Name"
            value={form.crop_name}
            onChange={(e) => setForm({ ...form, crop_name: e.target.value })}
          />
          <input
            className="input-field"
            placeholder="Variety"
            value={form.variety}
            onChange={(e) => setForm({ ...form, variety: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="Village"
            value={form.village}
            onChange={(e) => setForm({ ...form, village: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="District"
            value={form.district}
            onChange={(e) => setForm({ ...form, district: e.target.value })}
          />
          <input
            required
            type="number"
            className="input-field"
            placeholder="Target Quantity (kg)"
            value={form.target_quantity_kg}
            onChange={(e) => setForm({ ...form, target_quantity_kg: e.target.value })}
          />
          <input
            required
            type="date"
            className="input-field"
            value={form.target_harvest_date}
            onChange={(e) => setForm({ ...form, target_harvest_date: e.target.value })}
          />
          <select
            className="input-field"
            value={form.selected_farmer_id}
            onChange={(e) => setForm({ ...form, selected_farmer_id: e.target.value })}
          >
            {farmers.map((f) => (
              <option key={f.id} value={f.id}>
                {f.full_name} ({f.village})
              </option>
            ))}
          </select>
          <input
            type="number"
            className="input-field"
            placeholder="Farmer Committed Qty (kg)"
            value={form.committed_quantity_kg}
            onChange={(e) => setForm({ ...form, committed_quantity_kg: e.target.value })}
          />
          <input
            className="input-field"
            placeholder="Notes"
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
          />
        </div>
        <button type="submit" className="btn-primary">
          Create Aggregation Group
        </button>
      </form>
        </div>
      )}
    </div>
  );
}
