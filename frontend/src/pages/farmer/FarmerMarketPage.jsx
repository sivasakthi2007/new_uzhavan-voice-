import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Store, Boxes, CheckCircle2, ArrowRight, Plus, Handshake, CalendarClock, MessageCircle, Truck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useGlobalVoice } from '../../context/GlobalVoiceContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import VisualCategoryTile from '../../components/visual/VisualCategoryTile';
import { MarketChainDiagram } from '../../components/visual/WorkflowDiagrams';
import { MARKET_CROP_CATEGORIES, resolveCropImage } from '../../data/visualCatalog';

export default function FarmerMarketPage() {
  const { user, lang } = useAuth();
  const voice = useGlobalVoice();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') || 'available';
  const [activeTab, setActiveTab] = useState(
    ['available', 'requirements', 'preorders', 'orders'].includes(initialTab) ? initialTab : 'available'
  );
  const [requirements, setRequirements] = useState([]);
  const [aggregations, setAggregations] = useState([]);
  const [harvestListings, setHarvestListings] = useState([]);
  const [preOrders, setPreOrders] = useState([]);
  const [orders, setOrders] = useState([]);
  const [crops, setCrops] = useState([]);
  const [farms, setFarms] = useState([]);
  const [selectedCrop, setSelectedCrop] = useState('all');
  const [loading, setLoading] = useState(true);
  const [pledgeQty, setPledgeQty] = useState({});
  const [pledgeCrop, setPledgeCrop] = useState({});
  const [offerDrafts, setOfferDrafts] = useState({});
  const [chatMap, setChatMap] = useState({});
  const [chatInput, setChatInput] = useState({});
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');

  const [listingForm, setListingForm] = useState({
    crop_name: 'Paddy',
    variety: '',
    quality_grade: 'A',
    expected_harvest_date: new Date(Date.now() + 21 * 86400000).toISOString().slice(0, 10),
    harvest_location: '',
    district: 'Thanjavur',
    total_available_kg: '1500',
    reference_market_price_per_kg: '',
    expected_price_per_kg: '25',
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [reqs, aggs, hListings, pOrders, orderList, cropList, farmList] = await Promise.all([
        api.listBuyerRequirements(),
        api.listAggregations(),
        api.listHarvestListings(user?.farmer_id ? { farmer_id: user.farmer_id } : {}),
        api.listPreOrders(),
        Promise.resolve(api.listOrders?.()).catch(() => []),
        user?.farmer_id ? api.listCrops(user.farmer_id) : Promise.resolve([]),
        user?.farmer_id ? api.listFarms(user.farmer_id) : Promise.resolve([]),
      ]);
      setRequirements(reqs);
      setAggregations(aggs);
      setHarvestListings(hListings);
      setPreOrders(pOrders);
      setOrders(orderList || []);
      setCrops(cropList);
      setFarms(farmList);
      if (farmList.length > 0 && !listingForm.harvest_location) {
        setListingForm((prev) => ({
          ...prev,
          harvest_location: farmList[0].village,
          district: farmList[0].district,
        }));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [user, voice?.lastListingRefreshTick]);

  useEffect(() => {
    const tabParam = searchParams.get('tab');
    if (tabParam && ['available', 'requirements', 'preorders', 'orders'].includes(tabParam)) {
      setActiveTab(tabParam);
    }
  }, [searchParams]);

  useEffect(() => {
    const draft = voice?.activeFormDraft;
    if (draft && draft.form_type === 'create_harvest_listing') {
      setListingForm((prev) => ({
        ...prev,
        crop_name: draft.crop_name || prev.crop_name,
        total_available_kg: draft.quantity_kg ? String(draft.quantity_kg) : prev.total_available_kg,
        expected_harvest_date: draft.expected_harvest_date || prev.expected_harvest_date,
        harvest_location: draft.harvest_location || prev.harvest_location,
        district: draft.district || prev.district,
        expected_price_per_kg: draft.expected_price_per_kg
          ? String(draft.expected_price_per_kg)
          : prev.expected_price_per_kg,
      }));
    }
  }, [voice?.activeFormDraft]);

  const handleCreateListing = async (e) => {
    e.preventDefault();
    setError('');
    setStatusMsg('');
    try {
      await api.createHarvestListing({
        farmer_id: user?.farmer_id,
        farm_id: farms[0]?.id || null,
        crop_id: crops.find((c) => c.crop_name.toLowerCase() === listingForm.crop_name.toLowerCase())?.id || null,
        crop_name: listingForm.crop_name,
        variety: listingForm.variety || null,
        quality_grade: listingForm.quality_grade,
        expected_harvest_date: listingForm.expected_harvest_date,
        harvest_location: listingForm.harvest_location || 'Village Farm',
        district: listingForm.district || 'Thanjavur',
        total_available_kg: Number(listingForm.total_available_kg),
        reference_market_price_per_kg: listingForm.reference_market_price_per_kg
          ? Number(listingForm.reference_market_price_per_kg)
          : null,
        expected_price_per_kg: Number(listingForm.expected_price_per_kg),
      });
      setListingForm((prev) => ({ ...prev, variety: '', total_available_kg: '1500' }));
      setStatusMsg('Upcoming harvest listing published for pre-orders.');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCounterOffer = async (booking) => {
    const draft = offerDrafts[booking.id] || {};
    const qty = Number(draft.qty || booking.requested_quantity_kg);
    const price = Number(draft.price || booking.current_offer_price_per_kg);
    setError('');
    setStatusMsg('');
    try {
      await api.submitCounterOffer(booking.id, {
        proposed_quantity_kg: qty,
        proposed_price_per_kg: price,
        message: draft.message || `Farmer counter-offer: ${qty} kg at ₹${price}/kg`,
      });
      setStatusMsg(`Counter-offer submitted on ${booking.booking_code}.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleConfirmBooking = async (booking) => {
    setError('');
    setStatusMsg('');
    try {
      await api.confirmPreOrder(booking.id, {
        agreed_quantity_kg: booking.requested_quantity_kg,
        agreed_price_per_kg: booking.current_offer_price_per_kg,
      });
      setStatusMsg(`Pre-order ${booking.booking_code} confirmed.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCancelBooking = async (booking) => {
    setError('');
    setStatusMsg('');
    try {
      await api.cancelPreOrder(booking.id, { reason: 'Cancelled by farmer' });
      setStatusMsg(`Pre-order ${booking.booking_code} cancelled and quantity restored.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const toggleChat = async (bookingId) => {
    if (chatMap[bookingId]) {
      setChatMap((prev) => ({ ...prev, [bookingId]: null }));
      return;
    }
    const list = await api.listTradeMessages({ booking_id: bookingId });
    setChatMap((prev) => ({ ...prev, [bookingId]: list }));
  };

  const handleSendChat = async (bookingId) => {
    const txt = (chatInput[bookingId] || '').trim();
    if (!txt) return;
    await api.sendTradeMessage({ booking_id: bookingId, message: txt });
    setChatInput((prev) => ({ ...prev, [bookingId]: '' }));
    const list = await api.listTradeMessages({ booking_id: bookingId });
    setChatMap((prev) => ({ ...prev, [bookingId]: list }));
  };

  const handlePledge = async (group) => {
    const qty = Number(pledgeQty[group.id] || 0);
    if (!qty || qty <= 0) return;
    setError('');
    setStatusMsg('');
    try {
      await api.pledgeProduce(
        group.id,
        qty,
        pledgeCrop[group.id] ? Number(pledgeCrop[group.id]) : null,
        group.target_harvest_date
      );
      setPledgeQty((prev) => ({ ...prev, [group.id]: '' }));
      setStatusMsg(`Committed ${qty} kg to ${group.group_code} (${group.crop_name}).`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const matchesCrop = (cropName = '') => {
    if (selectedCrop === 'all') return true;
    return cropName.toLowerCase().includes(selectedCrop.toLowerCase());
  };

  const filteredReqs = requirements.filter((r) => matchesCrop(r.crop_name));
  const filteredAggs = aggregations.filter((g) => matchesCrop(g.crop_name));
  const filteredListings = harvestListings.filter((l) => matchesCrop(l.crop_name));

  const switchMarketTab = (tabId) => {
    setActiveTab(tabId);
    setSearchParams(tabId === 'available' ? {} : { tab: tabId }, { replace: true });
  };

  const marketTabs = [
    {
      id: 'available',
      labelTa: 'பயிர் இருப்பு',
      labelEn: 'Crops Available',
      count: filteredListings.length + filteredAggs.length,
    },
    {
      id: 'requirements',
      labelTa: 'வாங்குபவர் தேவைகள்',
      labelEn: 'Buyer Requirements',
      count: filteredReqs.length,
    },
    {
      id: 'preorders',
      labelTa: 'முன்பதிவு & பேரம்',
      labelEn: 'Pre-Bookings',
      count: preOrders.length,
    },
    {
      id: 'orders',
      labelTa: 'ஆர்டர் & போக்குவரத்து',
      labelEn: 'Orders & Tracking',
      count: orders.length,
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <h1 className="text-xl font-semibold text-uzhavan-text">
            {lang === 'ta' ? 'சந்தை, வாங்கல் & விற்றல்' : 'Buy & Sell — Market Connect'}
          </h1>
          <p className="text-xs text-uzhavan-muted-strong">
            {lang === 'ta'
              ? 'வரவிருக்கும் அறுவடைப் பதிவுகள், முன்பதிவு பேரம் மற்றும் FPO கூட்டு விற்பனை.'
              : 'Publish upcoming harvest lots, negotiate buyer pre-orders, and track confirmed orders.'}
          </p>
        </div>
        <Link to="/farmer/orders" className="btn-secondary text-xs py-2 min-h-[38px] shrink-0">
          <span>{lang === 'ta' ? 'ஆர்டர் & பணம்' : 'Orders & Payments'}</span>
          <ArrowRight className="h-3.5 w-3.5 text-uzhavan-primary" />
        </Link>
      </div>

      {/* Horizontal Workflow Tab Navigation */}
      <HorizontalTabs
        tabs={marketTabs}
        activeTab={activeTab}
        onChange={switchMarketTab}
        lang={lang}
        ariaLabel="Buy and Sell workflow tabs"
      />

      {/* Compact Filter Pills (No unnecessary filter-bar images) */}
      {(activeTab === 'available' || activeTab === 'requirements') && (
        <div className="flex flex-wrap gap-1.5">
          {MARKET_CROP_CATEGORIES.map((cat) => (
            <button
              key={cat.key}
              type="button"
              onClick={() => setSelectedCrop(cat.filterValue)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold border transition-colors min-h-[36px] ${
                selectedCrop === cat.filterValue
                  ? 'border-uzhavan-primary bg-uzhavan-primary text-white'
                  : 'border-uzhavan-border bg-white text-uzhavan-text hover:border-uzhavan-primary'
              }`}
            >
              {lang === 'ta' ? cat.titleTa : cat.titleEn}
            </button>
          ))}
        </div>
      )}

      {activeTab === 'available' && <MarketChainDiagram lang={lang} />}

      {error && (
        <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-sm text-uzhavan-danger-text">{error}</div>
      )}
      {statusMsg && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-sm text-uzhavan-on-primary-container flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{statusMsg}</span>
        </div>
      )}

      {loading ? (
        <div className="card text-sm text-uzhavan-muted">Loading market and pre-order records...</div>
      ) : (
        <>
          {activeTab === 'available' && (
          <>
          {/* Section A: Upcoming Harvest Listings & Publish Form */}
          <section className="space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <CalendarClock className="h-4 w-4 text-uzhavan-primary shrink-0" />
              <span>
                {lang === 'ta' ? 'என் வரவிருக்கும் அறுவடைப் பதிவுகள்' : 'My Upcoming Harvest Listings'} (
                {filteredListings.length})
              </span>
            </h2>

            {filteredListings.length === 0 ? (
              <div className="card text-sm text-uzhavan-muted">No harvest listings published yet.</div>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {filteredListings.map((l) => (
                  <article key={l.id} className="card space-y-2.5">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-3 min-w-0">
                        <img
                          src={resolveCropImage(l.crop_name)}
                          alt={l.crop_name}
                          className="h-12 w-14 rounded-lg object-cover border border-uzhavan-border shrink-0"
                        />
                        <div className="min-w-0">
                          <div className="mono-id text-uzhavan-primary">{l.listing_code}</div>
                          <h3 className="text-sm font-semibold text-uzhavan-text truncate">
                            {l.crop_name} {l.variety ? `(${l.variety})` : ''} • Grade {l.quality_grade}
                          </h3>
                          <p className="text-xs text-uzhavan-muted-strong">
                            Harvest: {l.expected_harvest_date} • {l.harvest_location}
                          </p>
                        </div>
                      </div>
                      <StatusBadge status={l.listing_status} />
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-xs card-tonal tabular-nums">
                      <div>
                        <div className="text-uzhavan-muted">Available</div>
                        <div className="font-semibold text-uzhavan-text">{l.total_available_kg} kg</div>
                      </div>
                      <div>
                        <div className="text-uzhavan-muted">Booked</div>
                        <div className="font-semibold text-uzhavan-primary">{l.booked_quantity_kg} kg</div>
                      </div>
                      <div>
                        <div className="text-uzhavan-muted">Remaining</div>
                        <div className="font-semibold text-uzhavan-text">{l.remaining_quantity_kg} kg</div>
                      </div>
                    </div>

                    <div className="flex flex-wrap justify-between gap-2 text-xs text-uzhavan-muted-strong tabular-nums">
                      <span>
                        Market Ref: {l.reference_market_price_per_kg ? `₹${l.reference_market_price_per_kg}/kg` : 'Not listed'}
                      </span>
                      <span className="font-semibold text-uzhavan-primary">Expected: ₹{l.expected_price_per_kg}/kg</span>
                    </div>
                  </article>
                ))}
              </div>
            )}

            <form onSubmit={handleCreateListing} className="card space-y-3">
              <h3 className="text-xs font-semibold text-uzhavan-text flex items-center gap-1.5">
                <Plus className="h-4 w-4 text-uzhavan-primary" />
                <span>{lang === 'ta' ? 'வரவிருக்கும் அறுவடை முன்பதிவு பட்டியல் சேர்க்க' : 'Publish Upcoming Harvest for Pre-Orders'}</span>
              </h3>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <input
                  required
                  className="input-field"
                  placeholder="Crop Name *"
                  value={listingForm.crop_name}
                  onChange={(e) => setListingForm({ ...listingForm, crop_name: e.target.value })}
                />
                <input
                  className="input-field"
                  placeholder="Variety (e.g., ADT 45)"
                  value={listingForm.variety}
                  onChange={(e) => setListingForm({ ...listingForm, variety: e.target.value })}
                />
                <input
                  required
                  type="number"
                  min="1"
                  className="input-field"
                  placeholder="Available Qty (kg) *"
                  value={listingForm.total_available_kg}
                  onChange={(e) => setListingForm({ ...listingForm, total_available_kg: e.target.value })}
                />
                <input
                  required
                  type="date"
                  className="input-field"
                  value={listingForm.expected_harvest_date}
                  onChange={(e) => setListingForm({ ...listingForm, expected_harvest_date: e.target.value })}
                />
                <input
                  required
                  type="number"
                  step="0.5"
                  min="1"
                  className="input-field"
                  placeholder="Expected Asking ₹/kg *"
                  value={listingForm.expected_price_per_kg}
                  onChange={(e) => setListingForm({ ...listingForm, expected_price_per_kg: e.target.value })}
                />
                <input
                  type="number"
                  step="0.5"
                  className="input-field"
                  placeholder="Market Ref ₹/kg (Optional)"
                  value={listingForm.reference_market_price_per_kg}
                  onChange={(e) => setListingForm({ ...listingForm, reference_market_price_per_kg: e.target.value })}
                />
                <input
                  required
                  className="input-field"
                  placeholder="Village / Harvest Location *"
                  value={listingForm.harvest_location}
                  onChange={(e) => setListingForm({ ...listingForm, harvest_location: e.target.value })}
                />
                <button type="submit" className="btn-primary">
                  Publish Harvest Listing
                </button>
              </div>
            </form>
          </section>
          </>
          )}

          {/* Section B: Active Buyer Pre-Order Negotiations */}
          {activeTab === 'preorders' && (
          <section className="space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Handshake className="h-4 w-4 text-uzhavan-primary shrink-0" />
              <span>
                {lang === 'ta' ? 'வாங்குபவர் முன்பதிவு & விலை பேரம்' : 'Buyer Pre-Order Bookings & Negotiations'} (
                {preOrders.length})
              </span>
            </h2>
            {preOrders.length === 0 ? (
              <div className="card text-sm text-uzhavan-muted">No pre-order requests on your harvest listings yet.</div>
            ) : (
              <div className="space-y-3">
                {preOrders.map((b) => (
                  <article key={b.id} className="card space-y-3">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="mono-id text-uzhavan-primary">{b.booking_code} • {b.listing_code}</div>
                        <h3 className="text-sm font-semibold text-uzhavan-text">
                          {b.crop_name} {b.variety ? `(${b.variety})` : ''} — {b.buyer_name}
                        </h3>
                        <p className="text-xs text-uzhavan-muted-strong">
                          Qty: <strong>{b.requested_quantity_kg} kg</strong> • Delivery: {b.delivery_location}
                        </p>
                      </div>
                      <StatusBadge status={b.booking_status} />
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-xs card-tonal tabular-nums">
                      <div>
                        <div className="text-uzhavan-muted">Market Ref</div>
                        <div className="font-semibold">{b.reference_market_price_per_kg ? `₹${b.reference_market_price_per_kg}/kg` : '—'}</div>
                      </div>
                      <div>
                        <div className="text-uzhavan-muted">Buyer Initial</div>
                        <div className="font-semibold">₹{b.initial_offer_price_per_kg}/kg</div>
                      </div>
                      <div>
                        <div className="text-uzhavan-muted">Current / Agreed</div>
                        <div className="font-semibold text-uzhavan-primary">
                          ₹{b.agreed_price_per_kg || b.current_offer_price_per_kg}/kg
                        </div>
                      </div>
                    </div>

                    {b.offers?.length > 0 && (
                      <div className="text-xs border-t border-uzhavan-border pt-2 space-y-1">
                        {b.offers.map((of) => (
                          <div key={of.id} className="flex flex-wrap justify-between gap-1 text-uzhavan-muted-strong">
                            <span>
                              <strong>{of.offered_by_name}</strong> ({of.offer_type}): {of.proposed_quantity_kg} kg @ ₹{of.proposed_price_per_kg}/kg
                            </span>
                            {of.message && <span className="truncate max-w-xs">{of.message}</span>}
                          </div>
                        ))}
                      </div>
                    )}

                    {['requested', 'negotiating'].includes(b.booking_status) && (
                      <div className="pt-2 border-t border-uzhavan-border space-y-2">
                        <div className="flex flex-wrap gap-2">
                          <input
                            type="number"
                            min="1"
                            className="input-field w-28 min-h-[38px] text-xs"
                            placeholder="Qty (kg)"
                            value={offerDrafts[b.id]?.qty ?? b.requested_quantity_kg}
                            onChange={(e) =>
                              setOfferDrafts({
                                ...offerDrafts,
                                [b.id]: { ...offerDrafts[b.id], qty: e.target.value },
                              })
                            }
                          />
                          <input
                            type="number"
                            step="0.5"
                            min="1"
                            className="input-field w-28 min-h-[38px] text-xs"
                            placeholder="Price ₹/kg"
                            value={offerDrafts[b.id]?.price ?? b.current_offer_price_per_kg}
                            onChange={(e) =>
                              setOfferDrafts({
                                ...offerDrafts,
                                [b.id]: { ...offerDrafts[b.id], price: e.target.value },
                              })
                            }
                          />
                          <button
                            type="button"
                            onClick={() => handleCounterOffer(b)}
                            className="btn-secondary py-1.5 px-3 text-xs min-h-[38px]"
                          >
                            Counter-Offer
                          </button>
                          <button
                            type="button"
                            onClick={() => handleConfirmBooking(b)}
                            className="btn-primary py-1.5 px-3 text-xs min-h-[38px]"
                          >
                            Confirm Booking
                          </button>
                          <button
                            type="button"
                            onClick={() => handleCancelBooking(b)}
                            className="btn-secondary py-1.5 px-3 text-xs min-h-[38px] text-uzhavan-danger"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    )}

                    <div className="pt-2 border-t border-uzhavan-border space-y-2">
                      <button
                        type="button"
                        onClick={() => toggleChat(b.id)}
                        className="inline-flex items-center gap-1.5 text-xs font-semibold text-uzhavan-primary hover:underline"
                      >
                        <MessageCircle className="h-3.5 w-3.5" />
                        <span>{chatMap[b.id] ? 'Hide Buyer Messages' : 'Message Buyer / FPO'}</span>
                      </button>

                      {chatMap[b.id] && (
                        <div className="card-tonal text-xs space-y-2">
                          {chatMap[b.id].length === 0 ? (
                            <div className="text-uzhavan-muted">No messages yet.</div>
                          ) : (
                            <div className="space-y-1">
                              {chatMap[b.id].map((m) => (
                                <div key={m.id}>
                                  <strong className="text-uzhavan-primary">{m.sender_name}:</strong> {m.message}
                                </div>
                              ))}
                            </div>
                          )}
                          <div className="flex gap-2">
                            <input
                              className="input-field flex-1 min-h-[36px] py-1 text-xs"
                              placeholder="Write message in Tamil or English..."
                              value={chatInput[b.id] || ''}
                              onChange={(e) => setChatInput({ ...chatInput, [b.id]: e.target.value })}
                            />
                            <button
                              type="button"
                              onClick={() => handleSendChat(b.id)}
                              className="btn-secondary py-1 px-3 text-xs min-h-[36px]"
                            >
                              Send
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
          )}

          {/* Section 1: Buyer Requirements & Market Price Reference */}
          {activeTab === 'requirements' && (
          <section className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
                <Store className="h-4 w-4 text-uzhavan-primary shrink-0" />
                <span>
                  {lang === 'ta' ? 'வாங்குபவர் தேவைகள் & சந்தை விலை' : 'Buyer Requirements & Price Reference'} (
                  {filteredReqs.length})
                </span>
              </h2>
              {selectedCrop !== 'all' && (
                <button
                  type="button"
                  onClick={() => setSelectedCrop('all')}
                  className="text-xs font-semibold text-uzhavan-primary hover:underline"
                >
                  Show All
                </button>
              )}
            </div>

            {filteredReqs.length === 0 ? (
              <div className="card text-sm text-uzhavan-muted">
                No active buyer requirements recorded for {selectedCrop === 'all' ? 'this view' : selectedCrop}.
              </div>
            ) : (
              <div className="space-y-3">
                {filteredReqs.map((r) => (
                  <article key={r.id} className="card space-y-3">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex items-center gap-3 min-w-0">
                        <img
                          src={resolveCropImage(r.crop_name)}
                          alt={r.crop_name}
                          className="h-14 w-16 rounded-lg object-cover border border-uzhavan-border shrink-0"
                        />
                        <div className="min-w-0">
                          <h3 className="text-base font-semibold text-uzhavan-text truncate">
                            {r.crop_name} {r.variety ? `(${r.variety})` : ''}
                          </h3>
                          <p className="text-xs text-uzhavan-muted-strong">
                            Buyer: {r.buyer_name} • Delivery: {r.delivery_location}
                          </p>
                        </div>
                      </div>
                      <StatusBadge status={r.connection_status} />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs card-tonal">
                      <div>
                        <div className="text-uzhavan-muted">Reference Market Rate</div>
                        <div className="font-semibold text-uzhavan-text tabular-nums mt-0.5">
                          {r.reference_market_price_per_kg ? `₹${r.reference_market_price_per_kg} / kg` : 'Not recorded'}
                        </div>
                      </div>
                      <div>
                        <div className="text-uzhavan-muted">Buyer Indicative Offer</div>
                        <div className="font-semibold text-uzhavan-text tabular-nums mt-0.5">
                          ₹{r.buyer_offer_price_per_kg} / kg
                        </div>
                      </div>
                      <div>
                        <div className="text-uzhavan-muted">Confirmed FPO Rate</div>
                        <div className="font-semibold text-uzhavan-primary tabular-nums mt-0.5">
                          {r.confirmed_price_per_kg ? `₹${r.confirmed_price_per_kg} / kg` : 'Pending confirmation'}
                        </div>
                      </div>
                    </div>

                    <div className="text-xs text-uzhavan-muted-strong flex flex-wrap justify-between gap-2">
                      <span className="tabular-nums">Required Quantity: {r.quantity_kg} kg</span>
                      <span className="mono-id">Target Date: {r.expected_delivery_date}</span>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
          )}

          {/* Section 2: Sell Produce / Join FPO Harvest Aggregation (under Crops Available) */}
          {activeTab === 'available' && (
          <section className="space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Boxes className="h-4 w-4 text-uzhavan-primary shrink-0" />
              <span>
                {lang === 'ta' ? 'விளைச்சல் விற்பனை (FPO பயிர் திரட்டல்)' : 'FPO Collective Harvest Pools'} (
                {filteredAggs.length})
              </span>
            </h2>

            {filteredAggs.length === 0 ? (
              <div className="card text-sm text-uzhavan-muted">
                No open harvest aggregation lots recorded for {selectedCrop === 'all' ? 'this view' : selectedCrop}.
              </div>
            ) : (
              <div className="space-y-3">
                {filteredAggs.map((g) => (
                  <article key={g.id} className="card space-y-3">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex items-center gap-3 min-w-0">
                        <img
                          src={resolveCropImage(g.crop_name)}
                          alt={g.crop_name}
                          className="h-14 w-16 rounded-lg object-cover border border-uzhavan-border shrink-0"
                        />
                        <div className="min-w-0">
                          <div className="mono-id text-uzhavan-primary">{g.group_code}</div>
                          <h3 className="text-base font-semibold text-uzhavan-text truncate">
                            {g.crop_name} {g.variety ? `(${g.variety})` : ''}
                          </h3>
                          <p className="text-xs text-uzhavan-muted-strong">
                            {g.village}, {g.district} • Expected Harvest: {g.target_harvest_date}
                          </p>
                        </div>
                      </div>
                      <StatusBadge status={g.status} />
                    </div>

                    <div className="text-xs text-uzhavan-muted-strong tabular-nums">
                      Pool Progress: <strong className="text-uzhavan-text">{g.collected_quantity_kg} kg</strong> /{' '}
                      {g.target_quantity_kg} kg
                    </div>

                    {g.items?.length > 0 && (
                      <div className="card-tonal text-xs space-y-1">
                        <div className="font-semibold text-uzhavan-primary">Your Pledged Produce</div>
                        {g.items.map((it) => (
                          <div key={it.id} className="flex justify-between gap-2">
                            <span>Committed lot ({it.harvest_date || g.target_harvest_date})</span>
                            <span className="font-semibold tabular-nums">{it.committed_quantity_kg} kg</span>
                          </div>
                        ))}
                      </div>
                    )}

                    <div className="pt-2 border-t border-uzhavan-border flex flex-col sm:flex-row gap-2">
                      {crops.length > 0 && (
                        <select
                          className="input-field sm:w-44"
                          value={pledgeCrop[g.id] || ''}
                          onChange={(e) => setPledgeCrop({ ...pledgeCrop, [g.id]: e.target.value })}
                        >
                          <option value="">Select Crop (Optional)</option>
                          {crops.map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.crop_name} ({c.area_acres} ac)
                            </option>
                          ))}
                        </select>
                      )}
                      <input
                        type="number"
                        min="1"
                        className="input-field flex-1"
                        placeholder="Quantity to sell (kg)"
                        value={pledgeQty[g.id] || ''}
                        onChange={(e) => setPledgeQty({ ...pledgeQty, [g.id]: e.target.value })}
                      />
                      <button
                        type="button"
                        onClick={() => handlePledge(g)}
                        disabled={!pledgeQty[g.id]}
                        className="btn-primary shrink-0"
                      >
                        Commit Produce
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
          )}

          {/* Section 3: Orders & Tracking tab */}
          {activeTab === 'orders' && (
            <section className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
                  <Truck className="h-4 w-4 text-uzhavan-primary shrink-0" />
                  <span>{lang === 'ta' ? 'என் ஆர்டர்கள் & போக்குவரத்து' : 'Confirmed Orders & Logistics Tracking'} ({orders.length})</span>
                </h2>
                <Link to="/farmer/orders" className="text-xs font-semibold text-uzhavan-primary hover:underline">
                  {lang === 'ta' ? 'முழு விவரம் & பணம் →' : 'Full Orders & Payments →'}
                </Link>
              </div>
              {orders.length === 0 ? (
                <div className="card text-sm text-uzhavan-muted">No confirmed orders yet. Convert a confirmed pre-order to track dispatch here.</div>
              ) : (
                <div className="space-y-3">
                  {orders.map((o) => (
                    <article key={o.id} className="card space-y-2.5">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="mono-id text-uzhavan-primary">{o.order_code}</div>
                          <h3 className="text-sm font-semibold text-uzhavan-text">
                            {o.crop_name} — {o.quantity_kg} kg @ ₹{o.agreed_price_per_kg}/kg
                          </h3>
                          <p className="text-xs text-uzhavan-muted-strong">
                            {o.buyer_name} • {o.delivery_location}
                          </p>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          <StatusBadge status={o.transport_status} />
                          <StatusBadge status={o.order_status} />
                        </div>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}
