import React, { useEffect, useState } from 'react';
import { Search, Sprout, LifeBuoy, MapPin } from 'lucide-react';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import { resolveCropImage } from '../../data/visualCatalog';

export default function FpoFarmersPage() {
  const [farmers, setFarmers] = useState([]);
  const [search, setSearch] = useState('');
  const [villageFilter, setVillageFilter] = useState('');
  const [cropFilter, setCropFilter] = useState('');
  const [selectedMemory, setSelectedMemory] = useState(null);
  const [farmerResources, setFarmerResources] = useState([]);
  const [farmerHarvests, setFarmerHarvests] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadFarmers = async () => {
    setLoading(true);
    try {
      const list = await api.listFarmers({
        search: search || undefined,
        village: villageFilter || undefined,
        crop: cropFilter || undefined,
      });
      setFarmers(list);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFarmers();
  }, []);

  const inspectFarmer = async (farmerId) => {
    const [mem, resList, hList] = await Promise.all([
      api.getFarmerMemory(farmerId),
      api.listFarmResources({ farmer_id: farmerId }),
      api.listHarvestRecords({ farmer_id: farmerId }),
    ]);
    setSelectedMemory(mem);
    setFarmerResources(resList);
    setFarmerHarvests(hList);
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text">Farmer Management</h1>
        <p className="text-xs text-uzhavan-muted">Search members by name, village, or crop and review Farm Memory records.</p>
      </div>

      {/* Filters */}
      <div className="card grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="flex items-center gap-2 rounded-lg border border-uzhavan-border bg-uzhavan-bg px-3 min-h-[42px] focus-within:border-uzhavan-primary focus-within:bg-white">
          <Search className="h-4 w-4 text-uzhavan-muted shrink-0" />
          <input
            className="w-full min-w-0 bg-transparent py-2 text-sm text-uzhavan-text placeholder:text-uzhavan-muted focus:outline-none"
            placeholder="Search name / phone / code"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <input
          className="input-field"
          placeholder="Filter by village"
          value={villageFilter}
          onChange={(e) => setVillageFilter(e.target.value)}
        />
        <input
          className="input-field"
          placeholder="Filter by crop (e.g., Paddy)"
          value={cropFilter}
          onChange={(e) => setCropFilter(e.target.value)}
        />
        <button type="button" onClick={loadFarmers} className="btn-primary">
          Apply Filters
        </button>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Desktop Table + Mobile Card List */}
        <div className="lg:col-span-2 card p-0 overflow-hidden">
          {loading ? (
            <div className="p-6 text-center text-sm text-uzhavan-muted">Loading farmers...</div>
          ) : farmers.length === 0 ? (
            <div className="p-6 text-center text-sm text-uzhavan-muted">No matching farmers found.</div>
          ) : (
            <>
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-uzhavan-border bg-uzhavan-bg text-xs text-uzhavan-muted">
                    <tr>
                      <th className="px-4 py-3 font-medium">Farmer</th>
                      <th className="px-4 py-3 font-medium">Village / District</th>
                      <th className="px-4 py-3 font-medium">Phone</th>
                      <th className="px-4 py-3 font-medium">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-uzhavan-border">
                    {farmers.map((f) => (
                      <tr key={f.id} className="hover:bg-uzhavan-bg/60">
                        <td className="px-4 py-3">
                          <div className="font-medium text-uzhavan-text">{f.full_name}</div>
                          <div className="text-xs text-uzhavan-muted">
                            {f.tamil_name || ''} {f.is_demo ? '• Demo' : ''}
                          </div>
                        </td>
                        <td className="px-4 py-3 text-xs text-uzhavan-text">
                          {f.village}, {f.district}
                        </td>
                        <td className="px-4 py-3 text-xs text-uzhavan-muted">{f.phone}</td>
                        <td className="px-4 py-3">
                          <button
                            type="button"
                            onClick={() => inspectFarmer(f.id)}
                            className="btn-secondary py-1.5 px-3 text-xs min-h-[36px]"
                          >
                            Inspect
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="md:hidden divide-y divide-uzhavan-border">
                {farmers.map((f) => (
                  <div key={f.id} className="p-4 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-medium text-sm text-uzhavan-text">{f.full_name}</div>
                        {f.tamil_name && <div className="text-xs text-uzhavan-muted">{f.tamil_name}</div>}
                      </div>
                      <button
                        type="button"
                        onClick={() => inspectFarmer(f.id)}
                        className="btn-secondary py-1.5 px-3 text-xs min-h-[36px] shrink-0"
                      >
                        Inspect
                      </button>
                    </div>
                    <div className="text-xs text-uzhavan-muted">
                      {f.village}, {f.district} • {f.phone}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Farmer Detail Panel */}
        <div className="card space-y-4 self-start">
          {!selectedMemory ? (
            <p className="text-sm text-uzhavan-muted">Select a farmer to inspect farms, crops, and support case history.</p>
          ) : (
            <>
              <div className="pb-3 border-b border-uzhavan-border">
                <h2 className="font-semibold text-uzhavan-text">{selectedMemory.farmer.full_name}</h2>
                <p className="text-xs text-uzhavan-muted flex items-center gap-1 mt-0.5">
                  <MapPin className="h-3.5 w-3.5 shrink-0" />
                  <span>
                    {selectedMemory.farmer.village}, {selectedMemory.farmer.district} •{' '}
                    {selectedMemory.farmer.fpo_member_code}
                  </span>
                </p>
              </div>

              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-uzhavan-muted flex items-center gap-1">
                  <Sprout className="h-3.5 w-3.5 text-uzhavan-primary" />
                  <span>Farms & Crops ({selectedMemory.crops.length})</span>
                </h3>
                <ul className="divide-y divide-uzhavan-border text-xs">
                  {selectedMemory.crops.map((c) => (
                    <li key={c.id} className="py-2 first:pt-0 last:pb-0 flex items-center justify-between gap-2">
                      <div>
                        <div className="font-medium text-uzhavan-text">
                          {c.crop_name} ({c.variety || 'Standard'})
                        </div>
                        <div className="text-uzhavan-muted">
                          {c.area_acres} acres • {c.crop_stage || 'Active'}
                        </div>
                      </div>
                      <span className="mono-id text-uzhavan-primary shrink-0">{c.area_acres} ac</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="space-y-1.5 pt-2 border-t border-uzhavan-border text-xs">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-uzhavan-muted">
                  Resources ({farmerResources.length}) & Harvests ({farmerHarvests.length})
                </h3>
                {farmerResources.slice(0, 3).map((r) => (
                  <div key={r.id} className="flex justify-between gap-2 text-uzhavan-text">
                    <span className="truncate">{r.item_name}</span>
                    <span className="text-uzhavan-muted shrink-0">{r.availability_status}</span>
                  </div>
                ))}
                {farmerHarvests.slice(0, 2).map((h) => (
                  <div key={h.id} className="flex justify-between gap-2 text-uzhavan-primary font-medium">
                    <span>Harvest: {h.crop_name}</span>
                    <span>{h.quantity_kg} kg</span>
                  </div>
                ))}
              </div>

              <div className="space-y-2 pt-2 border-t border-uzhavan-border">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-uzhavan-muted flex items-center gap-1">
                  <LifeBuoy className="h-3.5 w-3.5 text-uzhavan-primary" />
                  <span>Support Cases ({selectedMemory.support_cases.length})</span>
                </h3>
                <ul className="divide-y divide-uzhavan-border text-xs">
                  {selectedMemory.support_cases.map((cs) => (
                    <li key={cs.id} className="py-2 first:pt-0 last:pb-0 space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-uzhavan-primary">{cs.case_code}</span>
                        <StatusBadge status={cs.status} />
                      </div>
                      <div className="text-uzhavan-text">{cs.problem_title}</div>
                    </li>
                  ))}
                </ul>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
