/**
 * UZHAVAN360 Visual Mapping Catalog
 * Maps real-world agricultural crops, farmland views, harvests, market produce,
 * transport, payments, farm resources, and verified TNAU/ICAR symptom references
 * to lightweight local images and short bilingual microcopy.
 */

export const FARMER_NAV_IMAGES = {
  home: {
    image: '/images/crops/paddy.jpg',
    altTa: 'பசுமை நெல் வயல் — முகப்பு',
    altEn: 'Green paddy field — Home',
  },
  farm: {
    image: '/images/nav/farmland.jpg',
    altTa: 'விவசாய நிலம் — என் நிலம்',
    altEn: 'Farmland plots — My Farm',
  },
  voice: {
    image: '/images/nav/voice-farmer.svg',
    altTa: 'தொலைபேசியில் பேசும் விவசாயி — பேசுங்கள்',
    altEn: 'Farmer speaking into phone — Voice Assistant',
  },
  market: {
    image: '/images/nav/market-produce.svg',
    altTa: 'விவசாய சந்தை — சந்தை',
    altEn: 'Produce aggregation market — Market',
  },
  more: {
    image: '/images/logistics/warehouse-truck.jpg',
    altTa: 'கூடுதல் வேளாண் சேவைகள் — மேலும்',
    altEn: 'FPO logistics & services — More',
  },
};

export const FARMER_PRIMARY_TILES = [
  {
    key: 'farm',
    to: '/farmer/farm',
    image: '/images/nav/farmland.jpg',
    titleTa: 'என் நிலம்',
    descTa: 'நிலம் & பாசனம்',
    titleEn: 'My Farm',
    descEn: 'Land & plots',
    alt: 'Farmland plots in Tamil Nadu',
  },
  {
    key: 'crops',
    to: '/farmer/farm#crop-selector',
    image: '/images/crops/paddy.jpg',
    titleTa: 'பயிர்கள்',
    descTa: 'பயிர் தேர்வு',
    titleEn: 'Crops',
    descEn: 'Select & track crops',
    alt: 'Standing paddy crop',
  },
  {
    key: 'harvest',
    to: '/farmer/farm?tab=harvests',
    image: '/images/nav/harvest-paddy.jpg',
    titleTa: 'அறுவடை',
    descTa: 'மகசூல் பதிவு',
    titleEn: 'Harvest',
    descEn: 'Record yields',
    alt: 'Harvested paddy bundles and grain sacks',
  },
  {
    key: 'voice',
    to: '/farmer/voice',
    image: '/images/nav/voice-farmer.svg',
    titleTa: 'பேசுங்கள்',
    descTa: 'குரல் உதவி',
    titleEn: 'Speak Now',
    descEn: 'Voice assistant',
    alt: 'Farmer speaking into smartphone',
  },
  {
    key: 'market',
    to: '/farmer/market',
    image: '/images/nav/market-produce.svg',
    titleTa: 'சந்தை',
    descTa: 'முன்பதிவு & விலை',
    titleEn: 'Market',
    descEn: 'Pre-orders & buyers',
    alt: 'Organized farmers produce market shed',
  },
  {
    key: 'support',
    to: '/farmer/support',
    image: '/images/nav/expert-support.svg',
    titleTa: 'உதவி',
    descTa: 'நிபுணர் ஆலோசனை',
    titleEn: 'Support',
    descEn: 'Expert guidance',
    alt: 'Agronomist helping farmer inspect crop leaf',
  },
  {
    key: 'logistics',
    to: '/farmer/orders',
    image: '/images/resources/tractor.jpg',
    titleTa: 'போக்குவரத்து',
    descTa: 'வாகனம் & அனுப்புதல்',
    titleEn: 'Logistics',
    descEn: 'Tractor & truck dispatch',
    alt: 'Agricultural tractor transporting farm produce',
  },
  {
    key: 'payments',
    to: '/farmer/payments',
    image: '/images/nav/payments-rupee.jpg',
    titleTa: 'பணம்',
    descTa: 'வரவு & நிலுவை',
    titleEn: 'Payments',
    descEn: 'Rupee receipts & dues',
    alt: 'Indian Rupee currency and rural bank passbook',
  },
];

