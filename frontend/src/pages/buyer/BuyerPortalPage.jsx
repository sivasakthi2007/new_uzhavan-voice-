import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Store, Plus, Handshake, Truck, IndianRupee, CheckCircle2, Sparkles, MessageCircle } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import VisualCategoryTile from '../../components/visual/VisualCategoryTile';
import { MARKET_CROP_CATEGORIES, resolveCropImage } from '../../data/visualCatalog';

export default function BuyerPortalPage() {
  const { lang } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') || 'available';
  const [activeTab, setActiveTab] = useState(
    ['available', 'requirements', 'preorders', 'orders'].includes(initialTab) ? initialTab : 'available'
  );
  const [profile, setProfile] = useState(null);
  const [requirements, setRequirements] = useState([]);
  const [listings, setListings] = useState([]);
  const [preOrders, setPreOrders] = useState([]);
  const [orders, setOrders] = useState([]);
  const [paymentData, setPaymentData] = useState(null);
  const [matches, setMatches] = useState([]);
  const [chatMap, setChatMap] = useState({});
  const [chatInput, setChatInput] = useState({});
  const [cropFilter, setCropFilter] = useState('all');

  const [reqForm, setReqForm] = useState({
    crop_name: 'Paddy',
    variety: '',
    quantity_kg: '2000',
    delivery_location: '',
    buyer_offer_price_per_kg: '24.5',
    reference_market_price_per_kg: '',
    expected_delivery_date: new Date(Date.now() + 21 * 86400000).toISOString().slice(0, 10),
    quality_specs: '',
  });
  const [bookDrafts, setBookDrafts] = useState({});
  const [counterDrafts, setCounterDrafts] = useState({});
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const loadAll = async () => {
    try {
      const [prof, reqs, hLists, poList, oList, pData, matchList] = await Promise.all([
        api.getBuyerProfile(),
        api.listMyBuyerRequirements(),
        api.listHarvestListings(),
        api.listPreOrders(),
        api.listOrders(),
        api.listPayments(),
        api.listExplainableMatches().catch(() => []),
      ]);
      setProfile(prof);
      setRequirements(reqs);
      setListings(hLists);
      setPreOrders(poList);
      setOrders(oList);
      setPaymentData(pData);
      setMatches(matchList);
      if (prof?.location && !reqForm.delivery_location) {
        setReqForm((prev) => ({ ...prev, delivery_location: prof.location }));
      }
    } catch (e) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreateDemand = async (e) => {
    e.preventDefault();
    setErr('');
    setMsg('');
    try {
      await api.createMyBuyerRequirement({
        ...reqForm,
        quantity_kg: Number(reqForm.quantity_kg),
        buyer_offer_price_per_kg: Number(reqForm.buyer_offer_price_per_kg),
        reference_market_price_per_kg: reqForm.reference_market_price_per_kg
          ? Number(reqForm.reference_market_price_per_kg)
          : null,
      });
      setReqForm((prev) => ({ ...prev, variety: '', quality_specs: '' }));
      setMsg('Crop demand published for FPO & farmer matching.');
      await loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const handleSendOffer = async (listing) => {
    const d = bookDrafts[listing.id] || {};
    const qty = Number(d.qty || Math.min(500, listing.remaining_quantity_kg));
    const price = Number(d.price || listing.expected_price_per_kg);
    setErr('');
    setMsg('');
    try {
      const created = await api.createPreOrder({
        harvest_listing_id: listing.id,
        requested_quantity_kg: qty,
        offer_price_per_kg: price,
        delivery_location: profile?.location || 'Buyer Hub',
      });
      setMsg(`Pre-order offer ${created.booking_code} submitted for ${qty} kg.`);
      await loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const runBookingOp = async (fn, successMsg) => {
    setErr('');
    setMsg('');
    try {
      await fn();
      setMsg(successMsg);
      await loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const filteredListings = listings.filter(
    (l) => cropFilter === 'all' || l.crop_name.toLowerCase().includes(cropFilter.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-uzhavan-text">
            {profile?.organization_name || 'Buyer Procurement Portal'}
          </h1>
          <p className="text-xs text-uzhavan-muted-strong">
            {profile ? `${profile.contact_person} • ${profile.location}, ${profile.district}` : 'Procurement Desk'}
          </p>
        </div>
        {profile && (
          <div className="flex items-center gap-2 text-xs">
            <span className="capitalize text-uzhavan-muted">{profile.buyer_type}</span>
            <StatusBadge status={profile.verified_status} />
          </div>
        )}
      </div>

      {err && <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-xs text-uzhavan-danger-text">{err}</div>}
      {msg && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-xs font-semibold text-uzhavan-on-primary-container flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{msg}</span>
        </div>
      )}

      <HorizontalTabs
        lang={lang}
        activeTab={activeTab}
        onChange={(tabId) => {
          setActiveTab(tabId);
          setSearchParams(tabId === 'available' ? {} : { tab: tabId }, { replace: true });
        }}
        ariaLabel="Buyer workflow tabs"
        tabs={[
          { id: 'available', labelTa: 'கிடைக்கும் பயிர்கள்', labelEn: 'Crops Available', count: filteredListings.length },
          { id: 'requirements', labelTa: 'வாங்குபவர் தேவைகள்', labelEn: 'Buyer Requirements', count: requirements.length },
          { id: 'preorders', labelTa: 'முன்பதிவு & பேரம்', labelEn: 'Pre-Bookings', count: preOrders.length },
          { id: 'orders', labelTa: 'ஆர்டர் & போக்குவரத்து', labelEn: 'Orders & Tracking', count: orders.length },
        ]}
      />

      {/* Compact Category Pills (Crops Available) */}
      {activeTab === 'available' && (
      <>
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
            {lang === 'ta' ? cat.titleTa : cat.titleEn}
          </button>
        ))}
      </div>

      {/* Upcoming Farmer Harvest Lots -> Pre-Order Request */}
      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Store className="h-4 w-4 text-uzhavan-primary" />
          <span>Upcoming Farmer Harvest Lots ({filteredListings.length})</span>
        </h2>

        <div className="grid gap-3 md:grid-cols-2">
          {filteredListings.map((l) => (
            <article key={l.id} className="card space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-3 min-w-0">
                  <img
                    src={resolveCropImage(l.crop_name)}
                    alt={l.crop_name}
                    className="h-14 w-16 rounded-lg object-cover border border-uzhavan-border shrink-0"
                  />
                  <div className="min-w-0">
                    <div className="mono-id text-uzhavan-primary">{l.listing_code}</div>
                    <h3 className="text-sm font-semibold text-uzhavan-text truncate">
                      {l.crop_name} {l.variety ? `(${l.variety})` : ''} • Grade {l.quality_grade}
                    </h3>
                    <p className="text-xs text-uzhavan-muted">
                      {l.farmer_name} • {l.harvest_location} • {l.expected_harvest_date}
                    </p>
                  </div>
                </div>
                <StatusBadge status={l.listing_status} />
              </div>

              <div className="text-xs card-tonal flex flex-wrap justify-between gap-2 tabular-nums">
                <span>
                  Remaining: <strong>{l.remaining_quantity_kg} kg</strong> / {l.total_available_kg} kg
                </span>
                <span>
                  Expected: <strong className="text-uzhavan-primary">₹{l.expected_price_per_kg}/kg</strong>
                </span>
              </div>

              {l.remaining_quantity_kg > 0 && (
                <div className="flex flex-wrap gap-2 pt-1">
                  <input
                    type="number"
                    min="1"
                    max={l.remaining_quantity_kg}
                    className="input-field w-28 min-h-[36px] py-1 text-xs"
                    placeholder="Qty kg"
                    value={bookDrafts[l.id]?.qty ?? Math.min(500, l.remaining_quantity_kg)}
                    onChange={(e) => setBookDrafts({ ...bookDrafts, [l.id]: { ...bookDrafts[l.id], qty: e.target.value } })}
                  />
                  <input
                    type="number"
                    step="0.5"
                    className="input-field w-28 min-h-[36px] py-1 text-xs"
                    placeholder="Offer ₹/kg"
                    value={bookDrafts[l.id]?.price ?? l.expected_price_per_kg}
                    onChange={(e) =>
                      setBookDrafts({ ...bookDrafts, [l.id]: { ...bookDrafts[l.id], price: e.target.value } })
                    }
                  />
                  <button
                    type="button"
                    onClick={() => handleSendOffer(l)}
                    className="btn-primary py-1 px-3 text-xs min-h-[36px]"
                  >
                    Pre-Order Offer
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      </section>

      {/* Explainable Buyer-Harvest Recommendations (under Crops Available) */}
      {matches.length > 0 && (
        <section className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-uzhavan-primary" />
            <span>Explainable Harvest Recommendations</span>
          </h2>
          <div className="grid gap-3 md:grid-cols-2 text-xs">
            {matches.slice(0, 4).map((m) => (
              <div key={`${m.requirement_id}-${m.listing_id}`} className="card-tonal space-y-1.5">
                <div className="flex justify-between gap-2 font-semibold text-uzhavan-text">
                  <span>
                    {m.crop_name} ({m.listing_code}) — {m.farmer_name}
                  </span>
                  <span className="text-uzhavan-primary">
                    {m.match_score}/100 ({m.match_grade})
                  </span>
                </div>
                <ul className="list-disc pl-4 text-uzhavan-muted-strong space-y-0.5">
                  {(m.explanations || []).map((ex) => (
                    <li key={ex}>{ex}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}
      </>
      )}

      {/* Active Offers & Negotiations */}
      {activeTab === 'preorders' && (
      <section className="card space-y-3">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Handshake className="h-4 w-4 text-uzhavan-primary" />
          <span>My Offers & Negotiations ({preOrders.length})</span>
        </h2>
        {preOrders.length === 0 ? (
          <p className="text-sm text-uzhavan-muted">No pre-order offers submitted yet.</p>
        ) : (
          <div className="space-y-2.5 text-xs">
            {preOrders.map((b) => (
              <div key={b.id} className="card-tonal space-y-2">
                <div className="flex flex-wrap justify-between gap-2">
                  <span>
                    <strong className="text-uzhavan-primary">{b.booking_code}</strong> • {b.crop_name} ({b.farmer_name}) •{' '}
                    {b.requested_quantity_kg} kg @ ₹{b.agreed_price_per_kg || b.current_offer_price_per_kg}/kg
                  </span>
                  <StatusBadge status={b.booking_status} />
                </div>
                {['requested', 'negotiating'].includes(b.booking_status) && (
                  <div className="flex flex-wrap gap-2">
                    <input
                      type="number"
                      className="input-field w-24 min-h-[34px] py-1 text-xs"
                      value={counterDrafts[b.id]?.qty ?? b.requested_quantity_kg}
                      onChange={(e) =>
                        setCounterDrafts({ ...counterDrafts, [b.id]: { ...counterDrafts[b.id], qty: e.target.value } })
                      }
                    />
                    <input
                      type="number"
                      step="0.5"
                      className="input-field w-24 min-h-[34px] py-1 text-xs"
                      value={counterDrafts[b.id]?.price ?? b.current_offer_price_per_kg}
                      onChange={(e) =>
                        setCounterDrafts({ ...counterDrafts, [b.id]: { ...counterDrafts[b.id], price: e.target.value } })
                      }
                    />
                    <button
                      type="button"
                      onClick={() =>
                        runBookingOp(
                          () =>
                            api.submitCounterOffer(b.id, {
                              proposed_quantity_kg: Number(counterDrafts[b.id]?.qty ?? b.requested_quantity_kg),
                              proposed_price_per_kg: Number(counterDrafts[b.id]?.price ?? b.current_offer_price_per_kg),
                            }),
                          `Counter-offer sent on ${b.booking_code}`
                        )
                      }
                      className="btn-secondary py-1 px-2.5 text-xs min-h-[34px]"
                    >
                      Counter-Offer
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        runBookingOp(
                          () => api.confirmPreOrder(b.id, {}),
                          `Confirmed booking ${b.booking_code}`
                        )
                      }
                      className="btn-primary py-1 px-2.5 text-xs min-h-[34px]"
                    >
                      Accept & Confirm
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        runBookingOp(() => api.cancelPreOrder(b.id, {}), `Cancelled ${b.booking_code}`)
                      }
                      className="btn-secondary py-1 px-2.5 text-xs min-h-[34px] text-uzhavan-danger"
                    >
                      Cancel
                    </button>
                  </div>
                )}
                {b.booking_status === 'confirmed' && (
                  <button
                    type="button"
                    onClick={() =>
                      runBookingOp(
                        () => api.convertPreOrderToOrder(b.id),
                        `Converted ${b.booking_code} to Order`
                      )
                    }
                    className="btn-primary py-1 px-3 text-xs min-h-[34px]"
                  >
                    Convert to Order
                  </button>
                )}

                <div className="pt-1 border-t border-uzhavan-border space-y-1.5">
                  <button
                    type="button"
                    onClick={async () => {
                      if (chatMap[b.id]) {
                        setChatMap((prev) => ({ ...prev, [b.id]: null }));
                      } else {
                        const list = await api.listTradeMessages({ booking_id: b.id });
                        setChatMap((prev) => ({ ...prev, [b.id]: list }));
                      }
                    }}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-uzhavan-primary hover:underline"
                  >
                    <MessageCircle className="h-3.5 w-3.5" />
                    <span>{chatMap[b.id] ? 'Hide Messages' : 'Message Farmer / FPO'}</span>
                  </button>
                  {chatMap[b.id] && (
                    <div className="bg-white rounded-lg border border-uzhavan-border p-2.5 space-y-2">
                      {chatMap[b.id].map((m) => (
                        <div key={m.id}>
                          <strong>{m.sender_name}:</strong> {m.message}
                        </div>
                      ))}
                      <div className="flex gap-2">
                        <input
                          className="input-field flex-1 min-h-[34px] py-1 text-xs"
                          placeholder="Send procurement message..."
                          value={chatInput[b.id] || ''}
                          onChange={(e) => setChatInput({ ...chatInput, [b.id]: e.target.value })}
                        />
                        <button
                          type="button"
                          onClick={async () => {
                            const txt = (chatInput[b.id] || '').trim();
                            if (!txt) return;
                            await api.sendTradeMessage({ booking_id: b.id, message: txt });
                            setChatInput({ ...chatInput, [b.id]: '' });
                            const list = await api.listTradeMessages({ booking_id: b.id });
                            setChatMap((prev) => ({ ...prev, [b.id]: list }));
                          }}
                          className="btn-secondary py-1 px-3 text-xs min-h-[34px]"
                        >
                          Send
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
      )}

      {/* Crop Demand Creation */}
      {activeTab === 'requirements' && (
      <form onSubmit={handleCreateDemand} className="card space-y-3">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Plus className="h-4 w-4 text-uzhavan-primary" />
          <span>Create Crop Procurement Demand ({requirements.length} posted)</span>
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <input
            required
            className="input-field"
            placeholder="Crop Name *"
            value={reqForm.crop_name}
            onChange={(e) => setReqForm({ ...reqForm, crop_name: e.target.value })}
          />
          <input
            className="input-field"
            placeholder="Variety"
            value={reqForm.variety}
            onChange={(e) => setReqForm({ ...reqForm, variety: e.target.value })}
          />
          <input
            required
            type="number"
            min="1"
            className="input-field"
            placeholder="Quantity (kg) *"
            value={reqForm.quantity_kg}
            onChange={(e) => setReqForm({ ...reqForm, quantity_kg: e.target.value })}
          />
          <input
            required
            type="number"
            step="0.5"
            min="1"
            className="input-field"
            placeholder="Indicative Offer ₹/kg *"
            value={reqForm.buyer_offer_price_per_kg}
            onChange={(e) => setReqForm({ ...reqForm, buyer_offer_price_per_kg: e.target.value })}
          />
          <input
            required
            className="input-field"
            placeholder="Procurement Location *"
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
            className="input-field sm:col-span-2"
            placeholder="Quality Specs (moisture %, grade, packing)"
            value={reqForm.quality_specs}
            onChange={(e) => setReqForm({ ...reqForm, quality_specs: e.target.value })}
          />
        </div>
        <button type="submit" className="btn-primary">
          Publish Crop Requirement
        </button>

        {requirements.length > 0 && (
          <div className="divide-y divide-uzhavan-border border-t border-uzhavan-border pt-2 text-xs">
            {requirements.map((r) => (
              <div key={r.id} className="py-2 flex flex-wrap justify-between gap-2">
                <span>
                  <strong>{r.crop_name}</strong> ({r.quantity_kg} kg @ ₹{r.buyer_offer_price_per_kg}/kg) •{' '}
                  {r.delivery_location} ({r.expected_delivery_date})
                </span>
                <StatusBadge status={r.connection_status} />
              </div>
            ))}
          </div>
        )}
      </form>
      )}

      {/* Buyer Order & Payment History */}
      {activeTab === 'orders' && (
      <div className="grid gap-4 md:grid-cols-2">
        <section className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <Truck className="h-4 w-4 text-uzhavan-primary" />
            <span>Order History ({orders.length})</span>
          </h2>
          {orders.length === 0 ? (
            <p className="text-sm text-uzhavan-muted">No confirmed buyer orders yet.</p>
          ) : (
            <div className="space-y-2 text-xs">
              {orders.map((o) => (
                <div key={o.id} className="card-tonal flex justify-between gap-2">
                  <div>
                    <div className="mono-id text-uzhavan-primary">{o.order_code}</div>
                    <div className="font-semibold text-uzhavan-text">
                      {o.crop_name} • {o.quantity_kg} kg (₹{o.total_amount})
                    </div>
                  </div>
                  <StatusBadge status={o.transport_status} />
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="card space-y-3">
          <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
            <IndianRupee className="h-4 w-4 text-uzhavan-primary" />
            <span>Payment History ({paymentData?.payments?.length || 0})</span>
          </h2>
          {(paymentData?.payments || []).length === 0 ? (
            <p className="text-sm text-uzhavan-muted">No payment trackers linked yet.</p>
          ) : (
            <div className="space-y-2 text-xs">
              {paymentData.payments.map((p) => (
                <div key={p.id} className="card-tonal flex justify-between gap-2 tabular-nums">
                  <div>
                    <div className="mono-id text-uzhavan-primary">{p.payment_code}</div>
                    <div>
                      Paid ₹{p.paid_amount} / ₹{p.total_amount} (Pending ₹{p.pending_amount})
                    </div>
                  </div>
                  <StatusBadge status={p.payment_status} />
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
      )}
    </div>
  );
}
