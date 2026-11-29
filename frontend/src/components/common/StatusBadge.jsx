import React from 'react';

const STYLES = {
  New: 'bg-uzhavan-danger-soft text-uzhavan-danger-text',
  'Under Review': 'bg-uzhavan-yellow-soft text-uzhavan-yellow-text',
  Assigned: 'bg-uzhavan-primary-container text-uzhavan-on-primary-container',
  'Waiting for Farmer': 'bg-uzhavan-yellow-soft text-uzhavan-yellow-text',
  Resolved: 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container',
  available: 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container',
  busy: 'bg-uzhavan-yellow-soft text-uzhavan-yellow-text',
  offline: 'bg-uzhavan-surface-low text-uzhavan-muted-strong',
  high: 'bg-uzhavan-danger-soft text-uzhavan-danger-text',
  medium: 'bg-uzhavan-yellow-soft text-uzhavan-yellow-text',
  low: 'bg-uzhavan-surface-low text-uzhavan-muted-strong',
  critical: 'bg-uzhavan-danger text-white',
  paid: 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container',
  partial: 'bg-uzhavan-yellow-soft text-uzhavan-yellow-text',
  pending: 'bg-uzhavan-surface-low text-uzhavan-muted-strong',
  local_only: 'bg-uzhavan-surface-low text-uzhavan-muted-strong',
  failed: 'bg-uzhavan-danger-soft text-uzhavan-danger-text',
  synced: 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container',
  active: 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container',
  open: 'bg-uzhavan-primary-container text-uzhavan-on-primary-container',
  matched: 'bg-uzhavan-leaf-soft text-uzhavan-on-primary-container',
};

export default function StatusBadge({ status }) {
  const cls = STYLES[status] || 'bg-uzhavan-surface-low text-uzhavan-muted-strong';
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${cls}`}>
      {status}
    </span>
  );
}
