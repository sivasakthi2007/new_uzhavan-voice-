import React from 'react';

/**
 * Clean horizontal workflow tab navigation with brand-green active bottom underline.
 * Single-row scrollable on narrow mobile screens (`overflow-x-auto`) with zero wrapping/overlap.
 */
export default function HorizontalTabs({
  tabs = [],
  activeTab,
  onChange,
  lang = 'ta',
  ariaLabel = 'Workflow sections',
  className = '',
}) {
  return (
    <div
      role="tablist"
      aria-label={ariaLabel}
      className={`flex items-stretch gap-1 sm:gap-2 overflow-x-auto no-scrollbar border-b border-uzhavan-border bg-white/60 rounded-t-xl px-1 sm:px-2 ${className}`}
    >
      {tabs.map((tab) => {
        const isActive = activeTab === tab.id;
        const primaryLabel = lang === 'ta' && tab.labelTa ? tab.labelTa : tab.labelEn || tab.label;
        const secondaryLabel = lang === 'ta' && tab.labelTa && tab.showSubEn && tab.labelEn ? tab.labelEn : null;
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange(tab.id)}
            className={`relative shrink-0 whitespace-nowrap inline-flex items-center gap-1.5 px-3 sm:px-4 py-3 text-xs sm:text-sm transition-colors border-b-2 -mb-px min-h-[44px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-uzhavan-primary/30 ${
              isActive
                ? 'border-uzhavan-primary text-uzhavan-primary font-semibold'
                : 'border-transparent text-uzhavan-muted-strong font-medium hover:text-uzhavan-text hover:border-uzhavan-border'
            }`}
          >
            <span>{primaryLabel}</span>
            {secondaryLabel && (
              <span className="hidden md:inline text-[11px] opacity-75 font-normal">({secondaryLabel})</span>
            )}
            {typeof tab.count === 'number' && (
              <span
                className={`inline-flex items-center justify-center rounded-full px-1.5 py-0.5 text-[11px] leading-none tabular-nums ${
                  isActive
                    ? 'bg-uzhavan-primary-container text-uzhavan-primary font-semibold'
                    : 'bg-uzhavan-surface-low text-uzhavan-muted-strong'
                }`}
              >
                {tab.count}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
