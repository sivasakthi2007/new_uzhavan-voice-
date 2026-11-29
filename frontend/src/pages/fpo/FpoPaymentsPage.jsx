import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { FileText, Bell, Plus, CheckCircle2 } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import { PaymentBreakdownDiagram } from '../../components/visual/WorkflowDiagrams';

export default function FpoPaymentsPage() {
  const { lang } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') || 'pending';
  const [payTab, setPayTab] = useState(
    ['pending', 'partial', 'paid', 'transactions'].includes(initialTab) ? initialTab : 'pending'
  );
  const [data, setData] = useState(null);
  const [farmers, setFarmers] = useState([]);
  const [editMap, setEditMap] = useState({});
  const [statement, setStatement] = useState(null);
  const [allTransactions, setAllTransactions] = useState([]);
  const [txForm, setTxForm] = useState({
    direction: 'buyer_to_fpo',
    payment_stage: 'partial',
    farmer_id: '',
    amount: '',
    payment_mode: 'bank_transfer_tracked',
    transaction_reference: '',
  });
  const [allocForm, setAllocForm] = useState({
    farmer_id: '',
    allocated_quantity_kg: '0',
    gross_share_amount: '',
    deducted_expenses_amount: '0',
  });
  const [reminderMsg, setReminderMsg] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const loadPayments = async () => {
    const [pData, fList] = await Promise.all([api.listPayments(), api.listFarmers()]);
    setData(pData);
    setFarmers(fList);
    if (fList.length > 0 && !allocForm.farmer_id) {
      setAllocForm((prev) => ({ ...prev, farmer_id: String(fList[0].id) }));
      setTxForm((prev) => ({ ...prev, farmer_id: String(fList[0].id) }));
    }
    if (statement) {
      api.getPaymentStatement(statement.payment_id).then(setStatement).catch(() => {});
    } else if (pData.payments?.length > 0) {
      api.getPaymentStatement(pData.payments[0].id).then(setStatement).catch(() => {});
    }
    const payments = pData.payments || [];
    if (payments.length > 0 && !searchParams.get('tab')) {
      if (payments.some((p) => p.payment_status === 'pending')) setPayTab('pending');
      else if (payments.some((p) => p.payment_status === 'partial')) setPayTab('partial');
      else setPayTab('paid');
    }
    const stList = await Promise.all(
      payments.slice(0, 8).map((p) => api.getPaymentStatement(p.id).catch(() => null))
    );
    setAllTransactions(
      stList.filter(Boolean).flatMap((st) =>
        (st.transaction_history || []).map((tx) => ({ ...tx, payment_code: st.payment_code, order_code: st.order_code }))
      )
    );
  };

  useEffect(() => {
    loadPayments();
  }, []);

  const handleUpdate = async (p) => {
    setErr('');
    setMsg('');
    const entry = editMap[p.id] || {};
    await api.updatePayment(p.id, {
      paid_amount: entry.paid_amount !== undefined ? Number(entry.paid_amount) : p.paid_amount,
      transaction_reference: entry.transaction_reference ?? p.transaction_reference,
      payment_date: entry.payment_date || new Date().toISOString().slice(0, 10),
    });
    setMsg(`Updated quick balance on ${p.payment_code}.`);
    loadPayments();
  };

  const openStatement = async (paymentId) => {
    setErr('');
    const st = await api.getPaymentStatement(paymentId);
    setStatement(st);
  };

  const handleRecordTx = async (e) => {
    e.preventDefault();
    if (!statement) return;
    setErr('');
    setMsg('');
    try {
      const updated = await api.recordPaymentTransaction(statement.payment_id, {
        direction: txForm.direction,
        payment_stage: txForm.payment_stage,
        farmer_id: txForm.direction === 'fpo_to_farmer' ? Number(txForm.farmer_id) : null,
        amount: Number(txForm.amount),
        payment_mode: txForm.payment_mode,
        transaction_reference: txForm.transaction_reference || null,
      });
      setStatement(updated);
      setTxForm((prev) => ({ ...prev, amount: '', transaction_reference: '' }));
      setMsg('Transaction recorded in settlement ledger.');
      loadPayments();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const handleAllocateShare = async (e) => {
    e.preventDefault();
    if (!statement) return;
    setErr('');
    setMsg('');
    try {
      const updated = await api.allocateFarmerSettlements(statement.payment_id, {
        settlements: [
          {
            farmer_id: Number(allocForm.farmer_id),
            allocated_quantity_kg: Number(allocForm.allocated_quantity_kg || 0),
            gross_share_amount: Number(allocForm.gross_share_amount),
            deducted_expenses_amount: Number(allocForm.deducted_expenses_amount || 0),
          },
        ],
      });
      setStatement(updated);
      setMsg('Farmer settlement share allocated.');
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const handleSendReminder = async () => {
    if (!statement || !reminderMsg.trim()) return;
    setErr('');
    setMsg('');
    try {
      const updated = await api.createPaymentReminder(statement.payment_id, {
        target_role: 'buyer',
        amount_due: statement.buyer_inward_summary.pending_from_buyer || statement.buyer_inward_summary.agreed_order_total,
        due_date: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10),
        message: reminderMsg.trim(),
      });
      setStatement(updated);
      setReminderMsg('');
      setMsg('Payment reminder logged.');
    } catch (e2) {
      setErr(e2.message);
    }
  };

  if (!data) return <div className="card text-sm text-uzhavan-muted">Loading payment records...</div>;

  const allPayments = data.payments || [];
  const pendingList = allPayments.filter((p) => p.payment_status === 'pending');
  const partialList = allPayments.filter((p) => p.payment_status === 'partial');
  const paidList = allPayments.filter((p) => p.payment_status === 'paid');
  const filteredPayments =
    payTab === 'pending'
      ? pendingList
      : payTab === 'partial'
      ? partialList
      : payTab === 'paid'
      ? paidList
      : allPayments;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text">Payment Settlement Reconciliation</h1>
        <p className="text-xs text-uzhavan-muted">
          Reconcile Buyer-to-FPO receipts, FPO-to-Farmer payouts, installment history, and settlement statements.
        </p>
      </div>

      <div className="rounded-lg border border-uzhavan-border border-l-4 border-l-uzhavan-yellow bg-white px-4 py-2.5 text-xs text-uzhavan-muted">
        {data.notice}
      </div>

      {err && <div className="rounded-lg bg-uzhavan-danger-soft p-3 text-xs text-uzhavan-danger-text">{err}</div>}
      {msg && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-xs font-semibold text-uzhavan-on-primary-container flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{msg}</span>
        </div>
      )}

      <PaymentBreakdownDiagram lang="en" payments={allPayments} />

      <HorizontalTabs
        lang={lang}
        activeTab={payTab}
        onChange={(id) => {
          setPayTab(id);
          setSearchParams({ tab: id }, { replace: true });
        }}
        ariaLabel="FPO payment reconciliation tabs"
        tabs={[
          { id: 'pending', labelTa: 'நிலுவை', labelEn: 'Pending', count: pendingList.length },
          { id: 'partial', labelTa: 'பகுதி தொகை', labelEn: 'Partially Paid', count: partialList.length },
          { id: 'paid', labelTa: 'முழு பணம்', labelEn: 'Completed', count: paidList.length },
          { id: 'transactions', labelTa: 'பரிவர்த்தனைகள்', labelEn: 'Transactions', count: allTransactions.length },
        ]}
      />

      {payTab === 'transactions' ? (
        <div className="card space-y-2.5">
          <div className="text-sm font-semibold text-uzhavan-text">Recorded Installment Ledger ({allTransactions.length})</div>
          {allTransactions.length === 0 ? (
            <p className="text-xs text-uzhavan-muted">No installment transactions recorded yet.</p>
          ) : (
            <div className="divide-y divide-uzhavan-border text-xs tabular-nums">
              {allTransactions.map((tx) => (
                <div key={tx.id} className="py-2.5 flex flex-wrap justify-between gap-2">
                  <span>
                    <strong className="text-uzhavan-primary">{tx.tx_code}</strong> • {tx.payment_code} ({tx.order_code}) •{' '}
                    {tx.direction.replace(/_/g, ' → ')} ({tx.payment_stage})
                  </span>
                  <span className="font-semibold text-uzhavan-text">
                    ₹{tx.amount} • {tx.payment_date}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
      <div className="card p-0 overflow-hidden">
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-uzhavan-border bg-uzhavan-bg text-xs text-uzhavan-muted">
              <tr>
                <th className="px-4 py-3 font-medium">Payment / Order</th>
                <th className="px-4 py-3 font-medium">Amounts</th>
                <th className="px-4 py-3 font-medium">Reference</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-uzhavan-border">
              {filteredPayments.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-3 text-xs">
                    <div className="font-semibold text-uzhavan-primary">{p.payment_code}</div>
                    <div className="text-uzhavan-muted">
                      Order: {p.order_code} • {p.buyer_name}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs tabular-nums">
                    <div>Total: ₹{p.total_amount}</div>
                    <div className="text-uzhavan-primary">Paid: ₹{p.paid_amount}</div>
                    <div className="font-medium text-uzhavan-text">Pending: ₹{p.pending_amount}</div>
                  </td>
                  <td className="px-4 py-3 text-xs">
                    <div>{p.transaction_reference || 'Not recorded'}</div>
                    <div className="text-uzhavan-muted">{p.payment_date || '—'}</div>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={p.payment_status} />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5 items-center">
                      <input
                        type="number"
                        className="input-field w-24 py-1 text-xs min-h-[36px]"
                        placeholder="Paid ₹"
                        value={editMap[p.id]?.paid_amount ?? p.paid_amount}
                        onChange={(e) =>
                          setEditMap({ ...editMap, [p.id]: { ...editMap[p.id], paid_amount: e.target.value } })
                        }
                      />
                      <button
                        type="button"
                        onClick={() => handleUpdate(p)}
                        className="btn-secondary py-1 px-2.5 text-xs min-h-[36px]"
                      >
                        Save
                      </button>
                      <button
                        type="button"
                        onClick={() => openStatement(p.id)}
                        className="btn-subtle-accent py-1 px-2.5 text-xs min-h-[36px]"
                      >
                        Reconcile
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="md:hidden divide-y divide-uzhavan-border">
          {filteredPayments.map((p) => (
            <div key={p.id} className="p-4 space-y-2.5 text-xs">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-semibold text-uzhavan-primary">{p.payment_code}</div>
                  <div className="text-uzhavan-muted">
                    {p.order_code} • {p.buyer_name}
                  </div>
                </div>
                <StatusBadge status={p.payment_status} />
              </div>
              <div className="grid grid-cols-3 gap-2 tabular-nums">
                <div>
                  <div className="text-uzhavan-muted">Total</div>
                  <div className="font-medium">₹{p.total_amount}</div>
                </div>
                <div>
                  <div className="text-uzhavan-muted">Paid</div>
                  <div className="font-medium text-uzhavan-primary">₹{p.paid_amount}</div>
                </div>
                <div>
                  <div className="text-uzhavan-muted">Pending</div>
                  <div className="font-medium">₹{p.pending_amount}</div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => openStatement(p.id)}
                className="btn-subtle-accent w-full py-2 text-xs min-h-[38px]"
              >
                Open Reconciliation Statement
              </button>
            </div>
          ))}
        </div>
      </div>
      )}

      {/* P0-D Full Settlement Reconciliation Statement & Ledger */}
      {statement && (
        <section className="card space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <FileText className="h-4 w-4 text-uzhavan-primary" />
              <span>
                Settlement Statement — {statement.payment_code} ({statement.order_code})
              </span>
            </h2>
            <StatusBadge status={statement.payment_status} />
          </div>

          <div className="grid gap-3 md:grid-cols-2 text-xs tabular-nums">
            <div className="card-tonal space-y-1">
              <div className="font-semibold text-uzhavan-text">Buyer → FPO Inward Receipts</div>
              <div>Agreed Order Total: ₹{statement.buyer_inward_summary.agreed_order_total}</div>
              <div className="text-uzhavan-primary">
                Received from Buyer: ₹{statement.buyer_inward_summary.received_from_buyer}
              </div>
              <div className="font-semibold">
                Pending Receivable: ₹{statement.buyer_inward_summary.pending_from_buyer}
              </div>
            </div>
            <div className="card-tonal space-y-1">
              <div className="font-semibold text-uzhavan-text">FPO → Farmer Settlement Payouts</div>
              <div>Farmer Net Payable Pool: ₹{statement.fpo_outward_summary.total_farmer_net_payable}</div>
              <div className="text-uzhavan-primary">
                Disbursed to Farmers: ₹{statement.fpo_outward_summary.disbursed_to_farmers}
              </div>
              <div className="font-semibold">
                Pending Farmer Balance: ₹{statement.fpo_outward_summary.pending_to_farmers}
              </div>
            </div>
          </div>

          {/* Farmer Settlement Allocations */}
          {statement.farmer_settlements?.length > 0 && (
            <div className="text-xs space-y-1.5 border-t border-uzhavan-border pt-2">
              <div className="font-semibold text-uzhavan-text">Farmer-Wise Settlement Breakdown</div>
              {statement.farmer_settlements.map((fs) => (
                <div key={fs.id} className="flex flex-wrap justify-between gap-2 card-tonal py-2 px-3">
                  <span>
                    <strong>{fs.farmer_name}</strong> ({fs.allocated_quantity_kg} kg) • Gross ₹{fs.gross_share_amount} − Exp ₹
                    {fs.deducted_expenses_amount} = <strong>Net ₹{fs.net_payable_amount}</strong>
                  </span>
                  <span className="tabular-nums">
                    Paid ₹{fs.paid_to_farmer_amount} • Pending <strong>₹{fs.pending_farmer_amount}</strong>
                  </span>
                </div>
              ))}
            </div>
          )}

          {/* Allocate Farmer Settlement Share */}
          <form onSubmit={handleAllocateShare} className="grid gap-2 sm:grid-cols-5 border-t border-uzhavan-border pt-3">
            <select
              className="input-field"
              value={allocForm.farmer_id}
              onChange={(e) => setAllocForm({ ...allocForm, farmer_id: e.target.value })}
            >
              {farmers.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.full_name}
                </option>
              ))}
            </select>
            <input
              type="number"
              className="input-field"
              placeholder="Qty (kg)"
              value={allocForm.allocated_quantity_kg}
              onChange={(e) => setAllocForm({ ...allocForm, allocated_quantity_kg: e.target.value })}
            />
            <input
              required
              type="number"
              className="input-field"
              placeholder="Gross Share ₹"
              value={allocForm.gross_share_amount}
              onChange={(e) => setAllocForm({ ...allocForm, gross_share_amount: e.target.value })}
            />
            <input
              type="number"
              className="input-field"
              placeholder="Expenses ₹"
              value={allocForm.deducted_expenses_amount}
              onChange={(e) => setAllocForm({ ...allocForm, deducted_expenses_amount: e.target.value })}
            />
            <button type="submit" className="btn-secondary">
              Allocate Share
            </button>
          </form>

          {/* Record Advance / Partial / Final Transaction */}
          <form onSubmit={handleRecordTx} className="grid gap-2 sm:grid-cols-6 border-t border-uzhavan-border pt-3">
            <select
              className="input-field"
              value={txForm.direction}
              onChange={(e) => setTxForm({ ...txForm, direction: e.target.value })}
            >
              <option value="buyer_to_fpo">Buyer → FPO</option>
              <option value="fpo_to_farmer">FPO → Farmer</option>
            </select>
            <select
              className="input-field"
              value={txForm.payment_stage}
              onChange={(e) => setTxForm({ ...txForm, payment_stage: e.target.value })}
            >
              <option value="advance">Advance</option>
              <option value="partial">Partial</option>
              <option value="final">Final</option>
            </select>
            {txForm.direction === 'fpo_to_farmer' ? (
              <select
                className="input-field"
                value={txForm.farmer_id}
                onChange={(e) => setTxForm({ ...txForm, farmer_id: e.target.value })}
              >
                {farmers.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.full_name}
                  </option>
                ))}
              </select>
            ) : (
              <select
                className="input-field"
                value={txForm.payment_mode}
                onChange={(e) => setTxForm({ ...txForm, payment_mode: e.target.value })}
              >
                <option value="bank_transfer_tracked">Bank Transfer</option>
                <option value="neft_rtgs">NEFT / RTGS</option>
                <option value="upi">UPI</option>
              </select>
            )}
            <input
              required
              type="number"
              min="1"
              className="input-field"
              placeholder="Amount ₹ *"
              value={txForm.amount}
              onChange={(e) => setTxForm({ ...txForm, amount: e.target.value })}
            />
            <input
              className="input-field"
              placeholder="UTR / Ref"
              value={txForm.transaction_reference}
              onChange={(e) => setTxForm({ ...txForm, transaction_reference: e.target.value })}
            />
            <button type="submit" className="btn-primary">
              <Plus className="h-3.5 w-3.5" />
              <span>Record Tx</span>
            </button>
          </form>

          {/* Reminder */}
          <div className="flex flex-wrap gap-2 border-t border-uzhavan-border pt-3">
            <input
              className="input-field flex-1"
              placeholder="Send payment reminder note..."
              value={reminderMsg}
              onChange={(e) => setReminderMsg(e.target.value)}
            />
            <button type="button" onClick={handleSendReminder} className="btn-secondary">
              <Bell className="h-3.5 w-3.5 text-uzhavan-primary" />
              <span>Log Reminder</span>
            </button>
          </div>

          {/* Transaction Ledger History */}
          {statement.transaction_history?.length > 0 && (
            <div className="text-xs border-t border-uzhavan-border pt-2 space-y-1">
              <div className="font-semibold text-uzhavan-text">Transaction Audit History</div>
              {statement.transaction_history.map((tx) => (
                <div key={tx.id} className="flex flex-wrap justify-between gap-2 text-uzhavan-muted-strong tabular-nums">
                  <span>
                    <strong className="text-uzhavan-primary">{tx.tx_code}</strong> • {tx.direction} ({tx.payment_stage}) •{' '}
                    {tx.payment_mode} {tx.transaction_reference ? `• Ref: ${tx.transaction_reference}` : ''}
                  </span>
                  <span className="font-semibold text-uzhavan-text">
                    ₹{tx.amount} ({tx.payment_date})
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
