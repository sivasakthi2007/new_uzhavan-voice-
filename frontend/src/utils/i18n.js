export const TEXTS = {
  ta: {
    brand: 'UZHAVAN360',
    brandTa: 'உழவன்360',
    tagline: 'விவசாயிகளுக்கு எளிமையானது. FPO-களுக்குத் தொழில்முறையானது. வேளாண்மைக்காக இணைந்தது.',
    navFarmer: {
      home: 'முகப்பு',
      farm: 'என் நிலம்',
      voice: 'பேசுங்கள்',
      market: 'சந்தை',
      more: 'மேலும்',
    },
    navFpo: {
      overview: 'மேற்பார்வை',
      farmers: 'விவசாயிகள் & பண்ணை',
      cases: 'உதவி & நிபுணர்கள்',
      communications: 'தொடர்பு & IVR மையம்',
      aggregation: 'பயிர் திரட்டல்',
      buyers: 'சந்தை & வாங்குபவர்',
      orders: 'ஆர்டர் & போக்குவரத்து',
      payments: 'பணம் செலுத்தல்',
      settings: 'அமைப்புகள்',
    },
    logout: 'வெளியேறு',
  },
  en: {
    brand: 'UZHAVAN360',
    brandTa: 'உழவன்360',
    tagline: 'Simple for Farmers. Professional for FPOs. Connected for Agriculture.',
    navFarmer: {
      home: 'Home',
      farm: 'My Farm',
      voice: 'Vivasayi Kural',
      market: 'Market',
      more: 'More',
    },
    navFpo: {
      overview: 'Overview',
      farmers: 'Farmers & Farms',
      cases: 'Support & Experts',
      communications: 'IVR & Call Desk',
      aggregation: 'Crop Aggregation',
      buyers: 'Market & Buyers',
      orders: 'Orders & Logistics',
      payments: 'Payments',
      settings: 'Settings',
    },
    logout: 'Logout',
  },
};

export function t(lang, path) {
  const parts = path.split('.');
  let cur = TEXTS[lang] || TEXTS.ta;
  for (const p of parts) {
    if (cur && Object.prototype.hasOwnProperty.call(cur, p)) {
      cur = cur[p];
    } else {
      return path;
    }
  }
  return cur;
}