export const CROP_SELECTION_TILES = [
  {
    key: 'paddy',
    cropEn: 'Paddy',
    cropTa: 'நெல்',
    subtitleTa: 'சம்பா, குறுவை',
    subtitleEn: 'Samba & ADT paddy',
    image: '/images/crops/paddy.jpg',
    alt: 'Green paddy field crop',
  },
  {
    key: 'banana',
    cropEn: 'Banana',
    cropTa: 'வாழை',
    subtitleTa: 'பூவன், ரஸ்தாளி',
    subtitleEn: 'Poovan bunches',
    image: '/images/crops/banana.jpg',
    alt: 'Fresh green and ripe banana bunches',
  },
  {
    key: 'coconut',
    cropEn: 'Coconut',
    cropTa: 'தேங்காய்',
    subtitleTa: 'நெட்டை, ஒட்டு',
    subtitleEn: 'Whole farm coconuts',
    image: '/images/crops/coconut.jpg',
    alt: 'Sorted mature coconuts',
  },
  {
    key: 'vegetables',
    cropEn: 'Tomato',
    cropTa: 'காய்கறிகள்',
    subtitleTa: 'தக்காளி, சின்ன வெங்காயம்',
    subtitleEn: 'Tomato & vegetables',
    image: '/images/crops/vegetables.jpg',
    alt: 'Fresh harvested farm vegetables',
  },
  {
    key: 'groundnut',
    cropEn: 'Groundnut',
    cropTa: 'நிலக்கடலை',
    subtitleTa: 'எண்ணெய் வித்து பயிர்',
    subtitleEn: 'Oilseed field crop',
    image: '/images/nav/farmland.jpg',
    alt: 'Irrigated agricultural plot for groundnut cultivation',
  },
  {
    key: 'sugarcane',
    cropEn: 'Harvest Lot',
    cropTa: 'பிற பயிர்',
    subtitleTa: 'தானியம் & பயறு',
    subtitleEn: 'Other field crops',
    image: '/images/nav/harvest-paddy.jpg',
    alt: 'Harvested agricultural sacks and field grain',
  },
];

export const MARKET_CROP_CATEGORIES = [
  {
    key: 'all',
    filterValue: 'all',
    titleTa: 'அனைத்தும்',
    descTa: 'எல்லா பயிர்கள்',
    titleEn: 'All Produce',
    descEn: 'Every FPO harvest lot',
    image: '/images/nav/market-produce.svg',
  },
  {
    key: 'paddy',
    filterValue: 'Paddy',
    titleTa: 'நெல்',
    descTa: 'சம்பா நெல் ரகம்',
    titleEn: 'Paddy',
    descEn: 'Samba & ADT grains',
    image: '/images/crops/paddy.jpg',
    subcategories: ['ADT 45', 'CR 1009'],
  },
  {
    key: 'banana',
    filterValue: 'Banana',
    titleTa: 'வாழை',
    descTa: 'வாழை தார்கள்',
    titleEn: 'Banana',
    descEn: 'Fresh farm bunches',
    image: '/images/crops/banana.jpg',
    subcategories: ['Poovan', 'Karpooravalli'],
  },
  {
    key: 'coconut',
    filterValue: 'Coconut',
    titleTa: 'தேங்காய்',
    descTa: 'முற்றிய காய்கள்',
    titleEn: 'Coconut',
    descEn: 'Sorted whole coconuts',
    image: '/images/crops/coconut.jpg',
    subcategories: ['Tall', 'Hybrid'],
  },
  {
    key: 'vegetables',
    filterValue: 'Tomato',
    titleTa: 'காய்கறிகள்',
    descTa: 'தக்காளி & காய்',
    titleEn: 'Vegetables',
    descEn: 'Tomato & field produce',
    image: '/images/crops/vegetables.jpg',
    subcategories: ['Tomato PKM 1', 'Shallots'],
  },
];

