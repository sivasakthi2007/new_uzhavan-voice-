import React, { useEffect, useState } from 'react';
import { Store, Plus, Boxes, Handshake } from 'lucide-react';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import VisualCategoryTile from '../../components/visual/VisualCategoryTile';
import { MarketChainDiagram } from '../../components/visual/WorkflowDiagrams';
import { MARKET_CROP_CATEGORIES, resolveCropImage } from '../../data/visualCatalog';

export default function FpoBuyersPage() {
  const [buyers, setBuyers] = useState([]);
  const [requirements, setRequirements] = useState([]);
  const [aggregations, setAggregations] = useState([]);
  const [harvestListings, setHarvestListings] = useState([]);
  const [preOrders, setPreOrders] = useState([]);
  const [cropFilter, setCropFilter] = useState('all');
  const [bookingForm, setBookingForm] = useState({
    harvest_listing_id: '',
    buyer_id: '',
    requested_quantity_kg: '500',
    offer_price_per_kg: '24.0',
    delivery_location: 'Kumbakonam Hub',
  });
  const [offerDrafts, setOfferDrafts] = useState({});
  const [actionMsg, setActionMsg] = useState('');
  const [actionErr, setActionErr] = useState('');

  const [buyerForm, setBuyerForm] = useState({
    organization_name: '',
    contact_person: '',
    phone: '',
    buyer_type: 'wholesaler',
    location: '',
    district: '',
  });

  const [reqForm, setReqForm] = useState({
    buyer_id: '',
    crop_name: 'Paddy',
    variety: '',
    quantity_kg: '2000',
    delivery_location: '',
    reference_market_price_per_kg: '23.0',
    buyer_offer_price_per_kg: '24.5',
    confirmed_price_per_kg: '',
    expected_delivery_date: '2027-02-20',
    quality_specs: '',
  });

  const loadAll = async () => {
    const [bList, rList, aggList, hlList, poList] = await Promise.all([
      api.listBuyers(),
      api.listBuyerRequirements(),
      api.listAggregations(),
      api.listHarvestListings(),
      api.listPreOrders(),
    ]);
    setBuyers(bList);
    setRequirements(rList);
    setAggregations(aggList);
    setHarvestListings(hlList);
    setPreOrders(poList);
    if (bList.length > 0 && !reqForm.buyer_id) {
      setReqForm((prev) => ({ ...prev, buyer_id: String(bList[0].id) }));
    }
    if (bList.length > 0 && !bookingForm.buyer_id) {
      setBookingForm((prev) => ({ ...prev, buyer_id: String(bList[0].id) }));
    }
    if (hlList.length > 0 && !bookingForm.harvest_listing_id) {
      setBookingForm((prev) => ({ ...prev, harvest_listing_id: String(hlList[0].id) }));
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreatePreOrder = async (e) => {
    e.preventDefault();
    setActionErr('');
    setActionMsg('');
    try {
      const created = await api.createPreOrder({
        harvest_listing_id: Number(bookingForm.harvest_listing_id),
        buyer_id: Number(bookingForm.buyer_id),
        requested_quantity_kg: Number(bookingForm.requested_quantity_kg),
        offer_price_per_kg: Number(bookingForm.offer_price_per_kg),
        delivery_location: bookingForm.delivery_location,
      });
      setActionMsg(`Created pre-order ${created.booking_code} (${created.requested_quantity_kg} kg).`);
      loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const handleBookingAction = async (fn, successMsg) => {
    setActionErr('');
    setActionMsg('');
    try {
      await fn();
      setActionMsg(successMsg);
      loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const handleAddBuyer = async (e) => {
    e.preventDefault();
    const created = await api.createBuyer(buyerForm);
    setBuyerForm({
      organization_name: '',
      contact_person: '',
      phone: '',
      buyer_type: 'wholesaler',
      location: '',
      district: '',
    });
    setReqForm((prev) => ({ ...prev, buyer_id: String(created.id) }));
    loadAll();
  };

  const handleAddReq = async (e) => {
    e.preventDefault();
    await api.createBuyerRequirement({
      ...reqForm,
      buyer_id: Number(reqForm.buyer_id),
      quantity_kg: Number(reqForm.quantity_kg),
      buyer_offer_price_per_kg: Number(reqForm.buyer_offer_price_per_kg),
      reference_market_price_per_kg: reqForm.reference_market_price_per_kg
        ? Number(reqForm.reference_market_price_per_kg)
        : null,
      confirmed_price_per_kg: reqForm.confirmed_price_per_kg ? Number(reqForm.confirmed_price_per_kg) : null,
    });
    loadAll();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text">Buyer Coordination & Produce Linkage</h1>
        <p className="text-xs text-uzhavan-muted">
          Coordinate FPO expected harvests with verified buyer requirements and transparent settlement records.
        </p>
      </div>

      {/* Compact Crop Filter Pills */}
      <div className="flex flex-wrap gap-1.5">
        {MARKET_CROP_CATEGORIES.map((cat) => (
          <button
            key={cat.key}
            type="button"
            onClick={() => {
              setCropFilter(cat.filterValue);
              if (cat.filterValue !== 'all') {
                setReqForm((prev) => ({ ...prev, crop_name: cat.filterValue }));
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

      <MarketChainDiagram lang="en" />

      {actionErr && (
        <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-xs text-uzhavan-danger-text">{actionErr}</div>
      )}
      {actionMsg && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-xs font-semibold text-uzhavan-on-primary-container">
          {actionMsg}
        </div>
      )}

      {/* P0-A: FPO Pre-Order Bookings, Counter-Offers & Order Conversion */}
      <section className="card space-y-4">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2 pb-2 border-b border-uzhavan-border">
          <Handshake className="h-4 w-4 text-uzhavan-primary" />
          <span>Pre-Order Bookings & Negotiations ({preOrders.length})</span>
        </h2>

        <div className="space-y-3">
          {preOrders.map((b) => (
            <div key={b.id} className="card-tonal space-y-2.5 text-xs">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <span className="mono-id text-uzhavan-primary">{b.booking_code}</span> •{' '}
                  <strong>{b.crop_name}</strong> ({b.farmer_name} → {b.buyer_name})
                  <div className="text-uzhavan-muted mt-0.5">
                    Booked: {b.requested_quantity_kg} kg • Listing Remaining: {b.listing_remaining_kg} kg • Offer: ₹
                    {b.agreed_price_per_kg || b.current_offer_price_per_kg}/kg (Mkt Ref:{' '}
                    {b.reference_market_price_per_kg ? `₹${b.reference_market_price_per_kg}/kg` : '—'})
                  </div>
                </div>
                <StatusBadge status={b.booking_status} />
              </div>

              {['requested', 'negotiating'].includes(b.booking_status) && (
                <div className="flex flex-wrap gap-2 pt-1">
                  <input
                    type="number"
                    min="1"
                    className="input-field w-24 min-h-[36px] py-1 text-xs"
                    placeholder="Qty kg"
                    value={offerDrafts[b.id]?.qty ?? b.requested_quantity_kg}
                    onChange={(e) =>
                      setOfferDrafts({ ...offerDrafts, [b.id]: { ...offerDrafts[b.id], qty: e.target.value } })
                    }
                  />
                  <input
                    type="number"
                    step="0.5"
                    className="input-field w-24 min-h-[36px] py-1 text-xs"
                    placeholder="Rate ₹/kg"
                    value={offerDrafts[b.id]?.price ?? b.current_offer_price_per_kg}
                    onChange={(e) =>
                      setOfferDrafts({ ...offerDrafts, [b.id]: { ...offerDrafts[b.id], price: e.target.value } })
                    }
                  />
                  <button
                    type="button"
                    onClick={() =>
                      handleBookingAction(
                        () =>
                          api.submitCounterOffer(b.id, {
                            proposed_quantity_kg: Number(offerDrafts[b.id]?.qty ?? b.requested_quantity_kg),
                            proposed_price_per_kg: Number(offerDrafts[b.id]?.price ?? b.current_offer_price_per_kg),
                          }),
                        `Counter-offer updated for ${b.booking_code}`
                      )
                    }
                    className="btn-secondary py-1 px-2.5 text-xs min-h-[36px]"
                  >
                    Counter-Offer
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      handleBookingAction(
                        () =>
                          api.confirmPreOrder(b.id, {
                            agreed_quantity_kg: b.requested_quantity_kg,
                            agreed_price_per_kg: b.current_offer_price_per_kg,
                          }),
                        `Booking ${b.booking_code} confirmed`
                      )
                    }
                    className="btn-primary py-1 px-2.5 text-xs min-h-[36px]"
                  >
                    Confirm
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      handleBookingAction(
                        () => api.cancelPreOrder(b.id, { reason: 'Cancelled via FPO' }),
                        `Booking ${b.booking_code} cancelled`
                      )
                    }
                    className="btn-secondary py-1 px-2.5 text-xs min-h-[36px] text-uzhavan-danger"
                  >
                    Cancel
                  </button>
                </div>
              )}

              {b.booking_status === 'confirmed' && (
                <button
                  type="button"
                  onClick={() =>
                    handleBookingAction(
                      () => api.convertPreOrderToOrder(b.id),
                      `Booking ${b.booking_code} converted into confirmed Order.`
                    )
                  }
                  className="btn-primary py-1.5 px-3 text-xs min-h-[36px]"
                >
                  Convert to Confirmed Order
                </button>
              )}
            </div>
          ))}
        </div>

        <form onSubmit={handleCreatePreOrder} className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5 pt-3 border-t border-uzhavan-border">
          <select
            required
            className="input-field"
            value={bookingForm.harvest_listing_id}
            onChange={(e) => setBookingForm({ ...bookingForm, harvest_listing_id: e.target.value })}
          >
            {harvestListings.map((hl) => (
              <option key={hl.id} value={hl.id}>
                {hl.listing_code}: {hl.crop_name} ({hl.remaining_quantity_kg} kg left)
              </option>
            ))}
          </select>
          <select
            required
            className="input-field"
            value={bookingForm.buyer_id}
            onChange={(e) => setBookingForm({ ...bookingForm, buyer_id: e.target.value })}
          >
            {buyers.map((b) => (
              <option key={b.id} value={b.id}>
                {b.organization_name}
              </option>
            ))}
          </select>
          <input
            required
            type="number"
            min="1"
            className="input-field"
            placeholder="Book Qty (kg)"
            value={bookingForm.requested_quantity_kg}
            onChange={(e) => setBookingForm({ ...bookingForm, requested_quantity_kg: e.target.value })}
          />
          <input
            required
            type="number"
            step="0.5"
            min="1"
            className="input-field"
            placeholder="Offer ₹/kg"
            value={bookingForm.offer_price_per_kg}
            onChange={(e) => setBookingForm({ ...bookingForm, offer_price_per_kg: e.target.value })}
          />
          <button type="submit" disabled={harvestListings.length === 0} className="btn-primary">
            Book Pre-Order
          </button>
        </form>
      </section>

      {/* Expected FPO Harvest Supply Summary */}
      <section className="card space-y-3">
        <div className="flex items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <Boxes className="h-4 w-4 text-uzhavan-primary" />
            <span>FPO Expected Harvest Lots Available for Coordination</span>
          </h2>
        </div>
        {aggregations.length === 0 ? (
          <p className="text-sm text-uzhavan-muted">No harvest aggregation lots recorded yet.</p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {aggregations.map((g) => (
              <div key={g.id} className="rounded-lg border border-uzhavan-border bg-uzhavan-bg p-3 space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-uzhavan-primary">{g.group_code}</span>
                  <StatusBadge status={g.status} />
                </div>
                <div className="font-medium text-sm text-uzhavan-text">
                  {g.crop_name} ({g.variety || 'Standard'})
                </div>
                <div className="text-uzhavan-muted">
                  Committed: {g.collected_quantity_kg} / {g.target_quantity_kg} kg • {g.village}
                </div>
                <div className="text-uzhavan-muted">Expected harvest: {g.target_harvest_date}</div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Buyer Requirements (Responsive Table on Desktop, Cards on Mobile) */}
      <section className="card p-0 overflow-hidden">
        <div className="px-4 py-3 border-b border-uzhavan-border bg-uzhavan-bg text-sm font-semibold text-uzhavan-text">
          Registered Buyer Requirements ({requirements.length})
        </div>

        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-uzhavan-border bg-uzhavan-bg/60 text-xs text-uzhavan-muted">
              <tr>
                <th className="px-4 py-3 font-medium">Buyer & Crop</th>
                <th className="px-4 py-3 font-medium">Quantity & Delivery</th>
                <th className="px-4 py-3 font-medium">Reference Market Rate</th>
                <th className="px-4 py-3 font-medium">Buyer Indicative Rate</th>
                <th className="px-4 py-3 font-medium">Confirmed Rate</th>
                <th className="px-4 py-3 font-medium">Coordination Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-uzhavan-border">
              {requirements
                .filter((r) => cropFilter === 'all' || r.crop_name.toLowerCase().includes(cropFilter.toLowerCase()))
                .map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3">
                    <div className="font-medium text-uzhavan-text">
                      {r.crop_name} ({r.variety || 'Standard'})
                    </div>
                    <div className="text-xs text-uzhavan-muted">{r.buyer_name}</div>
                  </td>
                  <td className="px-4 py-3 text-xs">
                    <div className="font-medium text-uzhavan-text tabular-nums">{r.quantity_kg} kg</div>
                    <div className="text-uzhavan-muted">
                      {r.delivery_location} • {r.expected_delivery_date}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-uzhavan-muted tabular-nums">
                    {r.reference_market_price_per_kg ? `₹${r.reference_market_price_per_kg}/kg` : 'Not recorded'}
                  </td>
                  <td className="px-4 py-3 text-xs text-uzhavan-text tabular-nums">
                    ₹{r.buyer_offer_price_per_kg}/kg
                  </td>
                  <td className="px-4 py-3 text-xs font-medium text-uzhavan-primary tabular-nums">
                    {r.confirmed_price_per_kg ? `₹${r.confirmed_price_per_kg}/kg` : 'Pending FPO confirmation'}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={r.connection_status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="md:hidden divide-y divide-uzhavan-border">
          {requirements
            .filter((r) => cropFilter === 'all' || r.crop_name.toLowerCase().includes(cropFilter.toLowerCase()))
            .map((r) => (
            <div key={r.id} className="p-4 space-y-2 text-xs">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="font-semibold text-sm text-uzhavan-text truncate">
                    {r.crop_name} ({r.variety || 'Standard'})
                  </div>
                  <div className="text-uzhavan-muted truncate">{r.buyer_name}</div>
                </div>
                <StatusBadge status={r.connection_status} />
              </div>
              <div className="text-uzhavan-text">
                Quantity: <strong>{r.quantity_kg} kg</strong> • Delivery: {r.delivery_location} ({r.expected_delivery_date})
              </div>
              <div className="grid grid-cols-3 gap-2 pt-1 text-[11px] text-uzhavan-muted">
                <div>
                  <div>Ref Market</div>
                  <div className="font-medium text-uzhavan-text">
                    {r.reference_market_price_per_kg ? `₹${r.reference_market_price_per_kg}/kg` : '—'}
                  </div>
                </div>
                <div>
                  <div>Indicative</div>
                  <div className="font-medium text-uzhavan-text">₹{r.buyer_offer_price_per_kg}/kg</div>
                </div>
                <div>
                  <div>Confirmed</div>
                  <div className="font-medium text-uzhavan-primary">
                    {r.confirmed_price_per_kg ? `₹${r.confirmed_price_per_kg}/kg` : 'Pending'}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Registered Buyers & Verification Queue */}
      <section className="card space-y-3">
        <h2 className="text-sm font-semibold text-uzhavan-text">Buyer Organizations ({buyers.length})</h2>
        <div className="grid gap-2.5 sm:grid-cols-2 text-xs">
          {buyers.map((b) => (
            <div key={b.id} className="card-tonal flex items-center justify-between gap-2">
              <div className="min-w-0">
                <div className="font-semibold text-uzhavan-text truncate">{b.organization_name}</div>
                <div className="text-uzhavan-muted truncate">
                  {b.contact_person} • {b.location}, {b.district} ({b.buyer_type})
                </div>
              </div>
              {b.verified_status !== 'verified' ? (
                <button
                  type="button"
                  onClick={() => handleBookingAction(() => api.verifyBuyer(b.id, 'verified'), `Verified ${b.organization_name}`)}
                  className="btn-primary py-1 px-2.5 text-xs min-h-[34px] shrink-0"
                >
                  Verify Buyer
                </button>
              ) : (
                <StatusBadge status="verified" />
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Forms */}
      <div className="grid gap-4 md:grid-cols-2">
        <form onSubmit={handleAddBuyer} className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <Store className="h-4 w-4 text-uzhavan-primary" />
            <span>Register Buyer Organization</span>
          </h2>
          <input
            required
            className="input-field"
            placeholder="Organization Name *"
            value={buyerForm.organization_name}
            onChange={(e) => setBuyerForm({ ...buyerForm, organization_name: e.target.value })}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              required
              className="input-field"
              placeholder="Contact Person *"
              value={buyerForm.contact_person}
              onChange={(e) => setBuyerForm({ ...buyerForm, contact_person: e.target.value })}
            />
            <input
              required
              className="input-field"
              placeholder="Phone *"
              value={buyerForm.phone}
              onChange={(e) => setBuyerForm({ ...buyerForm, phone: e.target.value })}
            />
            <input
              required
              className="input-field"
              placeholder="Location *"
              value={buyerForm.location}
              onChange={(e) => setBuyerForm({ ...buyerForm, location: e.target.value })}
            />
            <input
              required
              className="input-field"
              placeholder="District *"
              value={buyerForm.district}
              onChange={(e) => setBuyerForm({ ...buyerForm, district: e.target.value })}
            />
          </div>
          <button type="submit" className="btn-primary">
            Save Buyer
          </button>
        </form>

        <form onSubmit={handleAddReq} className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <Plus className="h-4 w-4 text-uzhavan-primary" />
            <span>Log Buyer Requirement</span>
          </h2>
          <select
            required
            className="input-field"
            value={reqForm.buyer_id}
            onChange={(e) => setReqForm({ ...reqForm, buyer_id: e.target.value })}
          >
            {buyers.map((b) => (
              <option key={b.id} value={b.id}>
                {b.organization_name} ({b.district})
              </option>
            ))}
          </select>
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              required
              className="input-field"
              placeholder="Crop *"
              value={reqForm.crop_name}
              onChange={(e) => setReqForm({ ...reqForm, crop_name: e.target.value })}
            />
            <input
              required
              type="number"
              className="input-field"
              placeholder="Quantity (kg) *"
              value={reqForm.quantity_kg}
              onChange={(e) => setReqForm({ ...reqForm, quantity_kg: e.target.value })}
            />
            <input
              required
              className="input-field"
              placeholder="Delivery Location *"
              value={reqForm.delivery_location}
              onChange={(e) => setReqForm({ ...reqForm, delivery_location: e.target.value })}
            />
            <input
              required
              type="date"
              className="input-field"
              value={reqForm.expected_delivery_date}
              onChange={(e) => setReqForm({ ...reqForm, expected_delivery_date: e.target.value })}
            />
            <input
              type="number"
              step="0.5"
              className="input-field"
              placeholder="Reference Market ₹/kg"
              value={reqForm.reference_market_price_per_kg}
              onChange={(e) => setReqForm({ ...reqForm, reference_market_price_per_kg: e.target.value })}
            />
            <input
              required
              type="number"
              step="0.5"
              className="input-field"
              placeholder="Buyer Indicative ₹/kg *"
              value={reqForm.buyer_offer_price_per_kg}
              onChange={(e) => setReqForm({ ...reqForm, buyer_offer_price_per_kg: e.target.value })}
            />
          </div>
          <button type="submit" disabled={buyers.length === 0} className="btn-primary">
            Save Requirement
          </button>
        </form>
      </div>
    </div>
  );
}
