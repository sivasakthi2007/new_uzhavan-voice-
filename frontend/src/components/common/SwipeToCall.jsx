import React, { useRef, useState } from 'react';
import { Phone, PhoneCall, ChevronRight, X, RotateCcw } from 'lucide-react';

/**
 * Accessible horizontal Swipe-to-Call control for first-time smartphone users.
 * Supports:
 * 1. Pointer drag (touch & mouse) from left to right with threshold >= 78%
 * 2. Keyboard navigation (ArrowRight, Enter, End, Escape) on role="slider"
 * 3. Direct "Tap to Call" accessible alternative button
 * 4. Mandatory accidental-call prevention confirmation modal/panel with `tel:` link and Cancel/Reset
 */
export default function SwipeToCall({
  contactName,
  contactRole,
  phone,
  locationText,
  lang = 'ta',
  onDialerConfirmed = null,
}) {
  const trackRef = useRef(null);
  const [progress, setProgress] = useState(0); // 0 to 100
  const [dragging, setDragging] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [dialerLaunchedMsg, setDialerLaunchedMsg] = useState(false);

  const sanitizedTel = `tel:${String(phone || '').replace(/[^+\d]/g, '')}`;

  const resetSlider = () => {
    setDragging(false);
    setProgress(0);
    setConfirmOpen(false);
  };

  const openConfirmation = () => {
    setDragging(false);
    setProgress(100);
    setConfirmOpen(true);
    setDialerLaunchedMsg(false);
  };

  const computeProgressFromClientX = (clientX) => {
    const el = trackRef.current;
    if (!el) return 0;
    const rect = el.getBoundingClientRect();
    const handleSize = 48;
    const usable = Math.max(rect.width - handleSize - 8, 1);
    const offset = clientX - rect.left - handleSize / 2 - 4;
    return Math.max(0, Math.min(100, Math.round((offset / usable) * 100)));
  };

  const handlePointerDown = (e) => {
    if (confirmOpen) return;
    setDragging(true);
    if (e.currentTarget.setPointerCapture) {
      try {
        e.currentTarget.setPointerCapture(e.pointerId);
      } catch {
        // Safe ignore in non-capture environments (e.g. jsdom)
      }
    }
    const next = computeProgressFromClientX(e.clientX);
    if (next > 0) setProgress(next);
  };

  const handlePointerMove = (e) => {
    if (!dragging || confirmOpen) return;
    const next = computeProgressFromClientX(e.clientX);
    setProgress(next);
    if (next >= 82) {
      openConfirmation();
    }
  };

  const handlePointerUp = () => {
    if (!dragging) return;
    setDragging(false);
    if (progress >= 78) {
      openConfirmation();
    } else {
      setProgress(0);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'ArrowRight' || e.key === 'Right') {
      e.preventDefault();
      const next = Math.min(100, progress + 25);
      setProgress(next);
      if (next >= 80) openConfirmation();
    } else if (e.key === 'ArrowLeft' || e.key === 'Left') {
      e.preventDefault();
      setProgress((p) => Math.max(0, p - 25));
    } else if (e.key === 'End' || e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      openConfirmation();
    } else if (e.key === 'Escape') {
      e.preventDefault();
      resetSlider();
    }
  };

  return (
    <div className="space-y-2">
      {/* Swipe Track */}
      <div className="flex flex-col sm:flex-row sm:items-center gap-2">
        <div
          ref={trackRef}
          role="slider"
          tabIndex={0}
          aria-label={`${contactName} — ${lang === 'ta' ? 'அழைக்க Swipe செய்யவும்' : 'Swipe right to call'}`}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
          onKeyDown={handleKeyDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          className="relative w-full sm:flex-1 h-14 shrink-0 rounded-full border border-uzhavan-border bg-uzhavan-surface-low overflow-hidden select-none touch-none flex items-center px-1.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-uzhavan-primary"
        >
          {/* Animated Emerald Fill */}
          <div
            className="absolute inset-y-0 left-0 bg-uzhavan-primary-container transition-all duration-100 pointer-events-none"
            style={{ width: `${Math.max(progress, 0)}%` }}
          />

          {/* Centered Instruction */}
          <div className="relative z-10 w-full flex items-center justify-center pl-12 pr-4 pointer-events-none">
            <span className="text-xs sm:text-sm font-semibold text-uzhavan-primary flex items-center gap-1 truncate">
              <span>{lang === 'ta' ? 'அழைக்க Swipe செய்யவும்' : 'Swipe right to call'}</span>
              <ChevronRight className="h-4 w-4 shrink-0" />
            </span>
          </div>

          {/* Draggable Phone Handle */}
          <button
            type="button"
            tabIndex={-1}
            aria-hidden="true"
            onPointerDown={handlePointerDown}
            style={{ left: `calc(4px + ${(progress / 100)} * (100% - 56px))` }}
            className={`absolute top-1 bottom-1 w-12 rounded-full bg-uzhavan-primary text-white flex items-center justify-center shadow-sm ${
              dragging ? 'cursor-grabbing scale-105' : 'cursor-grab transition-all duration-150'
            }`}
          >
            <Phone className="h-5 w-5" />
          </button>
        </div>

        {/* Accessible Tap-to-Call Alternative */}
        <button
          type="button"
          onClick={openConfirmation}
          className="btn-secondary rounded-full px-4 py-2 text-xs font-semibold min-h-[48px] shrink-0"
        >
          <PhoneCall className="h-4 w-4 text-uzhavan-primary shrink-0" />
          <span>{lang === 'ta' ? 'தட்டி அழைக்க' : 'Tap to Call'}</span>
        </button>
      </div>

      {/* Confirmation Step (Prevents accidental calls & opens native device tel: dialer) */}
      {confirmOpen && (
        <div
          role="dialog"
          aria-modal="false"
          aria-label={lang === 'ta' ? 'அழைப்பு உறுதிப்படுத்தல்' : 'Confirm phone call'}
          className="rounded-xl border border-uzhavan-primary bg-white p-3.5 space-y-2.5 shadow-sm"
        >
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <div className="text-xs font-semibold text-uzhavan-primary">
                {lang === 'ta' ? 'அழைப்பதை உறுதிப்படுத்தவும்' : 'Confirm Before Calling'}
              </div>
              <div className="text-sm font-bold text-uzhavan-text mt-0.5 break-words">{contactName}</div>
              <div className="text-xs text-uzhavan-muted-strong break-words">
                {contactRole}
                {locationText ? ` • ${locationText}` : ''}
              </div>
              <div className="mono-id text-uzhavan-primary mt-1 font-semibold">{phone}</div>
            </div>
            <button
              type="button"
              onClick={resetSlider}
              aria-label={lang === 'ta' ? 'ரத்து செய்' : 'Cancel'}
              className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-uzhavan-border text-uzhavan-muted-strong hover:bg-uzhavan-surface-low shrink-0"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <p className="text-[11px] text-uzhavan-muted">
            {lang === 'ta'
              ? 'இது உங்கள் தொலைபேசியின் அழைப்பு செயலியைத் திறக்கும்.'
              : 'This opens your device phone dialer with the verified number.'}
          </p>

          <div className="flex flex-wrap gap-2">
            <a
              href={sanitizedTel}
              onClick={() => {
                setDialerLaunchedMsg(true);
                if (onDialerConfirmed) onDialerConfirmed();
              }}
              className="btn-primary flex-1 min-h-[44px]"
            >
              <PhoneCall className="h-4 w-4 shrink-0" />
              <span>{lang === 'ta' ? 'இப்போது அழைக்கவும்' : 'Open Dialer & Call'}</span>
            </a>

            <button
              type="button"
              onClick={resetSlider}
              className="btn-secondary min-h-[44px] px-4"
            >
              <RotateCcw className="h-3.5 w-3.5 shrink-0" />
              <span>{lang === 'ta' ? 'ரத்து / மீட்டமை' : 'Cancel / Reset'}</span>
            </button>
          </div>

          {dialerLaunchedMsg && (
            <div className="text-[11px] font-medium text-uzhavan-primary">
              {lang === 'ta'
                ? 'தொலைபேசி அழைப்புத் திரை திறக்கப்பட்டது (அழைப்பை உங்கள் தொலைபேசி மூலம் தொடரவும்).'
                : 'Device dialer requested via tel: link. Complete or cancel the call in your phone app.'}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
