import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

vi.mock('../context/AuthContext', () => ({
  useAuth: vi.fn(),
}));

vi.mock('../services/api', () => ({
  api: {
    listBuyerRequirements: vi.fn(),
    listAggregations: vi.fn(),
    listHarvestListings: vi.fn(),
    listPreOrders: vi.fn(),
    listCrops: vi.fn(),
    listFarms: vi.fn(),
    createHarvestListing: vi.fn(),
    listOrders: vi.fn(),
    listBuyers: vi.fn(),
    listTransporters: vi.fn(),
    listTransportJobs: vi.fn(),
    getOrderNetReturn: vi.fn(),
    saveOrderNetReturn: vi.fn(),
    listVehicles: vi.fn(),
    assignTransportVehicle: vi.fn(),
    getBuyerProfile: vi.fn(),
    listMyBuyerRequirements: vi.fn(),
    listPayments: vi.fn(),
    listExplainableMatches: vi.fn(),
    createPreOrder: vi.fn(),
    getSupportContacts: vi.fn(),
    logCallIntent: vi.fn(),
    getTelephonyConfig: vi.fn(),
    getDemoIvrCallers: vi.fn(),
    startIvrCall: vi.fn(),
    sendIvrInput: vi.fn(),
    endIvrCall: vi.fn(),
    triggerMissedCall: vi.fn(),
    getFpoCommunicationsSummary: vi.fn(),
    listIvrSessions: vi.fn(),
    listCallbacks: vi.fn(),
    listCases: vi.fn(),
    listSmsLogs: vi.fn(),
    assignCallback: vi.fn(),
    logCallbackAttempt: vi.fn(),
    sendSms: vi.fn(),
    jarvisTurn: vi.fn(),
    getJarvisSession: vi.fn(),
    resetJarvisSession: vi.fn(),
    getJarvisTools: vi.fn(),
    getJarvisVocabulary: vi.fn(),
  },
}));

import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import FarmerLayout from '../layouts/FarmerLayout';
import FarmerMarketPage from '../pages/farmer/FarmerMarketPage';
import FpoOrdersPage from '../pages/fpo/FpoOrdersPage';
import TransporterPortalPage from '../pages/transporter/TransporterPortalPage';
import BuyerPortalPage from '../pages/buyer/BuyerPortalPage';
import SwipeToCall from '../components/common/SwipeToCall';
import SupportNetworkPanel from '../components/support/SupportNetworkPanel';
import ButtonPhoneSimulator from '../components/ivr/ButtonPhoneSimulator';
import FpoMultiChannelDeskPage from '../pages/fpo/FpoMultiChannelDeskPage';
import { GlobalVoiceProvider } from '../context/GlobalVoiceContext';
import GlobalJarvisWidget from '../components/jarvis/GlobalJarvisWidget';