export const FARM_RESOURCE_CATEGORIES = [
  {
    key: 'all',
    category: 'all',
    subcategory: '',
    titleTa: 'அனைத்தும்',
    descTa: 'முழு பட்டியல்',
    titleEn: 'All Resources',
    descEn: 'Tools, inputs & water',
    image: '/images/nav/farmland.jpg',
  },
  {
    key: 'inputs',
    category: 'inputs',
    subcategory: 'seeds',
    titleTa: 'விதை & உரம்',
    descTa: 'விதை, இயற்கை உரம்',
    titleEn: 'Seeds & Fertilizer',
    descEn: 'Certified seeds & manure',
    image: '/images/resources/seeds-fertilizer.jpg',
  },
  {
    key: 'sprayer',
    category: 'machinery',
    subcategory: 'sprayer',
    titleTa: 'தெளிப்பான்',
    descTa: 'பேட்டரி கருவி',
    titleEn: 'Crop Sprayers',
    descEn: 'Battery knapsack unit',
    image: '/images/resources/sprayer.jpg',
  },
  {
    key: 'tractor',
    category: 'machinery',
    subcategory: 'tractor',
    titleTa: 'டிராக்டர்',
    descTa: 'உழவு & சுமை',
    titleEn: 'Tractors & Tools',
    descEn: 'Tillage & shared tractor',
    image: '/images/resources/tractor.jpg',
  },
  {
    key: 'irrigation',
    category: 'irrigation',
    subcategory: 'drip',
    titleTa: 'நீர்ப்பாசனம்',
    descTa: 'சொட்டு நீர்',
    titleEn: 'Irrigation Equipment',
    descEn: 'Drip kits & pumps',
    image: '/images/resources/drip-irrigation.jpg',
  },
];

// Grounded strictly in verified documents from knowledge_base/documents/tnau_icar_verified.json
export const VERIFIED_SYMPTOM_GUIDES = [
  {
    docCode: 'TNAU-PADDY-YELLOW-01',
    crop: 'Paddy',
    titleTa: 'நெல் மஞ்சள் நோய்',
    descTa: 'இலை மஞ்சள் & நீர்',
    titleEn: 'Paddy Leaf Yellowing',
    descEn: 'Nutrient & drainage check',
    sourceOrg: 'TNAU Agritech Portal',
    image: '/images/diseases/paddy-yellowing.jpg',
    voicePrompt: 'என் நெல் பயிர் மஞ்சளா மாறுது',
    verifiedStepsTa: [
      'கீழ் இலைகளில் தொடங்கி மஞ்சள் நிறம் மாறுகிறதா என பார்க்கவும்.',
      'வயலில் தேங்கிய அதிகப்படியான தண்ணீரை வடிக்கவும்.',
      'Leaf Colour Chart அல்லது FPO/KVK பரிசோதனைக்கு பின் உரம் இடவும்.',
    ],
    verifiedStepsEn: [
      'Check if pale uniform yellowing begins on older lower leaves (25–45 days).',
      'Drain excess standing water if poor drainage or root suffocation is present.',
      'Use a Leaf Colour Chart (LCC) or FPO/KVK officer advice before applying nutrients.',
    ],
  },
  {
    docCode: 'TNAU-BANANA-SIGATOKA-04',
    crop: 'Banana',
    titleTa: 'வாழை இலைப்புள்ளி',
    descTa: 'பழுப்பு இலை புள்ளி',
    titleEn: 'Banana Sigatoka Spot',
    descEn: 'Brown leaf spot check',
    sourceOrg: 'TNAU Horticulture',
    image: '/images/diseases/banana-sigatoka.jpg',
    voicePrompt: 'என் வாழை இலையில் பழுப்பு புள்ளிகள் வருகிறது',
    verifiedStepsTa: [
      'மஞ்சள் விளிம்புடன் இலை நரம்பிற்கு இணையாக பழுப்பு புள்ளி உள்ளதா என பார்க்கவும்.',
      'கடுமையாக பாதிக்கப்பட்ட பழைய இலைகளை வெட்டி வயலுக்கு வெளியே அழிக்கவும்.',
      'மழைக்காலத்தில் சரியான வடிகால் மற்றும் காற்றோட்டம் பராமரிக்கவும்.',
    ],
    verifiedStepsEn: [
      'Inspect for pale streaks turning brown/black with yellow halos parallel to veins.',
      'Prune and destroy severely infected older leaves away from the field.',
      'Ensure monsoon drainage and plant spacing before consulting an expert for spray.',
    ],
  },
  {
    docCode: 'TNAU-TOMATO-CURL-05',
    crop: 'Tomato',
    titleTa: 'தக்காளி இலைச்சுருட்டு',
    descTa: 'புள்ளி & வெள்ளை ஈ',
    titleEn: 'Tomato Early Blight & Curl',
    descEn: 'Leaf spots & whitefly IPM',
    sourceOrg: 'TNAU Vegetable Crops',
    image: '/images/diseases/tomato-leaf-curl.jpg',
    voicePrompt: 'என் தக்காளி இலையில் புள்ளியும் சுருட்டும் இருக்கு',
    verifiedStepsTa: [
      'பழைய கீழ் இலைகளில் கரும்பழுப்பு வளைய புள்ளிகள் உள்ளதா என பார்க்கவும்.',
      'வெள்ளை ஈ கண்காணிக்க ஏக்கருக்கு 12 மஞ்சள் ஒட்டும் அட்டை வைக்கவும்.',
      'மாலை நேரத்தில் மேல் தெளிப்பு நீர் பாய்ச்சுவதை தவிர்க்கவும்.',
    ],
    verifiedStepsEn: [
      'Check older lower leaves for concentric dark brown Early Blight spots.',
      'Install yellow sticky traps (12 per acre) to monitor whitefly vectors.',
      'Consult FPO horticulture officer before selecting any spray product.',
    ],
  },
  {
    docCode: 'TNAU-GROUNDNUT-TIKKA-07',
    crop: 'Groundnut',
    titleTa: 'நிலக்கடலை புள்ளி',
    descTa: 'வட்ட பழுப்பு புள்ளி',
    titleEn: 'Groundnut Tikka Spot',
    descEn: 'Circular spot prevention',
    sourceOrg: 'TNAU Oilseeds',
    image: '/images/diseases/groundnut-tikka.jpg',
    voicePrompt: 'நிலக்கடலை இலையில் கருப்பு வட்ட புள்ளி இருக்கு',
    verifiedStepsTa: [
      'இலைகளில் மஞ்சள் வளையத்துடன் வட்ட கரும்புள்ளி உள்ளதா என பார்க்கவும்.',
      'தானிய பயிர்களுடன் பயிர் சுழற்சி மற்றும் நல்ல வடிகால் கடைபிடிக்கவும்.',
      'மருந்து தெளிப்பதற்கு முன் FPO வேளாண் அலுவலரிடம் உறுதிப்படுத்தவும்.',
    ],
    verifiedStepsEn: [
      'Look for circular dark brown spots surrounded by yellow halos on foliage.',
      'Maintain good field drainage and crop rotation with cereals.',
      'Confirm severity with FPO agronomist before any fungicide intervention.',
    ],
  },
];

