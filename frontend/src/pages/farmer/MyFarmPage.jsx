import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Sprout, Plus, Pencil, Warehouse, Tractor, CheckCircle2, CalendarClock } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import StatusBadge from '../../components/common/StatusBadge';
import HorizontalTabs from '../../components/common/HorizontalTabs';
import VisualCategoryTile from '../../components/visual/VisualCategoryTile';
import { CropLifecycleDiagram } from '../../components/visual/WorkflowDiagrams';
import {
  CROP_SELECTION_TILES,
  FARM_RESOURCE_CATEGORIES,
  resolveCropImage,
  resolveResourceImage,
} from '../../data/visualCatalog';
import { speakTamilCue } from '../../utils/voiceCue';

export default function MyFarmPage() {
  const { user, lang } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') || 'crops';
  const [activeTab, setActiveTab] = useState(
    ['farms', 'crops', 'expected', 'harvests', 'resources'].includes(initialTab) ? initialTab : 'crops'
  );

  useEffect(() => {
    const tabParam = searchParams.get('tab');
    if (tabParam && ['farms', 'crops', 'expected', 'harvests', 'resources'].includes(tabParam)) {
      setActiveTab(tabParam);
    }
  }, [searchParams]);

  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [harvests, setHarvests] = useState([]);
  const [resources, setResources] = useState([]);
  const [resourceFilter, setResourceFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [editingCropId, setEditingCropId] = useState(null);

  const [farmForm, setFarmForm] = useState({
    farm_name: '',
    village: '',
    district: '',
    total_area_acres: '2.0',
    soil_type: 'Alluvial Clay Loam',
    irrigation_source: 'Canal + Borewell',
  });

  const [cropForm, setCropForm] = useState({
    farm_id: '',
    crop_name: 'Paddy',
    crop_name_ta: 'நெல்',
    variety: '',
    area_acres: '1.5',
    sowing_date: '',
    crop_stage: 'Tillering / Vegetative',
    expected_harvest_date: '',
    irrigation_method: 'Alternate Wetting and Drying',
  });

  const [harvestForm, setHarvestForm] = useState({
    farm_id: '',
    crop_id: '',
    crop_name: 'Paddy',
    variety: 'ADT 45',
    harvest_date: new Date().toISOString().slice(0, 10),
    quantity_kg: '',
    quality_grade: 'A',
    storage_location: '',
    notes: '',
  });

  const [resourceForm, setResourceForm] = useState({
    farm_id: '',
    category: 'inputs',
    subcategory: 'seeds',
    item_name: '',
    item_name_ta: '',
    ownership_type: 'farmer_owned',
    quantity_label: '1 unit',
    notes: '',
  });

  const loadData = async () => {
    if (!user?.farmer_id) return;
    setLoading(true);
    try {
      const [fList, cList, hList, rList] = await Promise.all([
        api.listFarms(user.farmer_id),
        api.listCrops(user.farmer_id),
        api.listHarvestRecords({ farmer_id: user.farmer_id }),
        api.listFarmResources({ farmer_id: user.farmer_id }),
      ]);
      setFarms(fList);
      setCrops(cList);
      setHarvests(hList);
      setResources(rList);
      if (fList.length > 0) {
        const fid = String(fList[0].id);
        setCropForm((prev) => (prev.farm_id ? prev : { ...prev, farm_id: fid }));
        setHarvestForm((prev) => (prev.farm_id ? prev : { ...prev, farm_id: fid }));
        setResourceForm((prev) => (prev.farm_id ? prev : { ...prev, farm_id: fid }));
      }
      if (cList.length > 0) {
        setHarvestForm((prev) =>
          prev.crop_id
            ? prev
            : {
                ...prev,
                crop_id: String(cList[0].id),
                crop_name: cList[0].crop_name,
                variety: cList[0].variety || '',
              }
        );
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [user]);

  useEffect(() => {
    const tabParam = searchParams.get('tab');
    if (tabParam && ['farms', 'crops', 'expected', 'harvests', 'resources'].includes(tabParam)) {
      setActiveTab(tabParam);
    }
  }, [searchParams]);

  const switchTab = (tab) => {
    setActiveTab(tab);
    setNotice('');
    setSearchParams(tab === 'crops' ? {} : { tab }, { replace: true });
  };

  const handleAddFarm = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    try {
      const created = await api.createFarm({
        farmer_id: user.farmer_id,
        ...farmForm,
        total_area_acres: Number(farmForm.total_area_acres),
      });
      setFarmForm({
        farm_name: '',
        village: '',
        district: '',
        total_area_acres: '2.0',
        soil_type: 'Alluvial Clay Loam',
        irrigation_source: 'Canal + Borewell',
      });
      setCropForm((prev) => ({ ...prev, farm_id: String(created.id) }));
      setNotice('New farm plot saved.');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSaveCrop = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    try {
      if (editingCropId) {
        await api.updateCrop(editingCropId, {
          crop_name: cropForm.crop_name,
          crop_name_ta: cropForm.crop_name_ta,
          variety: cropForm.variety,
          area_acres: Number(cropForm.area_acres),
          sowing_date: cropForm.sowing_date || null,
          crop_stage: cropForm.crop_stage,
          expected_harvest_date: cropForm.expected_harvest_date || null,
          irrigation_method: cropForm.irrigation_method,
        });
        setEditingCropId(null);
        setNotice('Crop stage and details updated.');
      } else {
        await api.createCrop({
          ...cropForm,
          farm_id: Number(cropForm.farm_id),
          farmer_id: user.farmer_id,
          area_acres: Number(cropForm.area_acres),
        });
        setNotice('New crop saved to your farm.');
      }
      setCropForm((prev) => ({ ...prev, variety: '', sowing_date: '', expected_harvest_date: '' }));
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const startEditCrop = (cp) => {
    setEditingCropId(cp.id);
    setCropForm({
      farm_id: String(cp.farm_id),
      crop_name: cp.crop_name,
      crop_name_ta: cp.crop_name_ta || '',
      variety: cp.variety || '',
      area_acres: String(cp.area_acres),
      sowing_date: cp.sowing_date || '',
      crop_stage: cp.crop_stage || '',
      expected_harvest_date: cp.expected_harvest_date || '',
      irrigation_method: cp.irrigation_method || '',
    });
  };

  const handleAddHarvest = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    try {
      await api.createHarvestRecord({
        farmer_id: user.farmer_id,
        farm_id: harvestForm.farm_id ? Number(harvestForm.farm_id) : null,
        crop_id: harvestForm.crop_id ? Number(harvestForm.crop_id) : null,
        crop_name: harvestForm.crop_name,
        variety: harvestForm.variety || null,
        harvest_date: harvestForm.harvest_date,
        quantity_kg: Number(harvestForm.quantity_kg),
        quality_grade: harvestForm.quality_grade,
        storage_location: harvestForm.storage_location || null,
        notes: harvestForm.notes || null,
      });
      setHarvestForm((prev) => ({ ...prev, quantity_kg: '', storage_location: '', notes: '' }));
      setNotice('Harvest yield record saved.');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSelectResourceCategory = (catObj) => {
    setResourceFilter(catObj.key);
    if (catObj.key !== 'all') {
      setResourceForm((prev) => ({
        ...prev,
        category: catObj.category,
        subcategory: catObj.subcategory,
      }));
    }
  };

  const handleAddResource = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    try {
      await api.createFarmResource({
        farmer_id: user.farmer_id,
        farm_id: resourceForm.farm_id ? Number(resourceForm.farm_id) : null,
        category: resourceForm.category,
        subcategory: resourceForm.subcategory,
        item_name: resourceForm.item_name,
        item_name_ta: resourceForm.item_name_ta || null,
        ownership_type: resourceForm.ownership_type,
        quantity_label: resourceForm.quantity_label,
        notes: resourceForm.notes || null,
      });
      setResourceForm((prev) => ({ ...prev, item_name: '', item_name_ta: '', notes: '' }));
      setNotice('Farm resource recorded.');
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleToggleResourceAvailability = async (resItem) => {
    const nextStatus = resItem.availability_status === 'available' ? 'in_use' : 'available';
    await api.updateFarmResource(resItem.id, { availability_status: nextStatus });
    await loadData();
  };

  const filteredResources = resources.filter((item) => {
    if (resourceFilter === 'all') return true;
    if (resourceFilter === 'inputs') return item.category === 'inputs';
    if (resourceFilter === 'sprayer') return item.subcategory?.toLowerCase().includes('sprayer');
    if (resourceFilter === 'tractor') return item.subcategory?.toLowerCase().includes('tractor');
    if (resourceFilter === 'irrigation') return item.category === 'irrigation';
    return true;
  });

  const tabs = [
    { id: 'farms', labelTa: 'என் நிலம்', labelEn: 'My Farms', count: farms.length },
    { id: 'crops', labelTa: 'பயிர்கள்', labelEn: 'Crops', count: crops.length },
    { id: 'expected', labelTa: 'வரவிருக்கும் அறுவடை', labelEn: 'Expected Harvest' },
    { id: 'harvests', labelTa: 'அறுவடை வரலாறு', labelEn: 'Crop History', count: harvests.length },
    { id: 'resources', labelTa: 'கருவிகள்', labelEn: 'Resources', count: resources.length },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-uzhavan-text">
          {lang === 'ta' ? 'என் பண்ணை, பயிர் & அறுவடை' : 'My Farm, Crops & Harvest'}
        </h1>
        <p className="text-xs text-uzhavan-muted-strong">
          {lang === 'ta'
            ? 'நில அளவு, பயிர் வளர்ச்சி நிலை, அறுவடை மகசூல் மற்றும் கருவிகளை நிர்வகிக்கவும்.'
            : 'Manage registered plots, crop stages, expected harvest, crop history, and farm resources.'}
        </p>
      </div>

      <HorizontalTabs
        tabs={tabs}
        activeTab={activeTab}
        onChange={switchTab}
        lang={lang}
        ariaLabel="Farm management tabs"
      />

      {error && (
        <div className="rounded-lg border border-uzhavan-danger/30 bg-uzhavan-danger-soft p-3 text-sm text-uzhavan-danger-text">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded-lg bg-uzhavan-leaf-soft p-3 text-xs font-semibold text-uzhavan-on-primary-container flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {activeTab === 'farms' && (
        <div className="space-y-5">
          <section className="card space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text pb-2 border-b border-uzhavan-border">
              {lang === 'ta' ? 'பதிவு செய்த வயல்கள்' : 'Registered Farm Plots'} ({farms.length})
            </h2>
            {loading ? (
              <p className="text-sm text-uzhavan-muted">Loading...</p>
            ) : farms.length === 0 ? (
              <p className="text-sm text-uzhavan-muted">No farms yet. Add your first farm plot below.</p>
            ) : (
              <ul className="divide-y divide-uzhavan-border">
                {farms.map((fm) => (
                  <li key={fm.id} className="py-2.5 first:pt-0 last:pb-0 text-sm">
                    <div className="font-medium text-uzhavan-text">{fm.farm_name}</div>
                    <div className="text-xs text-uzhavan-muted">
                      {fm.village}, {fm.district} • {fm.total_area_acres} acres
                    </div>
                    <div className="text-xs text-uzhavan-muted-strong mt-0.5">
                      Soil: {fm.soil_type || 'N/A'} • Irrigation: {fm.irrigation_source || 'N/A'}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <form onSubmit={handleAddFarm} className="card space-y-4">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Plus className="h-4 w-4 text-uzhavan-primary" />
              <span>{lang === 'ta' ? 'புதிய வயல் சேர்க்க' : 'Add New Farm Plot'}</span>
            </h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <input
                required
                className="input-field"
                placeholder="Farm Name (e.g., East Paddy Plot)"
                value={farmForm.farm_name}
                onChange={(e) => setFarmForm({ ...farmForm, farm_name: e.target.value })}
              />
              <input
                required
                className="input-field"
                placeholder="Village"
                value={farmForm.village}
                onChange={(e) => setFarmForm({ ...farmForm, village: e.target.value })}
              />
              <input
                required
                className="input-field"
                placeholder="District"
                value={farmForm.district}
                onChange={(e) => setFarmForm({ ...farmForm, district: e.target.value })}
              />
              <input
                required
                type="number"
                step="0.1"
                min="0.1"
                className="input-field"
                placeholder="Area (Acres)"
                value={farmForm.total_area_acres}
                onChange={(e) => setFarmForm({ ...farmForm, total_area_acres: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Soil Type"
                value={farmForm.soil_type}
                onChange={(e) => setFarmForm({ ...farmForm, soil_type: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Irrigation Source"
                value={farmForm.irrigation_source}
                onChange={(e) => setFarmForm({ ...farmForm, irrigation_source: e.target.value })}
              />
            </div>
            <button type="submit" className="btn-primary">
              Save Farm
            </button>
          </form>
        </div>
      )}

      {activeTab === 'expected' && (
        <section className="card space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <CalendarClock className="h-4 w-4 text-uzhavan-primary shrink-0" />
              <span>{lang === 'ta' ? 'வரவிருக்கும் அறுவடை அட்டவணை' : 'Expected Harvest Schedule'} ({crops.length})</span>
            </h2>
            <Link to="/farmer/market?tab=available" className="text-xs font-semibold text-uzhavan-primary hover:underline">
              {lang === 'ta' ? 'முன்பதிவு பட்டியல் →' : 'Publish Pre-Order Lot →'}
            </Link>
          </div>
          {crops.length === 0 ? (
            <p className="text-sm text-uzhavan-muted">Add your active crops to see upcoming harvest windows.</p>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {crops.map((cp) => (
                <article key={cp.id} className="card-tonal flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <img
                      src={resolveCropImage(cp.crop_name)}
                      alt={cp.crop_name}
                      className="h-12 w-14 rounded-lg object-cover border border-uzhavan-border shrink-0"
                    />
                    <div className="min-w-0">
                      <div className="font-semibold text-sm text-uzhavan-text truncate">
                        {cp.crop_name_ta ? `${cp.crop_name_ta} (${cp.crop_name})` : cp.crop_name}
                      </div>
                      <div className="text-xs text-uzhavan-muted-strong">
                        {cp.area_acres} ac • {cp.crop_stage || 'Active'}
                      </div>
                    </div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-[11px] text-uzhavan-muted">Expected</div>
                    <div className="mono-id text-uzhavan-primary">
                      {cp.expected_harvest_date || 'Pending date'}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      )}

      {activeTab === 'crops' && (
        <>
          <CropLifecycleDiagram
            lang={lang}
            currentStage={cropForm.crop_stage || crops[0]?.crop_stage || ''}
            onSelectStage={(stage) => setCropForm((prev) => ({ ...prev, crop_stage: stage }))}
          />

          <div className="grid gap-4 md:grid-cols-2">
            <section className="card space-y-3">
              <div className="flex items-center justify-between gap-2 pb-2 border-b border-uzhavan-border">
                <h2 className="text-sm font-semibold text-uzhavan-text">
                  {lang === 'ta' ? 'பதிவு செய்த வயல்கள்' : 'Registered Farm Plots'} ({farms.length})
                </h2>
                <button type="button" onClick={() => switchTab('farms')} className="text-xs font-semibold text-uzhavan-primary hover:underline">
                  Manage
                </button>
              </div>
              {loading ? (
                <p className="text-sm text-uzhavan-muted">Loading...</p>
              ) : farms.length === 0 ? (
                <p className="text-sm text-uzhavan-muted">No farms yet. Add your first farm plot below.</p>
              ) : (
                <ul className="divide-y divide-uzhavan-border">
                  {farms.map((fm) => (
                    <li key={fm.id} className="py-2.5 first:pt-0 last:pb-0 text-sm">
                      <div className="font-medium text-uzhavan-text">{fm.farm_name}</div>
                      <div className="text-xs text-uzhavan-muted">
                        {fm.village}, {fm.district} • {fm.total_area_acres} acres
                      </div>
                      <div className="text-xs text-uzhavan-muted-strong mt-0.5">
                        Soil: {fm.soil_type || 'N/A'} • Irrigation: {fm.irrigation_source || 'N/A'}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card space-y-3">
              <h2 className="text-sm font-semibold text-uzhavan-text pb-2 border-b border-uzhavan-border">
                {lang === 'ta' ? 'தற்போதைய பயிர்கள்' : 'Active Crops & Expected Harvest'} ({crops.length})
              </h2>
              {crops.length === 0 ? (
                <p className="text-sm text-uzhavan-muted">No crops recorded yet. Add a crop after creating a farm.</p>
              ) : (
                <ul className="divide-y divide-uzhavan-border">
                  {crops.map((cp) => (
                    <li key={cp.id} className="py-3 first:pt-0 last:pb-0 text-sm">
                      <div className="flex items-start justify-between gap-2.5">
                        <div className="flex items-center gap-3 min-w-0">
                          <img
                            src={resolveCropImage(cp.crop_name)}
                            alt={cp.crop_name}
                            className="h-12 w-14 rounded-lg object-cover border border-uzhavan-border shrink-0"
                          />
                          <div className="min-w-0">
                            <div className="font-semibold text-uzhavan-text truncate">
                              {cp.crop_name_ta ? `${cp.crop_name_ta} (${cp.crop_name})` : cp.crop_name}
                            </div>
                            <div className="text-xs text-uzhavan-muted-strong mt-0.5">
                              {cp.variety || 'Standard'} • {cp.area_acres} acres • {cp.crop_stage || 'Active'}
                            </div>
                            <div className="text-xs text-uzhavan-muted mt-0.5">
                              Sowing: {cp.sowing_date || 'N/A'} • Harvest: {cp.expected_harvest_date || 'N/A'}
                            </div>
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          <StatusBadge status={cp.status} />
                          <button
                            type="button"
                            onClick={() => startEditCrop(cp)}
                            className="rounded-md border border-uzhavan-border bg-white p-1.5 hover:bg-uzhavan-bg"
                            title="Edit crop"
                            aria-label="Edit crop"
                          >
                            <Pencil className="h-3.5 w-3.5 text-uzhavan-primary" />
                          </button>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <form onSubmit={handleAddFarm} className="card space-y-4">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Plus className="h-4 w-4 text-uzhavan-primary" />
              <span>Add New Farm Plot</span>
            </h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <input
                required
                className="input-field"
                placeholder="Farm Name (e.g., East Paddy Plot)"
                value={farmForm.farm_name}
                onChange={(e) => setFarmForm({ ...farmForm, farm_name: e.target.value })}
              />
              <input
                required
                className="input-field"
                placeholder="Village"
                value={farmForm.village}
                onChange={(e) => setFarmForm({ ...farmForm, village: e.target.value })}
              />
              <input
                required
                className="input-field"
                placeholder="District"
                value={farmForm.district}
                onChange={(e) => setFarmForm({ ...farmForm, district: e.target.value })}
              />
              <input
                required
                type="number"
                step="0.1"
                min="0.1"
                className="input-field"
                placeholder="Area (Acres)"
                value={farmForm.total_area_acres}
                onChange={(e) => setFarmForm({ ...farmForm, total_area_acres: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Soil Type"
                value={farmForm.soil_type}
                onChange={(e) => setFarmForm({ ...farmForm, soil_type: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Irrigation Source"
                value={farmForm.irrigation_source}
                onChange={(e) => setFarmForm({ ...farmForm, irrigation_source: e.target.value })}
              />
            </div>
            <button type="submit" className="btn-primary">
              Save Farm
            </button>
          </form>

          <form id="crop-selector" onSubmit={handleSaveCrop} className="card space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
                <Sprout className="h-4 w-4 text-uzhavan-primary shrink-0" />
                <span>
                  {editingCropId
                    ? lang === 'ta'
                      ? 'பயிர் விவரம் திருத்து'
                      : 'Edit Crop Record'
                    : lang === 'ta'
                    ? 'பயிர் தேர்வு (படம் தொட்டு சேர்க்க)'
                    : 'Select Crop & Add to Farm'}
                </span>
              </h2>
              <span className="text-[11px] font-semibold text-uzhavan-primary">
                {cropForm.crop_name_ta ? `${cropForm.crop_name_ta} (${cropForm.crop_name})` : cropForm.crop_name}
              </span>
            </div>

            {/* Visual Image-Based Crop Selector */}
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
              {CROP_SELECTION_TILES.map((c) => {
                const isSelected = cropForm.crop_name.toLowerCase() === c.cropEn.toLowerCase();
                return (
                  <VisualCategoryTile
                    key={c.key}
                    image={c.image}
                    alt={c.alt}
                    title={lang === 'ta' ? c.cropTa : c.cropEn}
                    subtitle={lang === 'ta' ? c.subtitleTa : c.subtitleEn}
                    selected={isSelected}
                    onClick={() => {
                      setCropForm((prev) => ({
                        ...prev,
                        crop_name: c.cropEn,
                        crop_name_ta: c.cropTa,
                      }));
                      speakTamilCue(c.cropTa);
                    }}
                  />
                );
              })}
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <select
                required
                className="input-field"
                value={cropForm.farm_id}
                onChange={(e) => setCropForm({ ...cropForm, farm_id: e.target.value })}
                disabled={Boolean(editingCropId)}
              >
                <option value="">Select Farm *</option>
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.farm_name} ({f.village})
                  </option>
                ))}
              </select>
              <input
                required
                className="input-field"
                placeholder="Crop Name (e.g., Paddy)"
                value={cropForm.crop_name}
                onChange={(e) => setCropForm({ ...cropForm, crop_name: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Tamil Crop Name (e.g., நெல்)"
                value={cropForm.crop_name_ta}
                onChange={(e) => setCropForm({ ...cropForm, crop_name_ta: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Variety (e.g., ADT 45)"
                value={cropForm.variety}
                onChange={(e) => setCropForm({ ...cropForm, variety: e.target.value })}
              />
              <input
                required
                type="number"
                step="0.1"
                min="0.1"
                className="input-field"
                placeholder="Area (Acres)"
                value={cropForm.area_acres}
                onChange={(e) => setCropForm({ ...cropForm, area_acres: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Crop Stage (tap flow diagram above)"
                value={cropForm.crop_stage}
                onChange={(e) => setCropForm({ ...cropForm, crop_stage: e.target.value })}
              />
              <div>
                <label className="block text-xs text-uzhavan-muted mb-1">Sowing Date</label>
                <input
                  type="date"
                  className="input-field"
                  value={cropForm.sowing_date}
                  onChange={(e) => setCropForm({ ...cropForm, sowing_date: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs text-uzhavan-muted mb-1">Expected Harvest Date</label>
                <input
                  type="date"
                  className="input-field"
                  value={cropForm.expected_harvest_date}
                  onChange={(e) => setCropForm({ ...cropForm, expected_harvest_date: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs text-uzhavan-muted mb-1">Irrigation Method</label>
                <input
                  className="input-field"
                  placeholder="Irrigation Method"
                  value={cropForm.irrigation_method}
                  onChange={(e) => setCropForm({ ...cropForm, irrigation_method: e.target.value })}
                />
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="submit" disabled={farms.length === 0} className="btn-primary">
                {editingCropId ? 'Update Crop' : 'Save Crop'}
              </button>
              {editingCropId && (
                <button type="button" onClick={() => setEditingCropId(null)} className="btn-secondary">
                  Cancel
                </button>
              )}
            </div>
          </form>
        </>
      )}

      {activeTab === 'harvests' && (
        <div className="space-y-5">
          <section className="card space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Warehouse className="h-4 w-4 text-uzhavan-primary" />
              <span>{lang === 'ta' ? 'அறுவடை பதிவுகள் (Harvest History)' : 'Recorded Harvest Lots'} ({harvests.length})</span>
            </h2>
            {harvests.length === 0 ? (
              <p className="text-sm text-uzhavan-muted">No harvests recorded yet.</p>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {harvests.map((hr) => (
                  <article key={hr.id} className="card-tonal flex items-start gap-3">
                    <img
                      src={resolveCropImage(hr.crop_name)}
                      alt={hr.crop_name}
                      className="h-14 w-16 rounded-lg object-cover border border-uzhavan-border shrink-0"
                    />
                    <div className="min-w-0 flex-1 text-xs space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-uzhavan-text truncate">
                          {hr.crop_name} {hr.variety ? `(${hr.variety})` : ''}
                        </span>
                        <span className="rounded-full bg-uzhavan-primary-container px-2 py-0.5 font-semibold text-uzhavan-on-primary-container">
                          Grade {hr.quality_grade}
                        </span>
                      </div>
                      <div className="font-semibold text-uzhavan-primary tabular-nums">
                        {hr.quantity_kg} kg • {hr.harvest_date}
                      </div>
                      <div className="text-uzhavan-muted-strong">
                        Storage: {hr.storage_location || 'On-farm storage'}
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <form onSubmit={handleAddHarvest} className="card space-y-4">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Plus className="h-4 w-4 text-uzhavan-primary" />
              <span>{lang === 'ta' ? 'புதிய அறுவடை பதிவு சேர்க்க' : 'Record Harvest Yield'}</span>
            </h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <select
                className="input-field"
                value={harvestForm.crop_id}
                onChange={(e) => {
                  const sel = crops.find((c) => String(c.id) === e.target.value);
                  setHarvestForm({
                    ...harvestForm,
                    crop_id: e.target.value,
                    crop_name: sel ? sel.crop_name : harvestForm.crop_name,
                    variety: sel?.variety || harvestForm.variety,
                  });
                }}
              >
                <option value="">Linked Active Crop (Optional)</option>
                {crops.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.crop_name} ({c.variety || 'Standard'})
                  </option>
                ))}
              </select>
              <input
                required
                className="input-field"
                placeholder="Crop Name *"
                value={harvestForm.crop_name}
                onChange={(e) => setHarvestForm({ ...harvestForm, crop_name: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Variety"
                value={harvestForm.variety}
                onChange={(e) => setHarvestForm({ ...harvestForm, variety: e.target.value })}
              />
              <input
                required
                type="date"
                className="input-field"
                value={harvestForm.harvest_date}
                onChange={(e) => setHarvestForm({ ...harvestForm, harvest_date: e.target.value })}
              />
              <input
                required
                type="number"
                min="1"
                className="input-field"
                placeholder="Harvested Quantity (kg) *"
                value={harvestForm.quantity_kg}
                onChange={(e) => setHarvestForm({ ...harvestForm, quantity_kg: e.target.value })}
              />
              <select
                className="input-field"
                value={harvestForm.quality_grade}
                onChange={(e) => setHarvestForm({ ...harvestForm, quality_grade: e.target.value })}
              >
                <option value="A">Grade A</option>
                <option value="B">Grade B</option>
                <option value="FAQ">Standard FAQ</option>
              </select>
              <input
                className="input-field sm:col-span-2 lg:col-span-3"
                placeholder="Storage Location (e.g., Orathanadu FPO Collection Hub)"
                value={harvestForm.storage_location}
                onChange={(e) => setHarvestForm({ ...harvestForm, storage_location: e.target.value })}
              />
            </div>
            <button type="submit" className="btn-primary">
              Save Harvest Record
            </button>
          </form>
        </div>
      )}

      {activeTab === 'resources' && (
        <div className="space-y-5">
          {/* Compact Resource Filter Pills (No decorative filter bar images) */}
          <div className="flex flex-wrap gap-1.5">
            {FARM_RESOURCE_CATEGORIES.map((cat) => (
              <button
                key={cat.key}
                type="button"
                onClick={() => handleSelectResourceCategory(cat)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold border transition-colors min-h-[36px] ${
                  resourceFilter === cat.key
                    ? 'border-uzhavan-primary bg-uzhavan-primary text-white'
                    : 'border-uzhavan-border bg-white text-uzhavan-text hover:border-uzhavan-primary'
                }`}
              >
                {lang === 'ta' ? cat.titleTa : cat.titleEn}
              </button>
            ))}
          </div>

          <section className="space-y-3">
            <h2 className="text-sm font-semibold text-uzhavan-text">
              {lang === 'ta' ? 'பண்ணை வளங்கள் & FPO கருவி தொகுப்பு' : 'Farm Inputs, Sprayers, Tractors & Irrigation'} (
              {filteredResources.length})
            </h2>
            {filteredResources.length === 0 ? (
              <div className="card text-sm text-uzhavan-muted">No resources listed for this category yet.</div>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {filteredResources.map((resItem) => (
                  <article key={resItem.id} className="card flex flex-col justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <img
                        src={resolveResourceImage(resItem.category, resItem.subcategory)}
                        alt={resItem.item_name}
                        className="h-16 w-20 rounded-lg object-cover border border-uzhavan-border shrink-0"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center justify-between gap-1.5">
                          <span className="text-[11px] font-semibold text-uzhavan-primary uppercase">
                            {resItem.ownership_type === 'fpo_shared' ? 'FPO Shared Pool' : 'Farmer Owned'}
                          </span>
                          <StatusBadge status={resItem.availability_status} />
                        </div>
                        <h3 className="text-sm font-semibold text-uzhavan-text mt-0.5">
                          {lang === 'ta' && resItem.item_name_ta ? resItem.item_name_ta : resItem.item_name}
                        </h3>
                        <p className="text-xs text-uzhavan-muted-strong mt-0.5">
                          {resItem.quantity_label} • {resItem.condition_status}
                        </p>
                      </div>
                    </div>
                    <div className="pt-2 border-t border-uzhavan-border flex items-center justify-between gap-2 text-xs">
                      <span className="text-uzhavan-muted truncate">{resItem.notes || resItem.subcategory}</span>
                      <button
                        type="button"
                        onClick={() => handleToggleResourceAvailability(resItem)}
                        className="btn-secondary py-1.5 px-3 text-xs min-h-[34px] shrink-0"
                      >
                        {resItem.availability_status === 'available' ? 'Mark In Use' : 'Mark Available'}
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <form onSubmit={handleAddResource} className="card space-y-4">
            <h2 className="text-sm font-semibold text-uzhavan-text flex items-center gap-2">
              <Plus className="h-4 w-4 text-uzhavan-primary" />
              <span>{lang === 'ta' ? 'புதிய விதை / கருவி சேர்க்க' : 'Add Seed, Input, Sprayer, Tractor or Irrigation Kit'}</span>
            </h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <select
                className="input-field"
                value={resourceForm.category}
                onChange={(e) => setResourceForm({ ...resourceForm, category: e.target.value })}
              >
                <option value="inputs">Seeds & Fertilizers</option>
                <option value="machinery">Sprayers & Tractors</option>
                <option value="irrigation">Irrigation Equipment</option>
              </select>
              <input
                required
                className="input-field"
                placeholder="Subcategory (seeds, fertilizer, sprayer, tractor, drip)"
                value={resourceForm.subcategory}
                onChange={(e) => setResourceForm({ ...resourceForm, subcategory: e.target.value })}
              />
              <input
                required
                className="input-field"
                placeholder="Item Name (e.g., Knapsack Sprayer)"
                value={resourceForm.item_name}
                onChange={(e) => setResourceForm({ ...resourceForm, item_name: e.target.value })}
              />
              <input
                className="input-field"
                placeholder="Tamil Name (Optional)"
                value={resourceForm.item_name_ta}
                onChange={(e) => setResourceForm({ ...resourceForm, item_name_ta: e.target.value })}
              />
              <input
                required
                className="input-field"
                placeholder="Quantity / Spec (e.g., 50 kg bag, 1 unit)"
                value={resourceForm.quantity_label}
                onChange={(e) => setResourceForm({ ...resourceForm, quantity_label: e.target.value })}
              />
              <select
                className="input-field"
                value={resourceForm.ownership_type}
                onChange={(e) => setResourceForm({ ...resourceForm, ownership_type: e.target.value })}
              >
                <option value="farmer_owned">Farmer Owned</option>
                <option value="rented">Rented</option>
                <option value="fpo_shared">FPO Shared Pool</option>
              </select>
            </div>
            <button type="submit" className="btn-primary">
              Save Farm Resource
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
