import React, { useEffect, useState } from 'react';
import { useLocation, useSearchParams } from 'react-router-dom';
import { Truck, IndianRupee, Landmark, Calculator, FileText } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import { LogisticsFlowDiagram, PaymentBreakdownDiagram } from '../../components/visual/WorkflowDiagrams';
import { resolveCropImage } from '../../data/visualCatalog';

export default function FarmerOrdersPaymentsPage() {
  const { lang } = useAuth();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const isPaymentsRoute = location.pathname.includes('/payments');

  const [orders, setOrders] = useState([]);
  const [netReturns, setNetReturns] = useState({});
  const [openNetOrderId, setOpenNetOrderId] = useState(null);
  const [statements, setStatements] = useState({});
  const [openStmtId, setOpenStmtId] = useState(null);
  const [paymentData, setPaymentData] = useState(null);
  const [transportFilter, setTransportFilter] = useState('all');
  const [orderTab, setOrderTab] = useState(searchParams.get('orderTab') || 'all');
  const [paymentTab, setPaymentTab] = useState(searchParams.get('payTab') || 'pending');
  const [allTransactions, setAllTransactions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.listOrders(), api.listPayments()])
      .then(async ([oList, pData]) => {
        setOrders(oList);
        setPaymentData(pData);
        const pList = pData?.payments || [];
        if (pList.length > 0 && !searchParams.get('payTab')) {
          if (pList.some((p) => p.payment_status === 'pending')) setPaymentTab('pending');
          else if (pList.some((p) => p.payment_status === 'partial')) setPaymentTab('partial');
          else setPaymentTab('paid');
        }
        const stList = await Promise.all(
          pList.slice(0, 6).map((p) => api.getPaymentStatement(p.id).catch(() => null))
        );
        const txs = stList.filter(Boolean).flatMap((st) =>
          (st.transaction_history || []).map((tx) => ({ ...tx, payment_code: st.payment_code, order_code: st.order_code }))
        );
        setAllTransactions(txs);
      })
      .finally(() => setLoading(false));
  }, []);

  const toggleNetReturn = async (orderId) => {
    if (openNetOrderId === orderId) {
      setOpenNetOrderId(null);
      return;
    }
    setOpenNetOrderId(orderId);
    if (!netReturns[orderId]) {
      const bd = await api.getOrderNetReturn(orderId);
      setNetReturns((prev) => ({ ...prev, [orderId]: bd }));
    }
  };

  const toggleStatement = async (paymentId) => {
    if (openStmtId === paymentId) {
      setOpenStmtId(null);
      return;
    }
    setOpenStmtId(paymentId);
    if (!statements[paymentId]) {
      const st = await api.getPaymentStatement(paymentId);
      setStatements((prev) => ({ ...prev, [paymentId]: st }));
    }
  };

  const payments = paymentData?.payments || [];
  const matchesOrderTab = (o) => {
    if (orderTab === 'confirmed') return o.order_status === 'confirmed';
    if (orderTab === 'in_progress') {
      return ['planned', 'scheduled', 'pickup_scheduled', 'loading', 'in_transit'].includes(o.transport_status);
    }
    if (orderTab === 'delivered') return o.transport_status === 'delivered' || o.order_status === 'completed';
    return true;
  };

  const filteredOrders = orders.filter(
    (o) => matchesOrderTab(o) && (transportFilter === 'all' || o.transport_status === transportFilter)
  );
  const pendingPayments = payments.filter((p) => p.payment_status === 'pending');
  const partialPayments = payments.filter((p) => p.payment_status === 'partial');
  const completedPayments = payments.filter((p) => p.payment_status === 'paid');
  const filteredPayments =
    paymentTab === 'pending'
      ? pendingPayments
      : paymentTab === 'partial'
      ? partialPayments
      : paymentTab === 'paid'
      ? completedPayments
      : payments;

  const orderSection = (
    <section className="space-y-3">
      <LogisticsFlowDiagram
        lang={lang}
        selectedStatus={transportFilter}
        onSelectStatus={setTransportFilter}
      />

      <HorizontalTabs
        lang={lang}
        activeTab={orderTab}
        onChange={(id) => {
          setOrderTab(id);
          setSearchParams({ orderTab: id, payTab: paymentTab }, { replace: true });
        }}
        ariaLabel="Order status workflow tabs"
        tabs={[
          { id: 'all', labelTa: 'அனைத்து ஆர்டர்கள்', labelEn: 'All Orders', count: orders.length },
          { id: 'confirmed', labelTa: 'உறுதியானது', labelEn: 'Confirmed', count: orders.filter((o) => o.order_status === 'confirmed').length },
          { id: 'in_progress', labelTa: 'வழியில் உள்ளது', labelEn: 'In Progress', count: orders.filter((o) => ['planned', 'scheduled', 'pickup_scheduled', 'loading', 'in_transit'].includes(o.transport_status)).length },
          { id: 'delivered', labelTa: 'வந்து சேர்ந்தது', labelEn: 'Delivered', count: orders.filter((o) => o.transport_status === 'delivered' || o.order_status === 'completed').length },
        ]}
      />

      <div className="flex items-center justify-between gap-2 pt-1">
        <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
          <Truck className="h-4 w-4 text-uzhavan-primary shrink-0" />
          <span>
            {lang === 'ta' ? 'என் ஆர்டர்கள் & போக்குவரத்து' : 'My Orders & Logistics'} ({filteredOrders.length})
          </span>
        </h2>
        {transportFilter !== 'all' && (
          <button
            type="button"
            onClick={() => setTransportFilter('all')}
            className="text-xs font-semibold text-uzhavan-primary hover:underline"
          >
            Show All
          </button>
        )}
      </div>

            {filteredOrders.length === 0 ? (
              <div className="card text-sm text-uzhavan-muted">No matching orders found for this logistics stage.</div>
            ) : (
              <div className="space-y-3">
                {filteredOrders.map((o) => (
                  <article key={o.id} className="card space-y-3">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="mono-id text-uzhavan-primary">{o.order_code}</div>
                        <h3 className="text-base font-semibold text-uzhavan-text">
                          {o.crop_name} — {o.quantity_kg} kg
                        </h3>
                        <p className="text-xs text-uzhavan-muted-strong">
                          Buyer: {o.buyer_name} • Delivery: {o.delivery_location}
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        <StatusBadge status={o.transport_status} />
                        <StatusBadge status={o.order_status} />
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-uzhavan-muted-strong tabular-nums">
                      <span>
                        Agreed Rate: ₹{o.agreed_price_per_kg}/kg • Gross Value:{' '}
                        <strong className="text-uzhavan-text">₹{o.total_amount}</strong>
                      </span>
                      <button
                        type="button"
                        onClick={() => toggleNetReturn(o.id)}
                        className="inline-flex items-center gap-1 text-uzhavan-primary font-semibold hover:underline"
                      >
                        <Calculator className="h-3.5 w-3.5" />
                        <span>{openNetOrderId === o.id ? 'Hide Net Return' : 'Net Return Breakdown'}</span>
                      </button>
                    </div>

                    {openNetOrderId === o.id && netReturns[o.id] && (
                      <div className="card-tonal space-y-2.5 text-xs border border-uzhavan-border">
                        <div className="grid grid-cols-3 gap-2 pb-2 border-b border-uzhavan-border tabular-nums">
                          <div>
                            <div className="text-uzhavan-muted">Market Ref</div>
                            <div className="font-semibold">
                              {netReturns[o.id].reference_market_price_per_kg
                                ? `₹${netReturns[o.id].reference_market_price_per_kg}/kg`
                                : '—'}
                            </div>
                          </div>
                          <div>
                            <div className="text-uzhavan-muted">Buyer Offer</div>
                            <div className="font-semibold">
                              {netReturns[o.id].buyer_offer_price_per_kg
                                ? `₹${netReturns[o.id].buyer_offer_price_per_kg}/kg`
                                : '—'}
                            </div>
                          </div>
                          <div>
                            <div className="text-uzhavan-muted">Final Agreed</div>
                            <div className="font-semibold text-uzhavan-primary">
                              ₹{netReturns[o.id].final_agreed_price_per_kg}/kg
                            </div>
                          </div>
                        </div>

                        <div className="space-y-1 tabular-nums">
                          {netReturns[o.id].itemised_expenses?.map((ex) => (
                            <div key={ex.key} className="flex justify-between gap-2 text-uzhavan-muted-strong">
                              <span>{ex.label}</span>
                              <span>
                                Est ₹{ex.estimated} / <strong>Actual ₹{ex.actual}</strong>
                              </span>
                            </div>
                          ))}
                        </div>

                        <div className="grid grid-cols-2 gap-2 pt-2 border-t border-uzhavan-border tabular-nums">
                          <div>
                            <div className="text-uzhavan-muted">Estimated Net Return</div>
                            <div className="font-bold text-uzhavan-text">₹{netReturns[o.id].estimated_net_return}</div>
                          </div>
                          <div>
                            <div className="text-uzhavan-muted">Actual Net Return</div>
                            <div className="font-bold text-uzhavan-primary">
                              ₹{netReturns[o.id].actual_net_return} (₹{netReturns[o.id].net_realized_per_kg}/kg)
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                    {o.logistics_updates?.length > 0 && (
                      <div className="card-tonal text-xs space-y-1.5">
                        <div className="font-semibold text-uzhavan-text">Dispatch & Unloading Checkpoints</div>
                        {o.logistics_updates.map((lu) => (
                          <div key={lu.id} className="flex flex-wrap justify-between gap-1">
                            <span>
                              <strong>{lu.transport_status}</strong> • {lu.location}{' '}
                              {lu.vehicle_info ? `(${lu.vehicle_info})` : ''}
                            </span>
                            <span className="text-uzhavan-muted">{lu.updated_by}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </article>
                ))}
              </div>
            )}
          </section>
  );

  const paymentSection = (
    <section className="space-y-3">
      <PaymentBreakdownDiagram lang={lang} payments={payments} />

      <HorizontalTabs
        lang={lang}
        activeTab={paymentTab}
        onChange={(id) => {
          setPaymentTab(id);
          setSearchParams({ orderTab, payTab: id }, { replace: true });
        }}
        ariaLabel="Payment settlement workflow tabs"
        tabs={[
          { id: 'pending', labelTa: 'நிலுவை', labelEn: 'Pending', count: pendingPayments.length },
          { id: 'partial', labelTa: 'பகுதி தொகை', labelEn: 'Partially Paid', count: partialPayments.length },
          { id: 'paid', labelTa: 'முழு பணம்', labelEn: 'Completed', count: completedPayments.length },
          { id: 'transactions', labelTa: 'பரிவர்த்தனைகள்', labelEn: 'Transactions', count: allTransactions.length },
        ]}
      />

      {paymentData?.notice && (
        <div className="rounded-lg border border-uzhavan-border bg-white px-3.5 py-2.5 text-xs text-uzhavan-muted-strong flex items-center gap-2">
          <Landmark className="h-4 w-4 text-uzhavan-primary shrink-0" />
          <span>{paymentData.notice}</span>
        </div>
      )}

      {paymentTab === 'transactions' ? (
        allTransactions.length === 0 ? (
          <div className="card text-sm text-uzhavan-muted">No installment transaction rows logged yet.</div>
        ) : (
          <div className="space-y-2.5">
            {allTransactions.map((tx) => (
              <div key={tx.id} className="card p-3.5 flex flex-wrap items-center justify-between gap-2 text-xs tabular-nums">
                <div>
                  <div className="mono-id text-uzhavan-primary">{tx.tx_code} • {tx.payment_code}</div>
                  <div className="font-semibold text-uzhavan-text mt-0.5">
                    {tx.direction.replace(/_/g, ' → ')} ({tx.payment_stage})
                  </div>
                  <div className="text-uzhavan-muted">Order {tx.order_code} • {tx.payment_method || 'Bank Transfer'} • {tx.payment_date}</div>
                </div>
                <div className="font-bold text-uzhavan-primary text-sm">₹{tx.amount}</div>
              </div>
            ))}
          </div>
        )
      ) : filteredPayments.length === 0 ? (
        <div className="card text-sm text-uzhavan-muted">No matching payment records found in this tab.</div>
      ) : (
        <div className="space-y-3">
          {filteredPayments.map((p) => (
            <article key={p.id} className="card space-y-2.5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="mono-id text-uzhavan-primary">{p.payment_code}</div>
                  <div className="text-sm font-semibold text-uzhavan-text">
                    Order {p.order_code} • {p.buyer_name}
                  </div>
                  <div className="text-xs text-uzhavan-muted-strong mt-0.5">
                    Method: {p.payment_mode ? p.payment_mode.replace(/_/g, ' ') : 'Bank Transfer Tracked'}
                  </div>
                </div>
                <StatusBadge status={p.payment_status} />
              </div>
              <div className="grid grid-cols-3 gap-2 text-xs card-tonal tabular-nums">
                <div>
                  <div className="text-uzhavan-muted">Agreed Total</div>
                  <div className="font-semibold text-uzhavan-text">₹{p.total_amount}</div>
                </div>
                <div>
                  <div className="text-uzhavan-muted">Paid</div>
                  <div className="font-semibold text-uzhavan-primary">₹{p.paid_amount}</div>
                </div>
                <div>
                  <div className="text-uzhavan-muted">Pending</div>
                  <div className="font-semibold text-uzhavan-text">₹{p.pending_amount}</div>
                </div>
              </div>
              <div className="text-xs text-uzhavan-muted-strong flex flex-wrap items-center justify-between gap-2">
                <span>Ref: {p.transaction_reference || 'Pending reference'} • {p.payment_date || '—'}</span>
                <button
                  type="button"
                  onClick={() => toggleStatement(p.id)}
                  className="inline-flex items-center gap-1 text-uzhavan-primary font-semibold hover:underline"
                >
                  <FileText className="h-3.5 w-3.5" />
                  <span>{openStmtId === p.id ? 'Hide Statement' : 'Settlement Statement'}</span>
                </button>
              </div>

              {openStmtId === p.id && statements[p.id] && (
                <div className="card-tonal text-xs space-y-2 border border-uzhavan-border">
                  <div className="font-semibold text-uzhavan-text">Reconciliation Statement & Installments</div>
                  {statements[p.id].farmer_settlements?.map((fs) => (
                    <div key={fs.id} className="flex justify-between gap-2 tabular-nums">
                      <span>
                        Your Net Share (Gross ₹{fs.gross_share_amount} − Exp ₹{fs.deducted_expenses_amount})
                      </span>
                      <strong className="text-uzhavan-primary">
                        Net ₹{fs.net_payable_amount} (Paid ₹{fs.paid_to_farmer_amount})
                      </strong>
                    </div>
                  ))}
                  {statements[p.id].transaction_history?.length > 0 ? (
                    <div className="space-y-1 pt-1 border-t border-uzhavan-border">
                      {statements[p.id].transaction_history.map((tx) => (
                        <div key={tx.id} className="flex justify-between gap-2 text-uzhavan-muted-strong tabular-nums">
                          <span>
                            {tx.tx_code} ({tx.direction} • {tx.payment_stage})
                          </span>
                          <span className="font-semibold">
                            ₹{tx.amount} • {tx.payment_date}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-uzhavan-muted">No installment ledger rows logged yet.</div>
                  )}
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text">
          {isPaymentsRoute
            ? lang === 'ta'
              ? 'பணம் & கணக்கு தீர்வு'
              : 'Payments & Settlement'
            : lang === 'ta'
            ? 'ஆர்டர்கள், போக்குவரத்து & பணம்'
            : 'Orders, Logistics & Payments'}
        </h1>
        <p className="text-xs text-uzhavan-muted-strong">
          {lang === 'ta'
            ? 'சேமிப்பு கிடங்கு, வாகன நிலை மற்றும் வங்கி கணக்கு தீர்வுகளைப் பார்க்கவும்.'
            : 'Track produce dispatch checkpoints, vehicles, and settlement transactions.'}
        </p>
      </div>

      {loading ? (
        <div className="card text-sm text-uzhavan-muted">Loading orders and payments...</div>
      ) : isPaymentsRoute ? (
        <>
          {paymentSection}
          {orderSection}
        </>
      ) : (
        <>
          {orderSection}
          {paymentSection}
        </>
      )}
    </div>
  );
}
