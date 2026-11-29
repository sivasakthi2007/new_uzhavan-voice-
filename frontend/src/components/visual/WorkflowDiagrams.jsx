import React from 'react';
import { ArrowRight, CheckCircle2, Sprout, Truck, IndianRupee, Stethoscope, Mic } from 'lucide-react';
import { CROP_STAGE_OPTIONS } from '../../data/visualCatalog';

/**
 * Interactive Crop Stage Flow Diagram (Sowing -> Vegetative -> Flowering -> Harvest Ready).
 */
export function CropLifecycleDiagram({ lang = 'ta', currentStage = '', onSelectStage = null }) {
  const lowerStage = (currentStage || '').toLowerCase();
  const activeIdx = CROP_STAGE_OPTIONS.findIndex((st) => {
    if (st.key === 'Sowing') return lowerStage.includes('sow') || lowerStage.includes('nursery');
    if (st.key === 'Tillering / Vegetative')
      return lowerStage.includes('tiller') || lowerStage.includes('vegetative');
    if (st.key === 'Flowering') return lowerStage.includes('flower') || lowerStage.includes('bunch');
    if (st.key === 'Harvest Ready') return lowerStage.includes('harvest') || lowerStage.includes('mature');
    return false;
  });

  return (
    <div className="card-tonal space-y-3" aria-label="Crop Lifecycle Diagram">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-semibold text-uzhavan-text">
          <Sprout className="h-4 w-4 text-uzhavan-primary shrink-0" />
          <span>{lang === 'ta' ? 'பயிர் வளர்ச்சி நிலை' : 'Crop Growth Stage Flow'}</span>
        </div>
        <span className="text-[11px] text-uzhavan-muted-strong">
          {onSelectStage
            ? lang === 'ta'
              ? 'நிலையைத் தேர்வு செய்யவும்'
              : 'Tap stage to select'
            : currentStage || 'Active'}
        </span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
        {CROP_STAGE_OPTIONS.map((stage, idx) => {
          const isCurrent = idx === activeIdx;
          const isPassed = activeIdx > idx;
          const Tag = onSelectStage ? 'button' : 'div';
          return (
            <Tag
              key={stage.key}
              type={onSelectStage ? 'button' : undefined}
              onClick={onSelectStage ? () => onSelectStage(stage.key) : undefined}
              className={`rounded-xl border p-2.5 text-left transition-colors flex flex-col gap-1 min-h-[56px] ${
                isCurrent
                  ? 'border-uzhavan-primary bg-uzhavan-primary-container text-uzhavan-on-primary-container'
                  : isPassed
                  ? 'border-uzhavan-leaf/50 bg-white text-uzhavan-text'
                  : 'border-uzhavan-border bg-white text-uzhavan-text hover:border-uzhavan-primary'
              }`}
            >
              <div className="flex items-center justify-between gap-1 text-[11px] font-semibold text-uzhavan-primary">
                <span>0{idx + 1}</span>
                {(isCurrent || isPassed) && <CheckCircle2 className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />}
              </div>
              <div className="text-xs font-semibold leading-snug break-words">
                {lang === 'ta' ? stage.labelTa : stage.labelEn}
              </div>
              <div className="text-[11px] text-uzhavan-muted-strong break-words">
                {lang === 'ta' ? stage.descTa : stage.descEn}
              </div>
            </Tag>
          );
        })}
      </div>
    </div>
  );
}

/**
 * Clean Data & Workflow Chain: Farmer Harvest -> FPO Collective Pool -> Buyer Dispatch.
 */