describe('UZHAVAN360 Frontend Role Workflows', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders FarmerLayout with 5 primary destinations and zero V-LINK references', () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 1 },
      lang: 'en',
      setLang: vi.fn(),
      logout: vi.fn(),
    });

    const { container } = render(
      <MemoryRouter initialEntries={['/farmer/home']}>
        <FarmerLayout />
      </MemoryRouter>
    );

    const desktopNavLinks = container.querySelectorAll('nav[aria-label="Farmer navigation"] a');
    expect(desktopNavLinks).toHaveLength(5);
    expect(container.textContent).not.toMatch(/V-LINK/i);
  });

  it('submits an upcoming harvest listing on FarmerMarketPage', async () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 10 },
      lang: 'en',
    });

    api.listBuyerRequirements.mockResolvedValue([]);
    api.listAggregations.mockResolvedValue([]);
    api.listHarvestListings.mockResolvedValue([]);
    api.listPreOrders.mockResolvedValue([]);
    api.listOrders.mockResolvedValue([]);
    api.listCrops.mockResolvedValue([{ id: 3, crop_name: 'Paddy' }]);
    api.listFarms.mockResolvedValue([{ id: 2, village: 'Orathanadu', district: 'Thanjavur' }]);
    api.createHarvestListing.mockResolvedValue({ id: 99, listing_code: 'HL-99' });

    render(
      <MemoryRouter>
        <FarmerMarketPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Publish Upcoming Harvest for Pre-Orders')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Publish Harvest Listing/i }));

    await waitFor(() => {
      expect(api.createHarvestListing).toHaveBeenCalledTimes(1);
    });
    expect(api.createHarvestListing).toHaveBeenCalledWith(
      expect.objectContaining({
        farmer_id: 10,
        crop_name: 'Paddy',
        quality_grade: 'A',
      })
    );
  });

  it('opens the Net Return Calculator breakdown on FpoOrdersPage', async () => {
    useAuth.mockReturnValue({ user: { id: 2, role: 'fpo_staff' }, lang: 'en' });

    api.listOrders.mockResolvedValue([
      {
        id: 5,
        order_code: 'ORD-005',
        crop_name: 'Paddy',
        quantity_kg: 1500,
        agreed_price_per_kg: 24.5,
        total_amount: 36750,
        buyer_name: 'Kaveri Rice Mill',
        delivery_location: 'Thanjavur Hub',
        transport_status: 'planned',
        order_status: 'confirmed',
        logistics_updates: [],
      },
    ]);
    api.listBuyers.mockResolvedValue([{ id: 1, company_name: 'Kaveri Rice Mill' }]);
    api.listAggregations.mockResolvedValue([]);
    api.listTransporters.mockResolvedValue([]);
    api.listTransportJobs.mockResolvedValue([]);
    api.getOrderNetReturn.mockResolvedValue({
      agreed_gross_revenue: 36750,
      reference_market_value: 34500,
      buyer_initial_offer_value: 36000,
      total_estimated_expenses: 2100,
      total_actual_expenses: 1850,
      estimated_net_return: 34650,
      actual_net_return: 34900,
      net_price_per_kg_realized: 23.27,
      estimated_transport_cost: 1500,
      actual_transport_cost: 1400,
    });

    render(
      <MemoryRouter>
        <FpoOrdersPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('ORD-005')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Net Return/i }));

    await waitFor(() => {
      expect(api.getOrderNetReturn).toHaveBeenCalledWith(5);
    });
  });

  it('allows transporter to assign a vehicle to a requested pickup job', async () => {
    useAuth.mockReturnValue({ user: { id: 6, role: 'transporter' }, lang: 'en' });

    api.listTransporters.mockResolvedValue([
      { id: 1, company_name: 'Cauvery Fleet', verification_status: 'verified' },
    ]);
    api.listVehicles.mockResolvedValue([
      { id: 11, vehicle_number: 'TN-49-AB-1234', vehicle_type: 'mini_truck', capacity_kg: 3000 },
    ]);
    api.listTransportJobs.mockResolvedValue([
      {
        id: 21,
        job_code: 'TR-2026-001',
        order_id: 5,
        job_status: 'requested',
        cargo_weight_kg: 1500,
        pickup_location: 'Orathanadu Hub',
        delivery_location: 'Thanjavur Mill',
        estimated_transport_cost: 1800,
        actual_transport_cost: 0,
      },
    ]);
    api.assignTransportVehicle.mockResolvedValue({ id: 21, job_status: 'vehicle_assigned' });

    render(
      <MemoryRouter>
        <TransporterPortalPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/TR-2026-001/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Assign Vehicle & Accept Pickup/i }));

    await waitFor(() => {
      expect(api.assignTransportVehicle).toHaveBeenCalledWith(
        21,
        expect.objectContaining({ vehicle_id: 11 })
      );
    });
  });

  it('displays explainable matches and submits a pre-order offer on BuyerPortalPage', async () => {
    useAuth.mockReturnValue({ user: { id: 7, role: 'buyer' }, lang: 'en' });

    api.getBuyerProfile.mockResolvedValue({
      id: 4,
      company_name: 'Kaveri Rice Mill',
      location: 'Thanjavur',
      verification_status: 'verified',
    });
    api.listMyBuyerRequirements.mockResolvedValue([]);
    api.listHarvestListings.mockResolvedValue([
      {
        id: 31,
        listing_code: 'HL-31',
        crop_name: 'Paddy',
        variety: 'ADT 45',
        quality_grade: 'A',
        farmer_name: 'Senthil Kumar',
        harvest_location: 'Orathanadu',
        expected_harvest_date: '2026-12-20',
        remaining_quantity_kg: 1000,
        total_available_kg: 1000,
        expected_price_per_kg: 25,
        listing_status: 'open',
      },
    ]);
    api.listPreOrders.mockResolvedValue([]);
    api.listOrders.mockResolvedValue([]);
    api.listPayments.mockResolvedValue({ total_agreed_amount: 0, total_paid_amount: 0, payments: [] });
    api.listExplainableMatches.mockResolvedValue([
      {
        listing_id: 31,
        listing_code: 'HL-31',
        farmer_name: 'Senthil Kumar',
        requirement_id: 1,
        crop_name: 'Paddy',
        match_score: 92,
        match_grade: 'High Fit',
        explanations: ['Exact crop match', 'Location proximity: Thanjavur', 'Meets required quantity'],
      },
    ]);
    api.createPreOrder.mockResolvedValue({ id: 77, booking_code: 'PO-77' });

    render(
      <MemoryRouter>
        <BuyerPortalPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('HL-31')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Pre-Order Offer/i }));

    await waitFor(() => {
      expect(api.createPreOrder).toHaveBeenCalledWith(
        expect.objectContaining({ harvest_listing_id: 31 })
      );
    });
  });

  it('switches horizontal workflow tabs cleanly on FarmerMarketPage with active bottom indicator', async () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 10 },
      lang: 'en',
    });

    api.listBuyerRequirements.mockResolvedValue([
      {
        id: 5,
        crop_name: 'Banana',
        buyer_name: 'Kaveri Exports',
        delivery_location: 'Trichy',
        buyer_offer_price_per_kg: 32,
        quantity_kg: 1200,
        expected_delivery_date: '2027-01-10',
        connection_status: 'open',
      },
    ]);
    api.listAggregations.mockResolvedValue([]);
    api.listHarvestListings.mockResolvedValue([]);
    api.listPreOrders.mockResolvedValue([]);
    api.listOrders.mockResolvedValue([]);
    api.listCrops.mockResolvedValue([]);
    api.listFarms.mockResolvedValue([]);

    render(
      <MemoryRouter>
        <FarmerMarketPage />
      </MemoryRouter>
    );

    const reqTab = await screen.findByRole('tab', { name: /Buyer Requirements/i });
    expect(screen.getByRole('tab', { name: /Crops Available/i })).toHaveAttribute('aria-selected', 'true');

    fireEvent.click(reqTab);

    await waitFor(() => {
      expect(reqTab).toHaveAttribute('aria-selected', 'true');
      expect(screen.getByText(/Kaveri Exports/)).toBeInTheDocument();
    });
  });

  it('supports keyboard swipe, tap-to-call confirmation with tel: link, and reset in SwipeToCall', () => {
    const onConfirm = vi.fn();
    render(
      <SwipeToCall
        contactName="Karthikeyan R"
        contactRole="FPO Coordinator"
        phone="9443011001"
        locationText="Orathanadu, Thanjavur"
        lang="ta"
        onDialerConfirmed={onConfirm}
      />
    );

    const slider = screen.getByRole('slider', { name: /அழைக்க Swipe செய்யவும்/i });
    expect(slider).toHaveAttribute('aria-valuenow', '0');

    // Keyboard End opens confirmation dialog cleanly without auto-dialing
    fireEvent.keyDown(slider, { key: 'End' });
    const dialog = screen.getByRole('dialog');
    expect(dialog).toHaveTextContent('Karthikeyan R');
    expect(dialog).toHaveTextContent('9443011001');

    const telLink = screen.getByRole('link', { name: /இப்போது அழைக்கவும்/i });
    expect(telLink).toHaveAttribute('href', 'tel:9443011001');
    fireEvent.click(telLink);
    expect(onConfirm).toHaveBeenCalledTimes(1);

    // Cancel / Reset closes confirmation and resets slider progress to 0
    fireEvent.click(screen.getByRole('button', { name: /ரத்து \/ மீட்டமை/i }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(slider).toHaveAttribute('aria-valuenow', '0');

    // Accessible tap-to-call alternative also opens confirmation dialog
    fireEvent.click(screen.getByRole('button', { name: /தட்டி அழைக்க/i }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('loads verified FPO and local support contacts with service filter and manual location fallback', async () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 1 },
      lang: 'ta',
    });

    api.logCallIntent.mockResolvedValue({ status: 'dialer_handoff_logged' });
    api.getSupportContacts.mockResolvedValue({
      farmer_location: { district: 'Thanjavur', village: 'Orathanadu', source: 'saved_profile' },
      fpo_officer: {
        id: 1,
        fpo_code: 'FPO-THJ',
        fpo_name: 'Orathanadu Cauvery Delta FPO',
        officer_name: 'Karthikeyan R',
        role_title: 'FPO Coordinator',
        phone: '9443011001',
        district: 'Thanjavur',
        taluk: 'Orathanadu',
        verification_status: 'verified',
        availability_status: 'Available Today',
      },
      local_contacts: [
        {
          id: 10,
          service_type: 'tractor_operator',
          service_label_ta: 'டிராக்டர் சேவை',
          service_label_en: 'Tractor Operator',
          name: 'Palanivel Murugan',
          organization: 'Orathanadu Hub',
          phone: '9842211201',
          village: 'Orathanadu',
          district: 'Thanjavur',
          verification_status: 'verified',
          availability_status: null,
        },
      ],
    });

    render(
      <MemoryRouter>
        <SupportNetworkPanel />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Karthikeyan R')).toBeInTheDocument();
      expect(screen.getByText('Available Today')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('tab', { name: /உள்ளூர் உதவி/i }));
    await waitFor(() => {
      expect(screen.getByText('Palanivel Murugan')).toBeInTheDocument();
      expect(screen.getByText('9842211201')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'டிராக்டர்' }));
    await waitFor(() => {
      expect(api.getSupportContacts).toHaveBeenCalledWith(
        expect.objectContaining({ farmer_id: 1, service_type: 'tractor_operator' })
      );
    });
  });

  it('operates ButtonPhoneSimulator keypad flow cleanly against backend IVR APIs', async () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 1, phone: '9876543210' },
      lang: 'ta',
    });

    api.getTelephonyConfig.mockResolvedValue({
      telephony_mode: 'SIMULATOR_MODE',
      helpline_number: '+91-4362-200360',
      missed_call_number: '+91-4362-200361',
      sms_mode: 'SIMULATOR_MODE',
    });
    api.getDemoIvrCallers.mockResolvedValue({
      presets: [{ label: 'Farmer: Sundar', label_ta: 'விவசாயி: சுந்தர்', phone: '9876543210', role: 'farmer' }],
    });
    api.startIvrCall.mockResolvedValue({
      session_code: 'IVR-TEST-01',
      caller_name: 'Sundar Rajan',
      caller_tamil_name: 'சுந்தர் ராஜன்',
      current_menu: 'main_menu',
      current_step: 'root',
      session_status: 'active',
      prompt_ta: 'வணக்கம் சுந்தர் ராஜன்! உழவன் 360-க்கு வரவேற்கிறோம்.',
      prompt_en: 'Welcome Sundar Rajan to UZHAVAN360.',
      menu_options: [],
      history: [{ turn_number: 1, action_taken: 'call_started', prompt_ta: 'வணக்கம்!' }],
    });
    api.sendIvrInput.mockResolvedValue({
      session_code: 'IVR-TEST-01',
      caller_name: 'Sundar Rajan',
      caller_tamil_name: 'சுந்தர் ராஜன்',
      current_menu: 'market_info',
      current_step: 'select_crop',
      session_status: 'active',
      prompt_ta: 'சந்தை விலை அறிய பயிரைத் தேர்ந்தெடுக்கவும்',
      prompt_en: 'Market Price Check: Choose crop',
      menu_options: [],
      history: [
        { turn_number: 1, action_taken: 'call_started', prompt_ta: 'வணக்கம்!' },
        { turn_number: 2, dtmf_input: '7', action_taken: 'entered_market_info', prompt_ta: 'சந்தை விலை' },
      ],
    });

    render(
      <MemoryRouter>
        <ButtonPhoneSimulator />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('+91-4362-200360')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /அழை/i }));
    await waitFor(() => {
      expect(api.startIvrCall).toHaveBeenCalled();
      expect(screen.getByTestId('ivr-prompt-ta')).toHaveTextContent('உழவன் 360');
    });

    fireEvent.click(screen.getByTestId('dtmf-key-7'));
    await waitFor(() => {
      expect(api.sendIvrInput).toHaveBeenCalledWith({ session_code: 'IVR-TEST-01', digit: '7' });
      expect(screen.getByTestId('ivr-prompt-ta')).toHaveTextContent('சந்தை விலை');
    });
  });

  it('renders FpoMultiChannelDeskPage horizontal tabs, missed call queue, and SMS logs', async () => {
    useAuth.mockReturnValue({
      user: { id: 2, role: 'fpo_staff', full_name: 'FPO Admin' },
      lang: 'en',
    });

    api.getFpoCommunicationsSummary.mockResolvedValue({
      channel_config: {
        telephony_mode: 'SIMULATOR_MODE',
        sms_mode: 'SIMULATOR_MODE',
        helpline_number: '+91-4362-200360',
        missed_call_number: '+91-4362-200361',
        sms_sender_id: 'UZHVAN',
        note: 'Running in local SIMULATOR_MODE.',
      },
      metrics: {
        total_ivr_calls: 3,
        active_ivr_calls: 1,
        pending_callbacks: 2,
        missed_calls_total: 1,
        completed_callbacks: 1,
        sms_logs_total: 4,
        open_support_cases: 2,
      },
      officers: [{ id: 1, officer_name: 'Karthikeyan R', district: 'Thanjavur' }],
    });
    api.listIvrSessions.mockResolvedValue([]);
    api.listCallbacks.mockResolvedValue([
      {
        id: 1,
        request_code: 'CB-2026-0001',
        source_channel: 'missed_call',
        caller_name: 'Selvam Murugan',
        caller_phone_masked: '+91 98*** ***11',
        district: 'Erode',
        notes: 'Button phone missed call',
        callback_status: 'pending',
        attempt_count: 0,
        max_attempts: 3,
      },
    ]);
    api.listCases.mockResolvedValue([]);
    api.listSmsLogs.mockResolvedValue([
      {
        id: 1,
        message_code: 'SMS-DEMO-001',
        recipient_phone_masked: '+91 98*** ***10',
        template_key: 'missed_call_ack',
        message_body: 'UZHAVAN360 missed call logged',
        delivery_status: 'simulated_queued',
      },
    ]);
    api.getSupportContacts.mockResolvedValue({ local_contacts: [] });

    render(
      <MemoryRouter>
        <FpoMultiChannelDeskPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/FPO Multi-Channel IVR & Callback Desk/i)).toBeInTheDocument();
      expect(screen.getAllByText('SIMULATOR_MODE').length).toBeGreaterThan(0);
    });

    fireEvent.click(screen.getByRole('tab', { name: /Missed Calls/i }));
    await waitFor(() => {
      expect(screen.getByText('CB-2026-0001')).toBeInTheDocument();
      expect(screen.getByText('Selvam Murugan')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('tab', { name: /SMS Logs/i }));
    await waitFor(() => {
      expect(screen.getByText('SMS-DEMO-001')).toBeInTheDocument();
    });
  });

  it('operates GlobalJarvisWidget across navigation, form draft, and explicit confirmation', async () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 1 },
      lang: 'en',
      isOnline: true,
    });

    api.jarvisTurn
      .mockResolvedValueOnce({
        session_id: 's1',
        status: 'ok',
        tool_used: 'navigate_to_page',
        action_category: 'A',
        reply_ta: 'என் நிலம் திறக்கிறேன்.',
        reply_en: 'Opening My Farm.',
        navigation: { path: '/farmer/farm' },
        active_form: null,
        pending_confirmation: null,
      })
      .mockResolvedValueOnce({
        session_id: 's1',
        status: 'ok',
        tool_used: 'create_harvest_listing',
        action_category: 'C',
        reply_ta: 'உறுதிப்படுத்தவா?',
        reply_en: 'Summary — Crop: Paddy, Quantity: 2500 kg. Shall I create this listing?',
        active_form: {
          form_type: 'create_harvest_listing',
          crop_name: 'Paddy',
          quantity_kg: 2500,
          expected_harvest_date: '2026-12-15',
          harvest_location: 'Thanjavur',
        },
        pending_confirmation: { tool: 'create_harvest_listing' },
        requires_confirmation: true,
      });

    render(
      <MemoryRouter initialEntries={['/farmer/home']}>
        <GlobalVoiceProvider>
          <GlobalJarvisWidget />
        </GlobalVoiceProvider>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByTestId('global-jarvis-fab'));
    expect(screen.getByTestId('global-jarvis-panel')).toBeInTheDocument();
    expect(screen.getAllByText(/Kural AI/i).length).toBeGreaterThan(0);

    // Close (X) closes ONLY the panel and keeps floating FAB visible
    fireEvent.click(screen.getByTestId('kural-ai-close'));
    expect(screen.queryByTestId('global-jarvis-panel')).not.toBeInTheDocument();
    expect(screen.getByTestId('global-jarvis-fab')).toBeInTheDocument();

    // Reopen panel
    fireEvent.click(screen.getByTestId('global-jarvis-fab'));
    expect(screen.getByTestId('global-jarvis-panel')).toBeInTheDocument();

    const input = screen.getByLabelText('Kural AI command input');
    fireEvent.change(input, { target: { value: 'My Farm open pannu' } });
    fireEvent.click(screen.getByLabelText('Send Kural AI command'));

    await waitFor(() => {
      expect(screen.getByText('Opening My Farm.')).toBeInTheDocument();
    });

    fireEvent.change(input, { target: { value: 'Nel listing 50 moottai Dec 15' } });
    fireEvent.click(screen.getByLabelText('Send Kural AI command'));

    await waitFor(() => {
      expect(screen.getByText('Active Listing Form Draft')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Confirm/i })).toBeInTheDocument();
    });
  });

  it('recovers gracefully when GlobalJarvisWidget receives an API error', async () => {
    api.jarvisTurn.mockReset();
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 1 },
      lang: 'en',
      isOnline: true,
    });

    api.jarvisTurn.mockRejectedValueOnce(
      new Error('Voice assistant encountered an internal error. Please retry or use typed Tamil/Tanglish input.')
    );

    render(
      <MemoryRouter initialEntries={['/farmer/voice']}>
        <GlobalVoiceProvider>
          <GlobalJarvisWidget />
        </GlobalVoiceProvider>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByTestId('global-jarvis-fab'));
    const input = screen.getByLabelText('Kural AI command input');
    fireEvent.change(input, { target: { value: 'Google' } });
    fireEvent.click(screen.getByLabelText('Send Kural AI command'));

    await waitFor(() => {
      expect(screen.getByText(/Voice assistant encountered an internal error/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Recover/i })).toBeInTheDocument();
    });

    // Transcript preserved on failure
    expect(input.value).toBe('Google');

    fireEvent.click(screen.getByRole('button', { name: /Recover/i }));
    await waitFor(() => {
      expect(screen.queryByText(/Voice assistant encountered an internal error/i)).not.toBeInTheDocument();
    });
  });

  it('auto-submits finalized speech after silence threshold, ignores short 300ms pause, and prevents duplicates', async () => {
    vi.useFakeTimers();
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 1 },
      lang: 'en',
      isOnline: true,
    });

    let activeRecognition = null;
    class MockSpeechRecognition {
      constructor() {
        this.lang = 'ta-IN';
        this.interimResults = true;
        this.continuous = true;
        activeRecognition = this;
      }
      start() {
        this.onstart?.();
      }
      stop() {}
    }
    window.SpeechRecognition = MockSpeechRecognition;
    api.jarvisTurn.mockResolvedValue({
      session_id: 'k1',
      status: 'ok',
      tool_used: 'navigate_to_page',
      action_category: 'A',
      reply_ta: 'என் நிலம் திறக்கிறேன்.',
      reply_en: 'Opening My Farm.',
      navigation: { path: '/farmer/farm' },
    });

    render(
      <MemoryRouter initialEntries={['/farmer/home']}>
        <GlobalVoiceProvider>
          <GlobalJarvisWidget />
        </GlobalVoiceProvider>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByTestId('global-jarvis-fab'));
    fireEvent.click(screen.getByTestId('kural-ai-mic-orb'));

    await vi.waitFor(() => expect(activeRecognition).not.toBeNull());

    // First segment finalized
    activeRecognition.onresult({
      resultIndex: 0,
      results: [{ isFinal: true, 0: { transcript: 'My Farm', confidence: 0.92 } }],
    });

    // 300ms short pause must NOT submit yet
    await vi.advanceTimersByTimeAsync(300);
    expect(api.jarvisTurn).not.toHaveBeenCalled();

    // User continues speaking second segment
    activeRecognition.onresult({
      resultIndex: 1,
      results: [
        { isFinal: true, 0: { transcript: 'My Farm', confidence: 0.92 } },
        { isFinal: true, 0: { transcript: 'open pannu', confidence: 0.94 } },
      ],
    });

    // Advance past 850ms silence threshold -> auto-submits combined utterance ONCE
    await vi.advanceTimersByTimeAsync(900);
    expect(api.jarvisTurn).toHaveBeenCalledTimes(1);
    expect(api.jarvisTurn).toHaveBeenCalledWith(
      expect.objectContaining({ message: 'My Farm open pannu' }),
      expect.anything()
    );

    // Repeated speech-end event must NOT duplicate submission
    activeRecognition.onend?.();
    await vi.advanceTimersByTimeAsync(1000);
    expect(api.jarvisTurn).toHaveBeenCalledTimes(1);

    delete window.SpeechRecognition;
    vi.useRealTimers();
  });

  it('promotes interim transcript on no-speech and resets cleanly when no speech was captured', async () => {
    vi.useFakeTimers();
    api.jarvisTurn.mockReset();
    useAuth.mockReturnValue({
      user: { id: 1, role: 'farmer', farmer_id: 1 },
      lang: 'ta',
      isOnline: true,
    });

    let activeRecognition = null;
    class MockSpeechRecognition {
      constructor() {
        this.lang = 'ta-IN';
        this.interimResults = true;
        this.continuous = true;
        activeRecognition = this;
      }
      start() {
        this.onstart?.();
      }
      stop() {}
    }
    window.SpeechRecognition = MockSpeechRecognition;
    api.jarvisTurn.mockResolvedValueOnce({
      session_id: 'k2',
      status: 'ok',
      tool_used: 'navigate_to_page',
      action_category: 'A',
      reply_ta: 'என் நிலம் பக்கத்தைத் திறக்கிறேன்.',
      reply_en: 'Opening My Farm.',
      navigation: { path: '/farmer/farm' },
    });

    render(
      <MemoryRouter initialEntries={['/farmer/home']}>
        <GlobalVoiceProvider>
          <GlobalJarvisWidget />
        </GlobalVoiceProvider>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByTestId('global-jarvis-fab'));
    fireEvent.click(screen.getByTestId('kural-ai-mic-orb'));
    await vi.waitFor(() => expect(activeRecognition).not.toBeNull());

    // Case 1: Interim transcript captured, then browser fires no-speech
    activeRecognition.onresult({
      resultIndex: 0,
      results: [{ isFinal: false, 0: { transcript: 'கோ டு மை ஃபார்ம்', confidence: 0 } }],
    });
    activeRecognition.onerror({ error: 'no-speech' });

    await vi.advanceTimersByTimeAsync(950);
    expect(api.jarvisTurn).toHaveBeenCalledTimes(1);
    expect(api.jarvisTurn).toHaveBeenCalledWith(
      expect.objectContaining({ message: 'கோ டு மை ஃபார்ம்' }),
      expect.anything()
    );

    // Case 2: True empty no-speech -> resets to Tap to Speak (not stuck in waiting_confirmation)
    fireEvent.click(screen.getByTestId('kural-ai-mic-orb'));
    await vi.advanceTimersByTimeAsync(20);
    activeRecognition.onerror({ error: 'no-speech' });
    await vi.advanceTimersByTimeAsync(20);
    expect(screen.getByText(/குரல் கேட்கவில்லை/i)).toBeInTheDocument();

    delete window.SpeechRecognition;
    vi.useRealTimers();
  });
});
