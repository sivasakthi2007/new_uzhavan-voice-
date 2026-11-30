const RAW_API_BASE = (import.meta.env.VITE_API_BASE_URL || '').trim();
const API_BASE = RAW_API_BASE || '/api';

const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '::1', '']);

export const BACKEND_UNAVAILABLE_MESSAGE =
  'Authentication is temporarily unavailable because the backend is not connected.';

export function isBackendDisconnectedInDeploy() {
  if (RAW_API_BASE) return false;
  if (!import.meta.env.PROD) return false;
  if (typeof window === 'undefined') return false;
  return !LOCAL_HOSTS.has(window.location.hostname);
}

const TOKEN_KEY = 'uzhavan360_session_token';

export function getAuthToken() {
  return sessionStorage.getItem(TOKEN_KEY) || '';
}

export function setAuthToken(token) {
  if (token) {
    sessionStorage.setItem(TOKEN_KEY, token);
  } else {
    sessionStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, options = {}) {
  if (isBackendDisconnectedInDeploy()) {
    const error = new Error(BACKEND_UNAVAILABLE_MESSAGE);
    error.status = 503;
    error.code = 'BACKEND_NOT_CONNECTED';
    throw error;
  }

  const token = getAuthToken();
  const headers = {
    ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    let errorCode = null;
    try {
      const errData = await res.json();
      if (errData.detail && typeof errData.detail === 'object') {
        detail = errData.detail.message || detail;
        errorCode = errData.detail.error_code || null;
      } else {
        detail = errData.detail || errData.message || detail;
      }
    } catch {
      // keep status text
    }
    const error = new Error(
      res.status === 405 && !RAW_API_BASE ? BACKEND_UNAVAILABLE_MESSAGE : detail
    );
    error.status = res.status;
    error.code = errorCode;
    throw error;
  }

  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  health: () => request('/health'),
  getDemoAccounts: () => request('/auth/demo-accounts'),
  demoLogin: (role, farmerId = null) =>
    request('/auth/demo-login', {
      method: 'POST',
      body: JSON.stringify({ role, farmer_id: farmerId }),
    }),
  register: (payload) =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  login: (identifier, password) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username: identifier, email: identifier, password }),
    }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  me: () => request('/auth/me'),

  // Farmers, Farms, Crops
  listFarmers: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/farmers${qs ? `?${qs}` : ''}`);
  },
  createFarmer: (payload) => request('/farmers', { method: 'POST', body: JSON.stringify(payload) }),
  getFarmer: (id) => request(`/farmers/${id}`),
  updateFarmer: (id, payload) => request(`/farmers/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  listFarms: (farmerId) => request(`/farms${farmerId ? `?farmer_id=${farmerId}` : ''}`),
  createFarm: (payload) => request('/farms', { method: 'POST', body: JSON.stringify(payload) }),
  updateFarm: (id, payload) => request(`/farms/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  listCrops: (farmerId) => request(`/crops${farmerId ? `?farmer_id=${farmerId}` : ''}`),
  createCrop: (payload) => request('/crops', { method: 'POST', body: JSON.stringify(payload) }),
  updateCrop: (id, payload) => request(`/crops/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  listFarmResources: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v && v !== 'all')).toString();
    return request(`/farm-resources${qs ? `?${qs}` : ''}`);
  },
  createFarmResource: (payload) =>
    request('/farm-resources', { method: 'POST', body: JSON.stringify(payload) }),
  updateFarmResource: (id, payload) =>
    request(`/farm-resources/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  listHarvestRecords: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/harvest-records${qs ? `?${qs}` : ''}`);
  },
  createHarvestRecord: (payload) =>
    request('/harvest-records', { method: 'POST', body: JSON.stringify(payload) }),

  // NLP, Conversation & Memory
  sendConversationTurn: (payload) =>
    request('/nlp/conversation', { method: 'POST', body: JSON.stringify(payload) }),
  getConversation: (id) => request(`/conversations/${id}`),
  getFarmerMemory: (farmerId) => request(`/memory/${farmerId}`),
  saveMemoryNote: (payload) => request('/memory/save', { method: 'POST', body: JSON.stringify(payload) }),

  // Knowledge
  searchKnowledge: (payload) => request('/knowledge/search', { method: 'POST', body: JSON.stringify(payload) }),
  listKnowledgeDocs: (crop) => request(`/knowledge/documents${crop ? `?crop=${encodeURIComponent(crop)}` : ''}`),
  reindexKnowledge: () => request('/knowledge/reindex', { method: 'POST' }),

  // Support Cases & Experts
  listCases: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v && v !== 'All')).toString();
    return request(`/cases${qs ? `?${qs}` : ''}`);
  },
  createCase: (payload) => request('/cases', { method: 'POST', body: JSON.stringify(payload) }),
  getCase: (id) => request(`/cases/${id}`),
  updateCase: (id, payload) => request(`/cases/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  addCaseUpdate: (id, payload) => request(`/cases/${id}/updates`, { method: 'POST', body: JSON.stringify(payload) }),
  assignExpert: (id, payload) => request(`/cases/${id}/assign`, { method: 'POST', body: JSON.stringify(payload) }),

  listExperts: () => request('/experts'),
  createExpert: (payload) => request('/experts', { method: 'POST', body: JSON.stringify(payload) }),
  updateExpert: (id, payload) => request(`/experts/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  // Ecosystem: Aggregation, Buyers, Orders, Payments
  getFpoOverview: () => request('/dashboard/overview'),
  listAggregations: () => request('/aggregation'),
  createAggregation: (payload) => request('/aggregation', { method: 'POST', body: JSON.stringify(payload) }),
  updateAggregation: (id, payload) => request(`/aggregation/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  pledgeProduce: (groupId, committedQuantityKg, cropId = null, harvestDate = null) => {
    const qs = new URLSearchParams({
      committed_quantity_kg: String(committedQuantityKg),
      ...(cropId ? { crop_id: String(cropId) } : {}),
      ...(harvestDate ? { harvest_date: harvestDate } : {}),
    }).toString();
    return request(`/aggregation/${groupId}/pledge?${qs}`, { method: 'POST' });
  },
  getAggregationReconciliation: (groupId) => request(`/aggregation/${groupId}/reconciliation`),
  verifyAggregationItem: (itemId, payload) =>
    request(`/aggregation-items/${itemId}/verify`, { method: 'PUT', body: JSON.stringify(payload) }),
  allocateAggregationOrder: (groupId, payload) =>
    request(`/aggregation/${groupId}/allocate`, { method: 'POST', body: JSON.stringify(payload) }),

  listBuyers: () => request('/buyers'),
  createBuyer: (payload) => request('/buyers', { method: 'POST', body: JSON.stringify(payload) }),
  listBuyerRequirements: () => request('/buyer-requirements'),
  createBuyerRequirement: (payload) =>
    request('/buyer-requirements', { method: 'POST', body: JSON.stringify(payload) }),

  // P0-A: Harvest Listings & Pre-Order Lifecycle
  listHarvestListings: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v && v !== 'all')).toString();
    return request(`/harvest-listings${qs ? `?${qs}` : ''}`);
  },
  createHarvestListing: (payload) =>
    request('/harvest-listings', { method: 'POST', body: JSON.stringify(payload) }),
  listPreOrders: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/pre-orders${qs ? `?${qs}` : ''}`);
  },
  createPreOrder: (payload) =>
    request('/pre-orders', { method: 'POST', body: JSON.stringify(payload) }),
  submitCounterOffer: (bookingId, payload) =>
    request(`/pre-orders/${bookingId}/offers`, { method: 'POST', body: JSON.stringify(payload) }),
  confirmPreOrder: (bookingId, payload = {}) =>
    request(`/pre-orders/${bookingId}/confirm`, { method: 'POST', body: JSON.stringify(payload) }),
  cancelPreOrder: (bookingId, payload = {}) =>
    request(`/pre-orders/${bookingId}/cancel`, { method: 'POST', body: JSON.stringify(payload) }),
  convertPreOrderToOrder: (bookingId) =>
    request(`/pre-orders/${bookingId}/convert-to-order`, { method: 'POST' }),

  listOrders: () => request('/orders'),
  createOrder: (payload) => request('/orders', { method: 'POST', body: JSON.stringify(payload) }),
  updateOrder: (id, payload) => request(`/orders/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  getOrderNetReturn: (orderId) => request(`/orders/${orderId}/net-return`),
  saveOrderNetReturn: (orderId, payload) =>
    request(`/orders/${orderId}/net-return`, { method: 'PUT', body: JSON.stringify(payload) }),
  previewNetReturn: (payload) =>
    request('/net-return/preview', { method: 'POST', body: JSON.stringify(payload) }),

  listPayments: () => request('/payments'),
  updatePayment: (id, payload) => request(`/payments/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  getPaymentStatement: (paymentId) => request(`/payments/${paymentId}/statement`),
  allocateFarmerSettlements: (paymentId, payload) =>
    request(`/payments/${paymentId}/farmer-settlements`, { method: 'PUT', body: JSON.stringify(payload) }),
  recordPaymentTransaction: (paymentId, payload) =>
    request(`/payments/${paymentId}/transactions`, { method: 'POST', body: JSON.stringify(payload) }),
  createPaymentReminder: (paymentId, payload) =>
    request(`/payments/${paymentId}/reminders`, { method: 'POST', body: JSON.stringify(payload) }),

  // P0-E: Transporter Operations
  listTransporters: () => request('/transporters'),
  registerTransporter: (payload) =>
    request('/transporters', { method: 'POST', body: JSON.stringify(payload) }),
  verifyTransporter: (id, statusVal) =>
    request(`/transporters/${id}/verify`, { method: 'PUT', body: JSON.stringify({ verification_status: statusVal }) }),
  listVehicles: (transporterId) => request(`/vehicles${transporterId ? `?transporter_id=${transporterId}` : ''}`),
  addVehicle: (payload) => request('/vehicles', { method: 'POST', body: JSON.stringify(payload) }),
  listTransportJobs: () => request('/transport-jobs'),
  createTransportJob: (payload) =>
    request('/transport-jobs', { method: 'POST', body: JSON.stringify(payload) }),
  assignTransportVehicle: (jobId, payload) =>
    request(`/transport-jobs/${jobId}/assign`, { method: 'PUT', body: JSON.stringify(payload) }),
  updateTransportJobStatus: (jobId, payload) =>
    request(`/transport-jobs/${jobId}/status`, { method: 'PUT', body: JSON.stringify(payload) }),

  // P0-F: Buyer-Side Portal
  registerBuyer: (payload) =>
    request('/buyers/register', { method: 'POST', body: JSON.stringify(payload) }),
  getBuyerProfile: () => request('/buyer/profile'),
  verifyBuyer: (buyerId, statusVal) =>
    request(`/buyers/${buyerId}/verify`, { method: 'PUT', body: JSON.stringify({ verified_status: statusVal }) }),
  listMyBuyerRequirements: () => request('/buyer/requirements'),
  createMyBuyerRequirement: (payload) =>
    request('/buyer/requirements', { method: 'POST', body: JSON.stringify(payload) }),

  // P1: Explainable Matching, Farmer-Buyer Communication & Crop Income/Expense Ledger
  listExplainableMatches: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/matching/explainable${qs ? `?${qs}` : ''}`);
  },
  listTradeMessages: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/trade-messages${qs ? `?${qs}` : ''}`);
  },
  sendTradeMessage: (payload) =>
    request('/trade-messages', { method: 'POST', body: JSON.stringify(payload) }),
  getCropLedger: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/crop-ledger${qs ? `?${qs}` : ''}`);
  },
  addCropLedgerEntry: (payload) =>
    request('/crop-ledger', { method: 'POST', body: JSON.stringify(payload) }),

  getSettingsStatus: () => request('/settings/status'),

  // Verified FPO Officer & Local Support Network Contacts (Swipe-to-Call)
  getSupportContacts: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')).toString();
    return request(`/support-contacts${qs ? `?${qs}` : ''}`);
  },
  createLocalSupportContact: (payload) =>
    request('/local-support-contacts', { method: 'POST', body: JSON.stringify(payload) }),
  verifyLocalSupportContact: (id, statusVal) =>
    request(`/local-support-contacts/${id}/verify`, {
      method: 'PUT',
      body: JSON.stringify({ verification_status: statusVal }),
    }),
  logCallIntent: (payload) =>
    request('/support-contacts/call-intent', { method: 'POST', body: JSON.stringify(payload) }),

  // Voice
  getVoiceCapabilities: () => request('/voice/capabilities'),
  transcribeAudio: (formData) => request('/voice/transcribe', { method: 'POST', body: formData }),
  synthesizeSpeech: (text, language = 'ta') => {
    const fd = new FormData();
    fd.append('text', text);
    fd.append('language', language);
    return request('/voice/synthesize', { method: 'POST', body: fd });
  },

  // Unified Voice IVR & Inclusive Multi-Channel Support
  getTelephonyConfig: () => request('/telephony/config'),
  getDemoIvrCallers: () => request('/ivr/callers/demo-list'),
  lookupIvrCaller: (phone) =>
    request('/ivr/lookup-caller', { method: 'POST', body: JSON.stringify({ phone }) }),
  setIvrPin: (pin) =>
    request('/ivr/pin/set', { method: 'POST', body: JSON.stringify({ pin }) }),
  verifyIvrPin: (payload) =>
    request('/ivr/pin/verify', { method: 'POST', body: JSON.stringify(payload) }),
  startIvrCall: (payload) =>
    request('/ivr/call/start', { method: 'POST', body: JSON.stringify(payload) }),
  sendIvrInput: (payload) =>
    request('/ivr/call/input', { method: 'POST', body: JSON.stringify(payload) }),
  endIvrCall: (payload) =>
    request('/ivr/call/end', { method: 'POST', body: JSON.stringify(payload) }),
  listIvrSessions: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/ivr/sessions${qs ? `?${qs}` : ''}`);
  },
  getIvrSession: (sessionCode) => request(`/ivr/sessions/${sessionCode}`),

  triggerMissedCall: (payload) =>
    request('/telephony/webhooks/missed-call', { method: 'POST', body: JSON.stringify(payload) }),
  listCallbacks: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/callbacks${qs ? `?${qs}` : ''}`);
  },
  createCallbackRequest: (payload) =>
    request('/callbacks', { method: 'POST', body: JSON.stringify(payload) }),
  assignCallback: (id, payload) =>
    request(`/callbacks/${id}/assign`, { method: 'PUT', body: JSON.stringify(payload) }),
  updateCallbackStatus: (id, payload) =>
    request(`/callbacks/${id}/status`, { method: 'PUT', body: JSON.stringify(payload) }),
  logCallbackAttempt: (id, payload) =>
    request(`/callbacks/${id}/attempts`, { method: 'POST', body: JSON.stringify(payload) }),

  listSmsLogs: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/sms/logs${qs ? `?${qs}` : ''}`);
  },
  sendSms: (payload) =>
    request('/sms/send', { method: 'POST', body: JSON.stringify(payload) }),
  getFpoCommunicationsSummary: () => request('/fpo/communications/summary'),

  // Global JARVIS Unified AI Voice Intelligence
  jarvisTurn: (payload, fetchOptions = {}) =>
    request('/jarvis/turn', { method: 'POST', body: JSON.stringify(payload), ...fetchOptions }),
  getJarvisSession: (sessionId) =>
    request(`/jarvis/session${sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : ''}`),
  resetJarvisSession: (sessionId) =>
    request(`/jarvis/session${sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : ''}`, {
      method: 'DELETE',
    }),
  getJarvisTools: () => request('/jarvis/tools'),
  getJarvisVocabulary: () => request('/jarvis/vocabulary'),

  // Supabase Auth & Schema Status
  getSupabaseConfig: () => request('/auth/supabase/config'),
  getSupabaseStatus: () => request('/supabase/status'),
  exchangeSupabaseSession: (accessToken, preferredLanguage = 'ta') =>
    request('/auth/supabase/exchange', {
      method: 'POST',
      body: JSON.stringify({ access_token: accessToken, preferred_language: preferredLanguage }),
    }),
  claimSupabaseAccount: (accessToken, username, password) =>
    request('/auth/supabase/claim', {
      method: 'POST',
      body: JSON.stringify({ access_token: accessToken, username, password }),
    }),

  // Nearby Crops (Opt-In Cultivation Discovery)
  getNearbyCrops: (params = {}) => {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') q.set(k, String(v));
    });
    return request(`/nearby-crops${q.toString() ? `?${q.toString()}` : ''}`);
  },
  getNearbyCropDetail: (cropId, params = {}) => {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') q.set(k, String(v));
    });
    return request(`/nearby-crops/${cropId}${q.toString() ? `?${q.toString()}` : ''}`);
  },
  getFarmerNearbySharing: (farmerId) => request(`/farmers/${farmerId}/nearby-sharing`),
  updateFarmerNearbySharing: (farmerId, payload) =>
    request(`/farmers/${farmerId}/nearby-sharing`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
};
