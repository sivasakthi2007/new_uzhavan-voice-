import React from 'react';
import { Check } from 'lucide-react';

/**
 * Clean, no-overlap clickable visual tile representing a real crop, input, equipment, or navigation action.
 * Maintains uniform 4:3 photograph proportions above readable short Tamil labels without clipping vowel marks.
 */
export default function VisualCategoryTile({
  image,
  alt,
  title,
  subtitle,
  badge,
  selected = false,
  onClick,
  fallbackIcon: FallbackIcon = null,
}) {
  const Wrapper = onClick ? 'button' : 'div';
  return (
    <Wrapper
      type={onClick ? 'button' : undefined}
      onClick={onClick}
      aria-pressed={onClick ? selected : undefined}
      className={`group flex flex-col overflow-hidden rounded-xl border text-left transition-colors min-h-[48px] w-full ${
        selected
          ? 'border-uzhavan-primary bg-uzhavan-primary-container ring-2 ring-uzhavan-primary/50'
          : 'border-uzhavan-border bg-white hover:border-uzhavan-primary'
      }`}
    >
      <div className="aspect-[4/3] w-full bg-uzhavan-surface-low overflow-hidden flex items-center justify-center border-b border-uzhavan-border shrink-0">
        {image ? (
          <img
            src={image}
            alt={alt || title}
            loading="lazy"
            className="h-full w-full object-cover group-hover:scale-[1.03] transition-transform duration-200"
          />
        ) : FallbackIcon ? (
          <FallbackIcon className="h-8 w-8 text-uzhavan-primary" />
        ) : (
          <div className="h-8 w-8 rounded-full bg-uzhavan-primary-container text-uzhavan-primary flex items-center justify-center text-xs font-bold">
            360
          </div>
        )}
      </div>

      <div className="p-2.5 sm:p-3 flex-1 flex flex-col justify-between gap-1 min-w-0 w-full">
        <div className="flex items-start justify-between gap-1.5 min-w-0">
          <div className="min-w-0 flex-1">
            <div className="text-sm font-semibold text-uzhavan-text leading-snug break-words">{title}</div>
            {subtitle && (
              <div className="text-xs text-uzhavan-muted-strong leading-snug break-words mt-0.5">{subtitle}</div>
            )}
          </div>
          {selected && (
            <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-uzhavan-primary text-white mt-0.5">
              <Check className="h-3 w-3" />
            </span>
          )}
        </div>
        {badge && (
          <div className="pt-0.5">
            <span className="inline-block rounded-md bg-uzhavan-surface-low px-2 py-0.5 text-[11px] font-medium text-uzhavan-primary">
              {badge}
            </span>
          </div>
        )}
      </div>
    </Wrapper>
  );
}