export const CROP_STAGE_OPTIONS = [
  { key: 'Sowing', labelTa: 'விதைப்பு', descTa: 'விதை & நாற்று', labelEn: 'Sowing', descEn: 'Seed & nursery' },
  { key: 'Tillering / Vegetative', labelTa: 'வளர்ச்சி', descTa: 'தழை வளர்ச்சி', labelEn: 'Vegetative', descEn: 'Tillering & canopy' },
  { key: 'Flowering', labelTa: 'பூக்கும் நிலை', descTa: 'பூ & கதிர்', labelEn: 'Flowering', descEn: 'Buds & panicles' },
  { key: 'Harvest Ready', labelTa: 'அறுவடை', descTa: 'அறுவடை தயார்', labelEn: 'Harvest Ready', descEn: 'Mature & harvest' },
];

/**
 * Returns a clean healthy crop photo for harvest lots & active crop cards.
 * Never returns a disease symptom photograph for healthy produce.
 */
export function resolveCropImage(cropName = '') {
  const lower = cropName.toLowerCase();
  if (lower.includes('paddy') || lower.includes('rice') || lower.includes('நெல்')) return '/images/crops/paddy.jpg';
  if (lower.includes('banana') || lower.includes('வாழை')) return '/images/crops/banana.jpg';
  if (lower.includes('coconut') || lower.includes('தேங்காய்')) return '/images/crops/coconut.jpg';
  if (lower.includes('tomato') || lower.includes('vegetable') || lower.includes('onion') || lower.includes('தக்காளி')) {
    return '/images/crops/vegetables.jpg';
  }
  if (lower.includes('groundnut') || lower.includes('நிலக்கடலை')) return '/images/nav/farmland.jpg';
  return '/images/crops/paddy.jpg';
}

export function resolveResourceImage(category = '', subcategory = '') {
  const sub = subcategory.toLowerCase();
  if (sub.includes('sprayer')) return '/images/resources/sprayer.jpg';
  if (sub.includes('tractor') || sub.includes('tiller')) return '/images/resources/tractor.jpg';
  if (category === 'irrigation' || sub.includes('drip') || sub.includes('pump')) {
    return '/images/resources/drip-irrigation.jpg';
  }
  return '/images/resources/seeds-fertilizer.jpg';
}