export function MarketChainDiagram({ lang = 'ta' }) {
  const nodes = [
    {
      title: lang === 'ta' ? 'விவசாயி அறுவடை' : 'Farmer Harvest',
      desc: lang === 'ta' ? 'எதிர்பார்க்கப்படும் விளைச்சல்' : 'Expected farm lot',
    },
    {
      title: lang === 'ta' ? 'FPO பயிர் திரட்டல்' : 'FPO Lot Pooling',
      desc: lang === 'ta' ? 'தரம் பிரிப்பு & எடை' : 'Grading & collective pool',
    },
    {
      title: lang === 'ta' ? 'வாங்குபவர் ஆர்டர்' : 'Buyer Dispatch',
      desc: lang === 'ta' ? 'உறுதியான விலை & கணக்கு' : 'Confirmed price & settlement',
    },
  ];
  return (
    <div className="card-tonal space-y-2.5" aria-label="Market Coordination Workflow">
      <div className="text-xs font-semibold text-uzhavan-text">
        {lang === 'ta' ? 'சந்தை இணைப்பு செயல்முறை' : 'FPO Market Coordination Flow'}
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
        {nodes.map((n, i) => (
          <div key={n.title} className="rounded-lg border border-uzhavan-border bg-white p-3 flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="text-[11px] font-semibold text-uzhavan-primary">0{i + 1}</div>
              <div className="text-xs font-semibold text-uzhavan-text break-words">{n.title}</div>
              <div className="text-[11px] text-uzhavan-muted-strong break-words">{n.desc}</div>
            </div>
            {i < nodes.length - 1 && <ArrowRight className="h-4 w-4 text-uzhavan-primary shrink-0 hidden sm:block" />}
          </div>
        ))}
      </div>
    </div>
  );
}

/**
 * Clean Data & Status Card for Logistics Journey (no decorative images).
 */
export function LogisticsFlowDiagram({ lang = 'ta', selectedStatus = 'all', onSelectStatus = null }) {
  const stages = [
    { key: 'all', titleTa: 'அனைத்தும்', descTa: 'முழு விவரம்', titleEn: 'All Stages', descEn: 'Full view' },
    { key: 'scheduled', titleTa: 'தயார் நிலை', descTa: 'கிடங்கு ஏற்றம்', titleEn: 'Scheduled', descEn: 'Collection hub' },
    { key: 'in_transit', titleTa: 'வழியில்', descTa: 'வாகன பயணம்', titleEn: 'In Transit', descEn: 'On route' },
    { key: 'delivered', titleTa: 'கிடைத்தது', descTa: 'இறக்குதல் முடிவு', titleEn: 'Delivered', descEn: 'Completed' },
  ];

  return (
    <div className="card space-y-3">
      <div className="flex items-center gap-2 text-sm font-semibold text-uzhavan-text">
        <Truck className="h-4 w-4 text-uzhavan-primary shrink-0" />
        <span>{lang === 'ta' ? 'போக்குவரத்து & சேமிப்பு கிடங்கு நிலை' : 'Logistics & Dispatch Status'}</span>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {stages.map((st) => {
          const active = selectedStatus === st.key;
          const Tag = onSelectStatus ? 'button' : 'div';
          return (
            <Tag
              key={st.key}
              type={onSelectStatus ? 'button' : undefined}
              onClick={onSelectStatus ? () => onSelectStatus(st.key) : undefined}
              className={`rounded-lg border p-2.5 text-left transition-colors min-h-[48px] ${
                active
                  ? 'border-uzhavan-primary bg-uzhavan-primary-container text-uzhavan-on-primary-container'
                  : 'border-uzhavan-border bg-uzhavan-surface-low text-uzhavan-text hover:border-uzhavan-primary'
              }`}
            >
              <div className="text-xs font-semibold leading-snug break-words">{lang === 'ta' ? st.titleTa : st.titleEn}</div>
              <div className="text-[11px] text-uzhavan-muted-strong leading-snug break-words mt-0.5">
                {lang === 'ta' ? st.descTa : st.descEn}
              </div>
            </Tag>
          );
        })}
      </div>
    </div>
  );
}

/**
 * Clean Data & Status Card for Payment Settlement Breakdown (no decorative images).
 */
