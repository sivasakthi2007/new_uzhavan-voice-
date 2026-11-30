import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { MapPin, Sprout, CalendarClock, Navigation, Eye, X, RefreshCw, Shield } from 'lucide-react';
import { api } from '../../services/api';

export default function NearbyCropsSection({ lang = 'en', farmer = null }) {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [coords, setCoords] = useState(null);
  const [locNotice, setLocNotice] = useState('');
  const [selectedCropFilter, setSelectedCropFilter] = useState('');
  const [viewAll, setViewAll] = useState(false);
  const [activeDetail, setActiveDetail] = useState(null);

  const loadNearby = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = { limit: viewAll ? 24 : 6, offset: 0 };
      if (coords) {
        params.lat = coords.lat;
        params.lng = coords.lng;
      } else if (farmer?.district) {
        params.district = farmer.district;
        if (farmer?.village) params.village = farmer.village;
      }
      if (selectedCropFilter) params.crop_name = selectedCropFilter;

      const res = await api.getNearbyCrops(params);
      setItems(res?.items || []);
      setTotal(res?.total || 0);
    } catch (err) {
      setError(err?.message || 'Unable to load nearby crops.');
    } finally {
      setLoading(false);
    }
  }, [coords, farmer?.district, farmer?.village, selectedCropFilter, viewAll]);

  useEffect(() => {
    loadNearby();
  }, [loadNearby]);

  const cropCategories = useMemo(() => {
    const names = Array.from(new Set(items.map((i) => i.crop_name).filter(Boolean)));
    return names.slice(0, 6);
  }, [items]);

  const handleRequestLocation = () => {
    setLocNotice('');
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setLocNotice(
        lang === 'ta'
          ? 'உங்கள் உலாவியில் இருப்பிட வசதி இல்லை. கிராமம்/மாவட்ட அடிப்படையில் காட்டப்படுகிறது.'
          : 'Browser location is unavailable. Showing crops by your village/district.'
      );
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          lat: Number(pos.coords.latitude.toFixed(3)),
          lng: Number(pos.coords.longitude.toFixed(3)),
        });
        setLocNotice(
          lang === 'ta'
            ? 'தோராய தூரத்தைக் கணக்கிட மட்டுமே உங்கள் இருப்பிடம் பயன்படுத்தப்படுகிறது.'
            : 'Using approximate location only to calculate distance to opted-in farms.'
        );
      },
      () => {
        setCoords(null);
        setLocNotice(
          lang === 'ta'
            ? 'இருப்பிட அனுமதி மறுக்கப்பட்டது. உங்கள் கிராமம்/மாவட்ட பயிர்கள் காட்டப்படுகின்றன.'
            : 'Location permission denied. Browsing nearby crops by your village and district.'
        );
      },
      { enableHighAccuracy: false, timeout: 6000, maximumAge: 300000 }
    );
  };

  return (
    <section className="space-y-3" aria-labelledby="nearby-crops-heading">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 id="nearby-crops-heading" className="text-sm font-semibold text-uzhavan-text flex items-center gap-1.5">
            <Sprout className="h-4 w-4 text-uzhavan-primary shrink-0" />
            <span>{lang === 'ta' ? 'அருகிலுள்ள பயிர்கள் (Nearby Crops)' : 'Nearby Crops'}</span>
          </h2>
          <p className="text-xs text-uzhavan-muted-strong">
            Discover what farmers around you are growing.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleRequestLocation}
            title="Optional: calculate approximate distance without storing your exact coordinates"
            className="inline-flex items-center gap-1 rounded-full border border-uzhavan-border bg-white px-2.5 py-1.5 text-xs font-medium text-uzhavan-primary hover:bg-uzhavan-primary-container min-h-[34px]"
          >
            <Navigation className="h-3.5 w-3.5 shrink-0" />
            <span>{coords ? (lang === 'ta' ? 'இருப்பிடம் இணைந்தது' : 'Location Active') : (lang === 'ta' ? 'தூரம் காட்டு' : 'Use Location')}</span>
          </button>
          {total > 6 && (
            <button
              type="button"
              onClick={() => setViewAll((v) => !v)}
              className="text-xs font-semibold text-uzhavan-primary hover:underline px-1"
            >
              {viewAll ? (lang === 'ta' ? 'சுருக்கமாக' : 'Show Less') : (lang === 'ta' ? 'அனைத்தையும் பார்' : 'View All')}
            </button>
          )}
        </div>
      </div>

      {locNotice && (
        <div className="rounded-lg border border-uzhavan-border bg-uzhavan-surface-low px-3 py-2 text-xs text-uzhavan-muted-strong flex items-center justify-between gap-2">
          <span>{locNotice}</span>
          <Link to="/farmer/profile" className="text-uzhavan-primary font-semibold shrink-0 hover:underline">
            {lang === 'ta' ? 'பகிர்வு அமைப்புகள்' : 'Sharing Settings'}
          </Link>
        </div>
      )}

      {cropCategories.length > 1 && (
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedCropFilter('')}
            className={`rounded-full px-3 py-1 text-xs font-medium border ${
              !selectedCropFilter
                ? 'bg-uzhavan-primary text-white border-uzhavan-primary'
                : 'bg-white text-uzhavan-text border-uzhavan-border'
            }`}
          >
            All
          </button>
          {cropCategories.map((crop) => (
            <button
              key={crop}
              type="button"
              onClick={() => setSelectedCropFilter(crop === selectedCropFilter ? '' : crop)}
              className={`rounded-full px-3 py-1 text-xs font-medium border ${
                selectedCropFilter === crop
                  ? 'bg-uzhavan-primary text-white border-uzhavan-primary'
                  : 'bg-white text-uzhavan-text border-uzhavan-border'
              }`}
            >
              {crop}
            </button>
          ))}
        </div>
      )}

      {loading && (
        <div className="flex sm:grid sm:grid-cols-2 lg:grid-cols-3 gap-3 overflow-x-auto pb-1">
          {[1, 2, 3].map((idx) => (
            <div
              key={idx}
              data-testid="nearby-crop-skeleton"
              className="min-w-[240px] sm:min-w-0 rounded-xl border border-uzhavan-border bg-white p-4 space-y-2.5 animate-pulse"
            >
              <div className="h-4 w-28 rounded bg-uzhavan-surface-low" />
              <div className="h-3 w-20 rounded bg-uzhavan-surface-low" />
              <div className="h-3 w-36 rounded bg-uzhavan-surface-low" />
            </div>
          ))}
        </div>
      )}

      {!loading && error && (
        <div className="rounded-xl border border-uzhavan-border bg-uzhavan-danger-soft p-4 flex items-center justify-between gap-3">
          <span className="text-xs text-uzhavan-danger-text">{error}</span>
          <button type="button" onClick={loadNearby} className="btn-secondary text-xs py-1.5 min-h-[34px]">
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Retry</span>
          </button>
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <div className="rounded-xl border border-dashed border-uzhavan-border bg-white p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-0.5">
            <p className="text-sm font-medium text-uzhavan-text">
              {lang === 'ta' ? 'அருகிலுள்ள பகிரப்பட்ட பயிர்கள் இன்னும் இல்லை' : 'No shared nearby crops yet'}
            </p>
            <p className="text-xs text-uzhavan-muted-strong">
              {lang === 'ta'
                ? 'விவசாயிகள் சுயவிவரத்தில் பகிர்வை இயக்கும்போது இங்கே பயிர்கள் தோன்றும்.'
                : 'Only opted-in farmers appear here. You can manage your sharing preference in Profile.'}
            </p>
          </div>
          <Link to="/farmer/profile" className="btn-secondary text-xs py-1.5 min-h-[36px]">
            <Shield className="h-3.5 w-3.5 text-uzhavan-primary" />
            <span>{lang === 'ta' ? 'பகிர்வு கட்டுப்பாடு' : 'Sharing Opt-In'}</span>
          </Link>
        </div>
      )}

      {!loading && !error && items.length > 0 && (
        <div className="flex sm:grid sm:grid-cols-2 lg:grid-cols-3 gap-3 overflow-x-auto snap-x pb-1">
          {items.map((item) => (
            <article
              key={item.crop_id}
              className="min-w-[250px] sm:min-w-0 snap-start rounded-xl border border-uzhavan-border bg-white p-4 flex flex-col justify-between gap-3"
            >
              <div className="space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="text-sm font-semibold text-uzhavan-text truncate">
                      {lang === 'ta' && item.crop_name_ta ? `${item.crop_name_ta} (${item.crop_name})` : item.crop_name}
                    </h3>
                    {item.variety && (
                      <p className="text-xs text-uzhavan-muted-strong truncate">{item.variety}</p>
                    )}
                  </div>
                  {item.crop_stage && (
                    <span className="shrink-0 rounded-full bg-uzhavan-primary-container px-2.5 py-0.5 text-[11px] font-semibold text-uzhavan-primary">
                      {item.crop_stage}
                    </span>
                  )}
                </div>

                <div className="text-xs text-uzhavan-muted-strong flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />
                  <span className="truncate">
                    {item.locality}
                    {item.district ? `, ${item.district}` : ''}
                    {item.distance_km !== null && item.distance_km !== undefined ? ` • ~${item.distance_km} km` : ''}
                  </span>
                </div>

                {item.expected_harvest_date && (
                  <div className="text-xs text-uzhavan-muted-strong flex items-center gap-1.5">
                    <CalendarClock className="h-3.5 w-3.5 text-uzhavan-primary shrink-0" />
                    <span>Harvest: {item.expected_harvest_date}</span>
                  </div>
                )}

                {item.approximate_area_acres !== null && item.approximate_area_acres !== undefined && (
                  <p className="text-xs text-uzhavan-muted">
                    Approx. area: ~{item.approximate_area_acres} acres
                  </p>
                )}
              </div>

              <button
                type="button"
                onClick={() => setActiveDetail(item)}
                className="btn-secondary w-full text-xs py-1.5 min-h-[36px]"
              >
                <Eye className="h-3.5 w-3.5" />
                <span>{lang === 'ta' ? 'விவரம் காண்க' : 'View Details'}</span>
              </button>
            </article>
          ))}
        </div>
      )}

      {activeDetail && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Nearby Crop Details"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
        >
          <div className="w-full max-w-md rounded-2xl border border-uzhavan-border bg-white p-5 space-y-4 shadow-lg">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-uzhavan-text">
                  {activeDetail.crop_name}
                  {activeDetail.variety ? ` — ${activeDetail.variety}` : ''}
                </h3>
                <p className="text-xs text-uzhavan-muted-strong">
                  Shared by {activeDetail.farmer_display_name}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setActiveDetail(null)}
                aria-label="Close details"
                className="rounded-lg p-1 text-uzhavan-muted hover:bg-uzhavan-surface-low"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <dl className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <dt className="text-uzhavan-muted">Cultivation Stage</dt>
                <dd className="font-semibold text-uzhavan-text">{activeDetail.crop_stage || 'Active'}</dd>
              </div>
              <div>
                <dt className="text-uzhavan-muted">Expected Harvest</dt>
                <dd className="font-semibold text-uzhavan-text">{activeDetail.expected_harvest_date || 'Not specified'}</dd>
              </div>
              <div>
                <dt className="text-uzhavan-muted">Approximate Location</dt>
                <dd className="font-semibold text-uzhavan-text">
                  {activeDetail.locality}
                  {activeDetail.district ? `, ${activeDetail.district}` : ''}
                </dd>
              </div>
              {activeDetail.distance_km !== null && activeDetail.distance_km !== undefined && (
                <div>
                  <dt className="text-uzhavan-muted">Approximate Distance</dt>
                  <dd className="font-semibold text-uzhavan-text">~{activeDetail.distance_km} km</dd>
                </div>
              )}
              {activeDetail.approximate_area_acres !== null && activeDetail.approximate_area_acres !== undefined && (
                <div>
                  <dt className="text-uzhavan-muted">Approximate Area</dt>
                  <dd className="font-semibold text-uzhavan-text">~{activeDetail.approximate_area_acres} acres</dd>
                </div>
              )}
            </dl>

            <p className="text-[11px] text-uzhavan-muted">
              Only farmer-approved public cultivation details are shown. Private contact and exact farm coordinates are never shared.
            </p>
          </div>
        </div>
      )}
    </section>
  );
}
