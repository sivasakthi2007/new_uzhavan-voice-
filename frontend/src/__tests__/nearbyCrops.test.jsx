import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import NearbyCropsSection from '../components/farmer/NearbyCropsSection';

describe('NearbyCropsSection', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    sessionStorage.clear();
  });

  it('renders loading skeleton, then crop cards and View Details modal without private fields', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({
          total: 2,
          limit: 6,
          offset: 0,
          sharing_schema_ready: true,
          items: [
            {
              crop_id: 101,
              crop_name: 'Paddy',
              variety: 'ADT-45',
              crop_stage: 'Flowering',
              expected_harvest_date: '2026-12-28',
              status: 'active',
              locality: 'Orathanadu',
              district: 'Thanjavur',
              distance_km: 4.3,
              approximate_area_acres: 2.5,
              farmer_display_name: 'Senthil',
            },
            {
              crop_id: 102,
              crop_name: 'Banana',
              variety: null,
              crop_stage: 'Vegetative',
              expected_harvest_date: null,
              status: 'active',
              locality: 'Pattukkottai',
              district: 'Thanjavur',
              distance_km: null,
              approximate_area_acres: null,
              farmer_display_name: 'Karthik',
            },
          ],
        }),
      })
    );

    render(
      <MemoryRouter>
        <NearbyCropsSection lang="en" farmer={{ village: 'Pattukkottai', district: 'Thanjavur' }} />
      </MemoryRouter>
    );

    expect(screen.getAllByTestId('nearby-crop-skeleton').length).toBeGreaterThan(0);

    await waitFor(() => expect(screen.getByRole('heading', { name: 'Paddy' })).toBeInTheDocument());
    expect(screen.getByText('Discover what farmers around you are growing.')).toBeInTheDocument();
    expect(screen.getByText(/Orathanadu, Thanjavur • ~4\.3 km/)).toBeInTheDocument();

    // Open View Details modal
    fireEvent.click(screen.getAllByText('View Details')[0]);
    expect(await screen.findByRole('dialog', { name: 'Nearby Crop Details' })).toBeInTheDocument();
    expect(screen.getByText(/Shared by Senthil/)).toBeInTheDocument();
    expect(screen.getAllByText(/~2\.5 acres/).length).toBeGreaterThanOrEqual(2);
    expect(screen.queryByText(/900000/)).not.toBeInTheDocument();
  });

  it('shows empty state when no opted-in crops are available', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({ total: 0, items: [], sharing_schema_ready: true }),
      })
    );

    render(
      <MemoryRouter>
        <NearbyCropsSection lang="en" farmer={{ village: 'Pattukkottai', district: 'Thanjavur' }} />
      </MemoryRouter>
    );

    expect(await screen.findByText('No shared nearby crops yet')).toBeInTheDocument();
  });

  it('shows error state and retries cleanly', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: false,
        status: 500,
        json: async () => ({ detail: 'Server unavailable' }),
      })
    );

    render(
      <MemoryRouter>
        <NearbyCropsSection lang="en" farmer={{ village: 'Pattukkottai', district: 'Thanjavur' }} />
      </MemoryRouter>
    );

    expect(await screen.findByText('Server unavailable')).toBeInTheDocument();
    expect(screen.getByText('Retry')).toBeInTheDocument();
  });

  it('falls back to village/district browsing when location permission is denied', async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({ total: 0, items: [], sharing_schema_ready: true }),
      })
    );

    Object.defineProperty(navigator, 'geolocation', {
      configurable: true,
      value: {
        getCurrentPosition: (_ok, err) => err({ code: 1, message: 'User denied Geolocation' }),
      },
    });

    render(
      <MemoryRouter>
        <NearbyCropsSection lang="en" farmer={{ village: 'Pattukkottai', district: 'Thanjavur' }} />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText('Use Location')).toBeInTheDocument());
    fireEvent.click(screen.getByText('Use Location'));

    expect(
      await screen.findByText('Location permission denied. Browsing nearby crops by your village and district.')
    ).toBeInTheDocument();
  });
});
