import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';

export default function FpoOverviewPage() {
  const [data, setData] = useState(null);
  const [recentCases, setRecentCases] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getFpoOverview(), api.listCases()])
      .then(([ov, cases]) => {
        setData(ov);
        setRecentCases((cases || []).slice(0, 6));
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="card text-sm text-uzhavan-muted">Loading operations overview...</div>;
  if (!data) return <div className="card text-sm text-uzhavan-danger">Unable to load FPO overview.</div>;

  const m = data.metrics;

  const kpis = [
    { label: 'Registered Farmers', meta: `${m.active_farmers} Active`, value: m.total_farmers, to: '/fpo/farmers' },
    { label: 'New Support Cases', meta: `${m.total_cases} Total`, value: m.new_support_cases, to: '/fpo/cases', warn: m.new_support_cases > 0 },
    { label: 'Assigned to Experts', meta: `${m.pending_followups} Pending Follow-up`, value: m.assigned_cases, to: '/fpo/experts' },
    { label: 'Resolved Cases', meta: 'Completed', value: m.resolved_cases, to: '/fpo/cases' },
    { label: 'Crop Aggregation Lots', meta: `${m.total_orders} Orders`, value: m.aggregation_records, to: '/fpo/aggregation' },
    { label: 'Buyer Requirements', meta: 'Open & Matched', value: m.buyer_requirements, to: '/fpo/buyers' },
  ];

  return (
    <div className="space-y-8">
      {/* Page Title & Demo Data Label */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold text-uzhavan-text">FPO Overview</h1>
          {data.has_demo_data && (
            <span className="rounded-full bg-uzhavan-yellow-soft px-3 py-1 text-xs font-semibold text-uzhavan-yellow-text">
              Demo Data Loaded
            </span>
          )}
        </div>
        <Link to="/fpo/cases" className="btn-primary">
          Open Support Queue
        </Link>
      </div>

      {/* 6 KPI Summary Cards (Real DB counts) */}
      <section aria-label="Key Operational Metrics" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {kpis.map((k) => (
          <Link
            key={k.label}
            to={k.to}
            className="card p-5 flex flex-col justify-between gap-3 hover:border-uzhavan-primary transition-colors"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-uzhavan-muted-strong">{k.label}</span>
              <span className="text-xs font-medium text-uzhavan-primary whitespace-nowrap">{k.meta}</span>
            </div>
            <span
              className={`text-3xl font-bold tabular-nums ${
                k.warn ? 'text-uzhavan-yellow-text' : 'text-uzhavan-text'
              }`}
            >
              {k.value}
            </span>
          </Link>
        ))}
      </section>

      {/* Bottom Row: Recent Farmer Requests Table + Case Status & Crops */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Recent Farmer Requests */}
        <div className="lg:col-span-2 card p-0 overflow-hidden">
          <header className="px-5 py-4 border-b border-uzhavan-border flex items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-uzhavan-text">Recent Farmer Support Requests</h2>
            <Link to="/fpo/cases" className="text-xs font-semibold text-uzhavan-primary hover:underline whitespace-nowrap">
              View All Cases
            </Link>
          </header>

          {recentCases.length === 0 ? (
            <p className="p-5 text-sm text-uzhavan-muted">No support requests recorded yet.</p>
          ) : (
            <>
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead className="bg-uzhavan-surface-low border-b border-uzhavan-border text-xs text-uzhavan-muted-strong">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Case ID</th>
                      <th className="px-5 py-3 font-semibold">Farmer</th>
                      <th className="px-5 py-3 font-semibold">Summary</th>
                      <th className="px-5 py-3 font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-uzhavan-border text-sm">
                    {recentCases.map((cs) => (
                      <tr key={cs.id} className="hover:bg-uzhavan-surface-low">
                        <td className="px-5 py-3.5 mono-id text-uzhavan-text whitespace-nowrap">{cs.case_code}</td>
                        <td className="px-5 py-3.5">
                          {cs.farmer_name} • {cs.farmer_village}
                        </td>
                        <td className="px-5 py-3.5 text-uzhavan-muted-strong">{cs.problem_title}</td>
                        <td className="px-5 py-3.5">
                          <StatusBadge status={cs.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="md:hidden divide-y divide-uzhavan-border">
                {recentCases.map((cs) => (
                  <div key={cs.id} className="p-4 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="mono-id text-uzhavan-primary">{cs.case_code}</span>
                      <StatusBadge status={cs.status} />
                    </div>
                    <div className="text-sm font-semibold text-uzhavan-text">{cs.problem_title}</div>
                    <div className="text-xs text-uzhavan-muted-strong">
                      {cs.farmer_name} • {cs.farmer_village} ({cs.crop_name})
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Support Case Status Grid & Active Crops */}
        <div className="space-y-5">
          <article className="card p-5 space-y-4">
            <header>
              <h2 className="text-base font-semibold text-uzhavan-text">Support Case Status</h2>
              <p className="text-xs text-uzhavan-muted-strong">{m.total_cases} total cases in database</p>
            </header>
            <div className="grid grid-cols-2 gap-3">
              {(data.cases_by_status || []).map((row) => (
                <div
                  key={row.status}
                  className={`rounded-xl p-3.5 flex flex-col gap-1 ${
                    row.status === 'Resolved'
                      ? 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container'
                      : 'bg-uzhavan-surface-low text-uzhavan-text'
                  }`}
                >
                  <span className="text-xs font-medium text-uzhavan-muted-strong">{row.status}</span>
                  <span className="text-2xl font-bold tabular-nums">{row.count}</span>
                </div>
              ))}
            </div>
          </article>

          <article className="card p-5 space-y-3">
            <header>
              <h2 className="text-base font-semibold text-uzhavan-text">Registered Crop Area</h2>
              <p className="text-xs text-uzhavan-muted-strong">Active farm records</p>
            </header>
            {data.active_crops_acreage?.length === 0 ? (
              <p className="text-sm text-uzhavan-muted">No active crop records.</p>
            ) : (
              <ul className="divide-y divide-uzhavan-border text-sm">
                {data.active_crops_acreage.map((row) => (
                  <li key={row.crop_name} className="py-2 first:pt-0 last:pb-0 flex justify-between">
                    <span className="font-medium text-uzhavan-text">{row.crop_name}</span>
                    <span className="mono-id text-uzhavan-primary">{row.acres} ac</span>
                  </li>
                ))}
              </ul>
            )}
          </article>
        </div>
      </section>
    </div>
  );
}
