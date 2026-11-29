import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Truck, Plus, Calculator } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import { LogisticsFlowDiagram } from '../../components/visual/WorkflowDiagrams';
import { resolveCropImage } from '../../data/visualCatalog';

export default function FpoOrdersPage() {
  const { lang } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') || 'all';
  const [orderTab, setOrderTab] = useState(
    ['all', 'confirmed', 'in_progress', 'delivered'].includes(initialTab) ? initialTab : 'all'
  );
  const [orders, setOrders] = useState([]);
  const [buyers, setBuyers] = useState([]);
  const [groups, setGroups] = useState([]);
  const [transporters, setTransporters] = useState([]);
  const [transportJobs, setTransportJobs] = useState([]);
  const [transportFilter, setTransportFilter] = useState('all');
  const [activeNetOrder, setActiveNetOrder] = useState(null);
  const [netDraft, setNetDraft] = useState({
    estimated_transport_cost: '0',
    estimated_loading_cost: '0',
    estimated_commission_cost: '0',
    estimated_storage_cost: '0',
    estimated_wastage_cost: '0',
    estimated_other_expenses: '0',
    actual_transport_cost: '0',
    actual_loading_cost: '0',
    actual_commission_cost: '0',
    actual_storage_cost: '0',
    wastage_kg: '0',
    actual_other_expenses: '0',
    notes: '',
  });
  const [netResult, setNetResult] = useState(null);

  const [form, setForm] = useState({
    buyer_id: '',
    aggregation_group_id: '',
    crop_name: 'Paddy',
    quantity_kg: '1500',
    agreed_price_per_kg: '24.5',
    delivery_location: 'Thanjavur Hub',
  });

  const [logisticsLocation, setLogisticsLocation] = useState({});

  const loadAll = async () => {
    const [oList, bList, gList, trList, jobList] = await Promise.all([
      api.listOrders(),
      api.listBuyers(),
      api.listAggregations(),
      api.listTransporters().catch(() => []),
      api.listTransportJobs().catch(() => []),
    ]);
    setOrders(oList);
    setBuyers(bList);
    setGroups(gList);
    setTransporters(trList);
    setTransportJobs(jobList);
    if (bList.length > 0 && !form.buyer_id) {
      setForm((prev) => ({ ...prev, buyer_id: String(bList[0].id) }));
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreateOrder = async (e) => {
    e.preventDefault();
    await api.createOrder({
      buyer_id: Number(form.buyer_id),
      aggregation_group_id: form.aggregation_group_id ? Number(form.aggregation_group_id) : null,
      crop_name: form.crop_name,
      quantity_kg: Number(form.quantity_kg),
      agreed_price_per_kg: Number(form.agreed_price_per_kg),
      delivery_location: form.delivery_location,
    });
    loadAll();
  };

  const handleAdvanceTransport = async (order, nextTransport, nextOrderStatus) => {
    await api.updateOrder(order.id, {
      transport_status: nextTransport,
      order_status: nextOrderStatus,
      location: logisticsLocation[order.id] || order.delivery_location,
      notes: `Transport updated to ${nextTransport}`,
    });
    loadAll();
  };

  const openNetCalculator = async (order) => {
    setActiveNetOrder(order);
    const bd = await api.getOrderNetReturn(order.id);
    setNetResult(bd);
    setNetDraft({
      estimated_transport_cost: String(bd.estimated_transport_cost ?? 0),
      estimated_loading_cost: String(bd.estimated_loading_cost ?? 0),
      estimated_commission_cost: String(bd.estimated_commission_cost ?? 0),
      estimated_storage_cost: String(bd.estimated_storage_cost ?? 0),
      estimated_wastage_cost: String(bd.estimated_wastage_cost ?? 0),
      estimated_other_expenses: String(bd.estimated_other_expenses ?? 0),
      actual_transport_cost: String(bd.actual_transport_cost ?? 0),
      actual_loading_cost: String(bd.actual_loading_cost ?? 0),
      actual_commission_cost: String(bd.actual_commission_cost ?? 0),
      actual_storage_cost: String(bd.actual_storage_cost ?? 0),
      wastage_kg: String(bd.wastage_kg ?? 0),
      actual_other_expenses: String(bd.actual_other_expenses ?? 0),
      notes: bd.notes || '',
    });
  };

  const handleSaveNetReturn = async (e) => {
    e.preventDefault();
    if (!activeNetOrder) return;
    const saved = await api.saveOrderNetReturn(activeNetOrder.id, {
      estimated_transport_cost: Number(netDraft.estimated_transport_cost),
      estimated_loading_cost: Number(netDraft.estimated_loading_cost),
      estimated_commission_cost: Number(netDraft.estimated_commission_cost),
      estimated_storage_cost: Number(netDraft.estimated_storage_cost),
      estimated_wastage_cost: Number(netDraft.estimated_wastage_cost),
      estimated_other_expenses: Number(netDraft.estimated_other_expenses),
      actual_transport_cost: Number(netDraft.actual_transport_cost),
      actual_loading_cost: Number(netDraft.actual_loading_cost),
      actual_commission_cost: Number(netDraft.actual_commission_cost),
      actual_storage_cost: Number(netDraft.actual_storage_cost),
      wastage_kg: Number(netDraft.wastage_kg),
      actual_other_expenses: Number(netDraft.actual_other_expenses),
      is_finalized: true,
      notes: netDraft.notes,
    });
    setNetResult(saved);
  };

  const matchesOrderTab = (o) => {
    if (orderTab === 'confirmed') return o.order_status === 'confirmed';
    if (orderTab === 'in_progress') {
      return ['planned', 'scheduled', 'pickup_scheduled', 'loading', 'in_transit'].includes(o.transport_status);
    }
    if (orderTab === 'delivered') return o.transport_status === 'delivered' || o.order_status === 'completed';
    return true;
  };

  const displayedOrders = orders.filter(
    (o) => matchesOrderTab(o) && (transportFilter === 'all' || o.transport_status === transportFilter)
  );

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text">Orders & Logistics</h1>
        <p className="text-xs text-uzhavan-muted">Coordinate FPO dispatch schedules, warehouse loading, and delivery checkpoints.</p>
      </div>

      <LogisticsFlowDiagram
        lang="en"
        selectedStatus={transportFilter}
        onSelectStatus={setTransportFilter}
      />

      <HorizontalTabs
        lang={lang}
        activeTab={orderTab}
        onChange={(id) => {
          setOrderTab(id);
          setSearchParams(id === 'all' ? {} : { tab: id }, { replace: true });
        }}
        ariaLabel="FPO orders workflow tabs"
        tabs={[
          { id: 'all', labelTa: 'அனைத்து ஆர்டர்கள்', labelEn: 'All Orders', count: orders.length },
          { id: 'confirmed', labelTa: 'உறுதியானது', labelEn: 'Confirmed', count: orders.filter((o) => o.order_status === 'confirmed').length },
          { id: 'in_progress', labelTa: 'செயல்பாட்டில்', labelEn: 'In Progress', count: orders.filter((o) => ['planned', 'scheduled', 'pickup_scheduled', 'loading', 'in_transit'].includes(o.transport_status)).length },
          { id: 'delivered', labelTa: 'விநியோகம் முடிந்தது', labelEn: 'Delivered', count: orders.filter((o) => o.transport_status === 'delivered' || o.order_status === 'completed').length },
        ]}
      />

      <div className="space-y-4">
        {displayedOrders.map((o) => (
          <div key={o.id} className="card space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="text-xs font-semibold text-uzhavan-primary">{o.order_code}</div>
                <h2 className="font-semibold text-uzhavan-text flex items-center gap-2">
                  <Truck className="h-4 w-4 text-uzhavan-primary shrink-0" />
                  <span>
                    {o.crop_name} — {o.quantity_kg} kg @ ₹{o.agreed_price_per_kg}/kg (₹{o.total_amount})
                  </span>
                </h2>
                <p className="text-xs text-uzhavan-muted">
                  Buyer: {o.buyer_name} • Delivery: {o.delivery_location}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <StatusBadge status={o.transport_status} />
                <StatusBadge status={o.order_status} />
              </div>
            </div>

            {o.logistics_updates?.length > 0 && (
              <ul className="divide-y divide-uzhavan-border border-t border-uzhavan-border pt-2 text-xs">
                {o.logistics_updates.map((lu) => (
                  <li key={lu.id} className="py-1.5 flex flex-wrap justify-between gap-2">
                    <span>
                      <strong>{lu.transport_status}</strong> at {lu.location}{' '}
                      {lu.vehicle_info ? `(${lu.vehicle_info})` : ''}
                    </span>
                    <span className="text-uzhavan-muted">{lu.updated_by}</span>
                  </li>
                ))}
              </ul>
            )}

            <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-uzhavan-border">
              <input
                className="input-field flex-1 min-w-[180px] py-1.5 text-xs min-h-[38px]"
                placeholder="Checkpoint location..."
                value={logisticsLocation[o.id] || ''}
                onChange={(e) => setLogisticsLocation({ ...logisticsLocation, [o.id]: e.target.value })}
              />
              <button
                type="button"
                onClick={() => handleAdvanceTransport(o, 'in_transit', 'dispatched')}
                className="btn-secondary py-1.5 px-3 text-xs min-h-[38px]"
              >
                Mark In Transit
              </button>
              <button
                type="button"
                onClick={() => handleAdvanceTransport(o, 'delivered', 'delivered')}
                className="btn-primary py-1.5 px-3 text-xs min-h-[38px]"
              >
                Mark Delivered
              </button>
              <button
                type="button"
                onClick={() => openNetCalculator(o)}
                className="btn-subtle-accent py-1.5 px-3 text-xs min-h-[38px]"
              >
                <Calculator className="h-3.5 w-3.5" />
                <span>Net Return</span>
              </button>
              <button
                type="button"
                onClick={async () => {
                  await api.createTransportJob({
                    order_id: o.id,
                    pickup_location: 'FPO Collection Hub',
                    drop_location: o.delivery_location,
                    cargo_weight_kg: o.quantity_kg,
                    estimated_transport_cost: 1500,
                  });
                  loadAll();
                }}
                className="btn-secondary py-1.5 px-3 text-xs min-h-[38px]"
              >
                Request Transporter
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* P0-E FPO Transport Jobs & Transporter Verification */}
      <section className="card space-y-4">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Truck className="h-4 w-4 text-uzhavan-primary" />
          <span>Transporter Verification & Dispatch Jobs ({transportJobs.length})</span>
        </h2>

        {transporters.length > 0 && (
          <div className="grid gap-2 sm:grid-cols-2 text-xs">
            {transporters.map((tr) => (
              <div key={tr.id} className="card-tonal flex items-center justify-between gap-2">
                <div>
                  <div className="font-semibold text-uzhavan-text">
                    {tr.full_name} ({tr.district})
                  </div>
                  <div className="text-uzhavan-muted">
                    {tr.transporter_code} • {tr.vehicles?.length || 0} vehicle(s)
                  </div>
                </div>
                {tr.verification_status !== 'verified' ? (
                  <button
                    type="button"
                    onClick={async () => {
                      await api.verifyTransporter(tr.id, 'verified');
                      loadAll();
                    }}
                    className="btn-primary py-1 px-2.5 text-xs min-h-[34px]"
                  >
                    Verify
                  </button>
                ) : (
                  <StatusBadge status="verified" />
                )}
              </div>
            ))}
          </div>
        )}

        {transportJobs.length > 0 && (
          <div className="space-y-2 text-xs">
            {transportJobs.map((tj) => {
              const allVehicles = transporters
                .filter((t) => t.verification_status === 'verified')
                .flatMap((t) => (t.vehicles || []).map((v) => ({ ...v, trName: t.full_name })));
              return (
                <div key={tj.id} className="card-tonal flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="mono-id text-uzhavan-primary">{tj.job_code}</span> • {tj.order_code} (
                    {tj.cargo_weight_kg} kg) • {tj.pickup_location} → {tj.drop_location}
                    <div className="text-uzhavan-muted">
                      Vehicle: {tj.vehicle_number || 'Unassigned'} • Est ₹{tj.estimated_transport_cost} / Actual ₹
                      {tj.actual_transport_cost}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={tj.job_status} />
                    {tj.job_status === 'requested' && allVehicles.length > 0 && (
                      <button
                        type="button"
                        onClick={async () => {
                          const fit = allVehicles.find((v) => v.capacity_kg >= tj.cargo_weight_kg) || allVehicles[0];
                          await api.assignTransportVehicle(tj.id, { vehicle_id: fit.id });
                          loadAll();
                        }}
                        className="btn-secondary py-1 px-2.5 text-xs min-h-[34px]"
                      >
                        Assign Vehicle
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {activeNetOrder && netResult && (
        <form onSubmit={handleSaveNetReturn} className="card space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Calculator className="h-4 w-4 text-uzhavan-primary" />
              <span>Actual Net Return Calculator — {activeNetOrder.order_code}</span>
            </h2>
            <span className="text-xs font-semibold text-uzhavan-primary tabular-nums">
              Gross ₹{netResult.gross_selling_value} → Actual Net ₹{netResult.actual_net_return}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs card-tonal tabular-nums">
            <div>
              <div className="text-uzhavan-muted">Market Ref Price</div>
              <div className="font-semibold">
                {netResult.reference_market_price_per_kg ? `₹${netResult.reference_market_price_per_kg}/kg` : 'Not recorded'}
              </div>
            </div>
            <div>
              <div className="text-uzhavan-muted">Buyer Offer Price</div>
              <div className="font-semibold">
                {netResult.buyer_offer_price_per_kg ? `₹${netResult.buyer_offer_price_per_kg}/kg` : 'Not recorded'}
              </div>
            </div>
            <div>
              <div className="text-uzhavan-muted">Final Agreed Price</div>
              <div className="font-semibold text-uzhavan-primary">₹{netResult.final_agreed_price_per_kg}/kg</div>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6 text-xs">
            {[
              ['actual_transport_cost', 'Actual Transport ₹'],
              ['actual_loading_cost', 'Actual Loading ₹'],
              ['actual_commission_cost', 'Actual Commission ₹'],
              ['actual_storage_cost', 'Actual Storage ₹'],
              ['wastage_kg', 'Wastage (kg)'],
              ['actual_other_expenses', 'Actual Other ₹'],
              ['estimated_transport_cost', 'Est Transport ₹'],
              ['estimated_loading_cost', 'Est Loading ₹'],
              ['estimated_commission_cost', 'Est Commission ₹'],
              ['estimated_storage_cost', 'Est Storage ₹'],
              ['estimated_wastage_cost', 'Est Wastage ₹'],
              ['estimated_other_expenses', 'Est Other ₹'],
            ].map(([field, label]) => (
              <div key={field}>
                <label className="block text-[11px] text-uzhavan-muted mb-1">{label}</label>
                <input
                  type="number"
                  min="0"
                  step="0.5"
                  className="input-field py-1.5 text-xs min-h-[36px]"
                  value={netDraft[field]}
                  onChange={(e) => setNetDraft({ ...netDraft, [field]: e.target.value })}
                />
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-uzhavan-border text-xs tabular-nums">
            <div>
              Estimated Net: <strong>₹{netResult.estimated_net_return}</strong> • Actual Net:{' '}
              <strong className="text-uzhavan-primary">₹{netResult.actual_net_return}</strong> (₹
              {netResult.net_realized_per_kg}/kg)
            </div>
            <button type="submit" className="btn-primary py-1.5 px-4 text-xs min-h-[38px]">
              Save & Recalculate Net Return
            </button>
          </div>
        </form>
      )}

      <form onSubmit={handleCreateOrder} className="card space-y-4">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Plus className="h-4 w-4 text-uzhavan-primary" />
          <span>Create Order</span>
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <select
            required
            className="input-field"
            value={form.buyer_id}
            onChange={(e) => setForm({ ...form, buyer_id: e.target.value })}
          >
            {buyers.map((b) => (
              <option key={b.id} value={b.id}>
                {b.organization_name}
              </option>
            ))}
          </select>
          <select
            className="input-field"
            value={form.aggregation_group_id}
            onChange={(e) => setForm({ ...form, aggregation_group_id: e.target.value })}
          >
            <option value="">Optional Aggregation Group</option>
            {groups.map((g) => (
              <option key={g.id} value={g.id}>
                {g.group_code} ({g.crop_name})
              </option>
            ))}
          </select>
          <input
            required
            className="input-field"
            placeholder="Crop Name"
            value={form.crop_name}
            onChange={(e) => setForm({ ...form, crop_name: e.target.value })}
          />
          <input
            required
            type="number"
            className="input-field"
            placeholder="Quantity (kg)"
            value={form.quantity_kg}
            onChange={(e) => setForm({ ...form, quantity_kg: e.target.value })}
          />
          <input
            required
            type="number"
            step="0.5"
            className="input-field"
            placeholder="Agreed Price ₹/kg"
            value={form.agreed_price_per_kg}
            onChange={(e) => setForm({ ...form, agreed_price_per_kg: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="Delivery Location"
            value={form.delivery_location}
            onChange={(e) => setForm({ ...form, delivery_location: e.target.value })}
          />
        </div>
        <button type="submit" disabled={buyers.length === 0} className="btn-primary">
          Create Order & Payment Tracker
        </button>
      </form>
    </div>
  );
}
