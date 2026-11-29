import React from 'react';

export default function BrandLogo({ size = 30 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none" aria-hidden="true" className="shrink-0">
      <circle
        cx="18"
        cy="18"
        r="16"
        stroke="#176B45"
        strokeWidth="2"
        strokeDasharray="76 16"
        strokeLinecap="round"
      />
      <path
        d="M18 8C13.5 11.5 12 16 14.5 21C16.5 19.5 18 17 18 14C18 17 19.5 19.5 21.5 21C24 16 22.5 11.5 18 8Z"
        fill="#4FA66A"
      />
      <path d="M10 24.5C13 23.2 23 23.2 26 24.5" stroke="#176B45" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M12.5 28C15 27 21 27 23.5 28" stroke="#E7B84B" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}