export function PaymentBreakdownDiagram({
  lang = 'ta',
  payments = [],
  selectedStatus = 'all',
  onSelectStatus = null,
}) {
  const totalAgreed = payments.reduce((sum, p) => sum + Number(p.total_amount || 0), 0);
  const totalPaid = payments.reduce((sum, p) => sum + Number(p.paid_amount || 0), 0);
  const totalPending = payments.reduce((sum, p) => sum + Number(p.pending_amount || 0), 0);
  const pct = totalAgreed > 0 ? Math.min(100, Math.round((totalPaid / totalAgreed) * 100)) : 0;

  const filters = [
    { key: 'all', label: lang === 'ta' ? 'அனைத்தும்' : 'All' },
    { key: 'paid', label: lang === 'ta' ? 'செலுத்தியது' : 'Paid' },
    { key: 'partial', label: lang === 'ta' ? 'பகுதி தொகை' : 'Partial' },
    { key: 'pending', label: lang === 'ta' ? 'நிலுவை' : 'Pending' },
  ];

  return (
    <div className="card space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-uzhavan-text">
          <IndianRupee className="h-4 w-4 text-uzhavan-primary shrink-0" />
          <span>{lang === 'ta' ? 'கணக்கு தீர்வு நிலை (Settlement)' : 'Order Settlement Breakdown'}</span>
        </div>
        {onSelectStatus && (
          <div className="flex flex-wrap gap-1.5">
            {filters.map((f) => (
              <button
                key={f.key}
                type="button"
                onClick={() => onSelectStatus(f.key)}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold border transition-colors ${
                  selectedStatus === f.key
                    ? 'border-uzhavan-primary bg-uzhavan-primary text-white'
                    : 'border-uzhavan-border bg-white text-uzhavan-text hover:bg-uzhavan-surface-low'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs tabular-nums">
        <div className="card-tonal">
          <div className="text-uzhavan-muted">{lang === 'ta' ? 'ஒப்புக்கொண்ட மொத்த தொகை' : 'Agreed Order Total'}</div>
          <div className="text-base font-bold text-uzhavan-text mt-0.5">₹{totalAgreed.toLocaleString()}</div>
        </div>
        <div className="rounded-xl bg-uzhavan-leaf-soft p-4">
          <div className="text-uzhavan-on-primary-container">{lang === 'ta' ? 'பெற்ற தொகை' : 'Paid Amount'}</div>
          <div className="text-base font-bold text-uzhavan-primary mt-0.5">₹{totalPaid.toLocaleString()} ({pct}%)</div>
        </div>
        <div className="rounded-xl bg-uzhavan-yellow-soft p-4">
          <div className="text-uzhavan-yellow-text">{lang === 'ta' ? 'நிலுவை தொகை' : 'Pending Balance'}</div>
          <div className="text-base font-bold text-uzhavan-yellow-text mt-0.5">₹{totalPending.toLocaleString()}</div>
        </div>
      </div>

      <div className="h-2.5 w-full rounded-full bg-uzhavan-surface-low overflow-hidden border border-uzhavan-border">
        <div
          className="h-full bg-uzhavan-primary transition-all duration-300"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

/**
 * Clean Graphical Support Escalation Workflow Diagram (no decorative illustrations).
 */
export function SupportEscalationDiagram({ lang = 'ta' }) {
  const steps = [
    {
      icon: Mic,
      title: lang === 'ta' ? 'குரல் / அறிகுறி' : 'Voice / Symptoms',
      desc: lang === 'ta' ? 'பயிர் & இலை அறிகுறி' : 'Describe crop & leaf signs',
    },
    {
      icon: Sprout,
      title: lang === 'ta' ? 'TNAU / ICAR வழிகாட்டி' : 'Verified Advisory',
      desc: lang === 'ta' ? 'பரிசோதிக்கப்பட்ட ஆலோசனை' : 'Field hygiene guidance',
    },
    {
      icon: Stethoscope,
      title: lang === 'ta' ? 'வேளாண் நிபுணர்' : 'FPO & Agri Expert',
      desc: lang === 'ta' ? 'நேரடி வழக்கு தீர்வு' : 'Diagnosed resolution',
    },
  ];

  return (
    <div className="card-tonal space-y-2.5">
      <div className="text-xs font-semibold text-uzhavan-text">
        {lang === 'ta' ? 'பயிர் உதவி செயல்முறை' : 'Crop Support Escalation Workflow'}
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
        {steps.map((s) => {
          const Icon = s.icon;
          return (
            <div key={s.title} className="rounded-lg border border-uzhavan-border bg-white p-3 flex items-center gap-2.5">
              <div className="h-8 w-8 rounded-lg bg-uzhavan-primary-container text-uzhavan-primary flex items-center justify-center shrink-0">
                <Icon className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <div className="text-xs font-semibold text-uzhavan-text break-words">{s.title}</div>
                <div className="text-[11px] text-uzhavan-muted-strong break-words">{s.desc}</div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
