import React, { useRef, useState } from 'react';
import { BrowserMultiFormatReader } from '@zxing/browser';
import {
  ScanBarcode,
  Search,
  ShieldCheck,
  AlertTriangle,
  FlaskConical,
  MapPin,
  Bookmark,
  ExternalLink,
  QrCode,
  Camera,
  CheckCircle2,
  Sprout,
  Recycle,
  Scale,
} from 'lucide-react';
import {
  SAMPLE_PRODUCTS,
  INITIAL_COMPLAINTS,
  SURPLUS_LISTINGS,
  MANDI_PRICES,
  AGRI_WASTE_LISTINGS,
  GOV_SCHEMES,
} from '../data/nirvikarData';

function EpistemicBadge({ status }) {
  const styles = {
    VERIFIED: 'bg-sage-bg text-sage border-sage/30',
    UNVERIFIED: 'bg-amber-bg text-amber border-amber/30',
    UNAVAILABLE: 'bg-sandstone text-muted border-border',
    REPORTED: 'bg-crimson-bg text-crimson border-crimson/30',
  };
  return (
    <span
      className={`px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold border ${
        styles[status] || styles.UNAVAILABLE
      }`}
    >
      {status}
    </span>
  );
}

/* ========================================================================= */
/* MODULE 1: FOOD PRODUCT VERIFICATION & CONSUMER SAFETY                     */
/* ========================================================================= */
export function FoodTrustModule({ savedItems, onToggleSave, showToast }) {
  const [selectedId, setSelectedId] = useState('atta');
  const [searchQuery, setSearchQuery] = useState('');
  const [apiResults, setApiResults] = useState([]);
  const [apiSearchState, setApiSearchState] = useState('');
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState('');
  const [scannedProduct, setScannedProduct] = useState(null);
  const videoRef = useRef(null);
  const scanControlsRef = useRef(null);
  const [history, setHistory] = useState(['atta', 'paneer', 'turmeric']);

  const product = SAMPLE_PRODUCTS.find((p) => p.id === selectedId) || SAMPLE_PRODUCTS[0];

  const startBarcodeScan = async () => {
    setScanError('');
    setScannedProduct(null);
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error('Camera access requires HTTPS or localhost in a supported browser.');
      setScanning(true);
      await new Promise((resolve) => requestAnimationFrame(resolve));
      const reader = new BrowserMultiFormatReader();
      scanControlsRef.current = await reader.decodeFromVideoDevice(undefined, videoRef.current, async (result, _error, controls) => {
        scanControlsRef.current = controls;
        if (!result) return;
        const barcode = result.getText();
        controls.stop();
        setScanning(false);
        setSearchQuery(barcode);
        setApiSearchState(`Barcode ${barcode} scanned. Looking up product…`);
        try {
          const response = await fetch(`/api/products/${encodeURIComponent(barcode)}`);
          const payload = await response.json();
          if (!response.ok) throw new Error(payload.detail || 'Product not found.');
          setScannedProduct(payload);
          setApiSearchState('');
        } catch (err) {
          setScanError(`Scanned ${barcode}, but lookup failed: ${err.message}`);
        }
      });
    } catch (err) {
      setScanning(false);
      setScanError(err.name === 'NotAllowedError' ? 'Camera permission was denied. Allow camera access in your browser, then try again.' : `Camera unavailable: ${err.message}`);
    }
  };

  const stopBarcodeScan = () => {
    scanControlsRef.current?.stop();
    scanControlsRef.current = null;
    setScanning(false);
  };

  const selectProduct = (id) => {
    setSelectedId(id);
    setHistory((prev) => [id, ...prev.filter((item) => item !== id)]);
    const found = SAMPLE_PRODUCTS.find((p) => p.id === id);
    if (found) showToast(`Loaded verification dossier for ${found.name}`);
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    const q = searchQuery.trim();
    if (!q) return;
    setApiSearchState('Searching product database…');
    setApiResults([]);
    try {
      const response = await fetch(`/api/products/search?q=${encodeURIComponent(q)}`);
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || 'Product search failed.');
      setApiResults(payload.results || []);
      setApiSearchState(payload.results?.length ? '' : (payload.message || 'No products found.'));
    } catch (error) {
      setApiSearchState(`${error.message} Is the backend running on port 8000?`);
    }
    const localQuery = q.toLowerCase();
    const match = SAMPLE_PRODUCTS.find(
      (p) =>
        p.name.toLowerCase().includes(localQuery) ||
        p.fssaiNumber.includes(localQuery) ||
        p.batchNumber.toLowerCase().includes(localQuery) ||
        p.barcode.includes(localQuery)
    );
    if (match) {
      selectProduct(match.id);
    } else {
      showToast('No exact batch match in demo registry; showing closest record.');
    }
  };

  const isSaved = savedItems.some((s) => s.id === `prod-${product.id}`);

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-4">
        <div>
          <span className="px-3 py-1 rounded-full bg-apricot-light text-charcoal text-xs font-bold">
            MODULE 01 • FOOD TRUST
          </span>
          <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
            Food Product Verification &amp; Consumer Safety
          </h1>
          <p className="text-sm text-muted mt-1">
            Distinguishes Verified, Unverified, Unavailable &amp; Reported evidence—never assuming safety from a license alone.
          </p>
        </div>

        <button
          onClick={() =>
            onToggleSave({
              id: `prod-${product.id}`,
              type: 'Product Dossier',
              title: `${product.name} (${product.batchNumber})`,
            })
          }
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs font-semibold border ${
            isSaved
              ? 'bg-olive text-white border-olive'
              : 'bg-alabaster text-charcoal border-border hover:border-olive'
          }`}
        >
          <Bookmark className="w-3.5 h-3.5" />
          <span>{isSaved ? 'Saved Offline' : 'Save Dossier Offline'}</span>
        </button>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Left Column: Barcode Scanner Simulator & Search */}
        <div className="lg:col-span-4 space-y-4">
          <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-editorial font-bold text-lg text-charcoal">
                Barcode &amp; QR Scanner
              </h2>
              <button
                onClick={scanning ? stopBarcodeScan : startBarcodeScan}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-apricot text-white text-xs font-semibold"
              >
                <ScanBarcode className="w-3.5 h-3.5" /> {scanning ? 'Stop Scan' : 'Scan Barcode'}
              </button>
            </div>

            {scanning && <video ref={videoRef} className="w-full rounded-xl bg-black" autoPlay muted playsInline aria-label="Barcode camera preview" />}
      {scanError && <p role="alert" className="text-xs text-crimson">{scanError}</p>}
            {scannedProduct && <div className="rounded-xl bg-sage-bg border border-sage/30 p-3 text-xs space-y-1"><strong>{scannedProduct.name}</strong><p>{scannedProduct.brand_display} · {scannedProduct.barcode}</p><p>Nutrition data: {scannedProduct.nutrition?.completeness_status || 'unavailable'}</p></div>}

            {/* Optical Viewfinder */}
            <div className="relative rounded-2xl bg-linen border border-border p-4 overflow-hidden">
              <div className="animate-laser absolute left-3 right-3 h-0.5 bg-apricot pointer-events-none" />
              <span className="font-mono text-[11px] font-bold text-olive">
                {product.batchNumber} • EAN {product.barcode}
              </span>
              <p className="font-editorial font-bold text-base text-charcoal mt-1">
                {product.name}
              </p>
              <p className="font-mono text-xs text-muted mt-1">
                FSSAI: {product.fssaiNumber}
              </p>
            </div>

            {/* Manual Search */}
            <form onSubmit={handleSearch} className="flex gap-2">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search product, batch or FSSAI..."
                className="flex-1 bg-linen border border-border rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-olive"
              />
              <button
                type="submit"
                className="px-3.5 py-2 rounded-xl bg-olive text-white text-xs font-semibold inline-flex items-center gap-1"
              >
                <Search className="w-3.5 h-3.5" /> Check
              </button>
            </form>

            {(apiSearchState || apiResults.length > 0) && (
              <div className="rounded-xl border border-border bg-alabaster p-3 space-y-2">
                <p className="text-[11px] font-bold uppercase tracking-wider text-muted">Live product database</p>
                {apiSearchState && <p className="text-xs text-muted">{apiSearchState}</p>}
                {apiResults.map((item) => (
                  <a key={item.barcode} href={`http://localhost:8000/api/products/${encodeURIComponent(item.barcode)}`} target="_blank" rel="noreferrer" className="block rounded-lg bg-linen p-2 text-xs hover:ring-1 hover:ring-olive">
                    <strong>{item.name}</strong>
                    <span className="block text-muted">{[item.brand_display, item.barcode].filter(Boolean).join(' · ')}</span>
                  </a>
                ))}
              </div>
            )}

            {/* Sample Presets */}
            <div className="space-y-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-muted block">
                Sample Pantry Products (Click to Inspect)
              </span>
              {SAMPLE_PRODUCTS.map((item) => (
                <button
                  key={item.id}
                  onClick={() => selectProduct(item.id)}
                  className={`w-full text-left p-3 rounded-2xl border transition-all flex items-center justify-between gap-2 ${
                    selectedId === item.id
                      ? 'bg-sandstone border-olive'
                      : 'bg-linen border-border hover:border-apricot'
                  }`}
                >
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-charcoal truncate">{item.name}</p>
                    <p className="font-mono text-[10px] text-muted">{item.batchNumber}</p>
                  </div>
                  <EpistemicBadge status={item.labReport.status} />
                </button>
              ))}
            </div>

            {/* Verification History */}
            <div className="pt-2 border-t border-border">
              <span className="text-[11px] font-bold uppercase tracking-wider text-muted block mb-1.5">
                Recent Verification History
              </span>
              <div className="flex flex-wrap gap-1.5">
                {history.map((hid) => {
                  const hp = SAMPLE_PRODUCTS.find((p) => p.id === hid);
                  return (
                    <button
                      key={hid}
                      onClick={() => setSelectedId(hid)}
                      className="px-2.5 py-1 rounded-full bg-linen border border-border text-[11px] font-medium text-charcoal hover:border-olive"
                    >
                      {hp?.brand.split(' ')[0]} ({hp?.batchNumber.replace('BATCH ', '')})
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: 6 Distinct Verification Result Sections */}
        <div className="lg:col-span-8 space-y-4">
          {/* Epistemic Legend Banner */}
          <div className="bg-sandstone border border-border rounded-2xl p-3.5 flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-semibold text-charcoal">
              Data Confidence Legend:
            </span>
            <div className="flex flex-wrap gap-2">
              <EpistemicBadge status="VERIFIED" />
              <EpistemicBadge status="UNVERIFIED" />
              <EpistemicBadge status="UNAVAILABLE" />
              <EpistemicBadge status="REPORTED" />
            </div>
          </div>

          {/* 1. Regulatory Verification */}
          <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="font-editorial font-bold text-lg text-olive">
                1. Regulatory Verification (FSSAI FoSCoS)
              </h3>
              <EpistemicBadge status={product.fssaiStatus} />
            </div>
            <p className="font-mono text-xs text-charcoal">
              License: <strong>{product.fssaiNumber}</strong> • Brand: {product.brand}
            </p>
            <p className="text-xs text-muted">{product.fssaiNote}</p>
          </div>

          {/* 2. Product & Batch Information */}
          <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="font-editorial font-bold text-lg text-olive">
                2. Product &amp; Batch Information
              </h3>
              <span className="font-mono text-xs font-bold text-charcoal">
                {product.batchNumber}
              </span>
            </div>
            <div className="grid sm:grid-cols-3 gap-3 text-xs bg-linen p-3 rounded-2xl border border-border">
              <div>
                <span className="text-muted block">Manufactured</span>
                <strong className="font-mono text-charcoal">{product.mfgDate}</strong>
              </div>
              <div>
                <span className="text-muted block">Expiry / Best Before</span>
                <strong className="font-mono text-charcoal">{product.expiryDate}</strong>
              </div>
              <div>
                <span className="text-muted block">Manufacturer Unit</span>
                <strong className="text-charcoal">{product.manufacturer}</strong>
              </div>
            </div>
          </div>

          {/* 3. Laboratory Evidence */}
          <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2.5">
            <div className="flex items-center justify-between">
              <h3 className="font-editorial font-bold text-lg text-olive">
                3. Laboratory Evidence
              </h3>
              <EpistemicBadge status={product.labReport.status} />
            </div>
            <p className="font-mono text-xs text-muted">
              {product.labReport.labName} • Tested: {product.labReport.testDate}
            </p>
            <div className="space-y-1.5 text-xs bg-linen p-3.5 rounded-2xl border border-border">
              <p>
                <strong>Chemical Screen:</strong> {product.labReport.chemical}
              </p>
              <p>
                <strong>Biological Screen:</strong> {product.labReport.biological}
              </p>
              <p>
                <strong>Physical Screen:</strong> {product.labReport.physical}
              </p>
            </div>
          </div>

          {/* 4. Nutrition & Allergens */}
          <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2.5">
            <div className="flex items-center justify-between">
              <h3 className="font-editorial font-bold text-lg text-olive">
                4. Nutrition &amp; Allergen Profile (per {product.nutrition.serving})
              </h3>
              <EpistemicBadge status={product.nutrition.status} />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
              <div className="p-2.5 rounded-xl bg-linen border border-border">
                <span className="text-muted block">Energy</span>
                <strong className="font-mono">{product.nutrition.energy}</strong>
              </div>
              <div className="p-2.5 rounded-xl bg-linen border border-border">
                <span className="text-muted block">Protein</span>
                <strong className="font-mono">{product.nutrition.protein}</strong>
              </div>
              <div className="p-2.5 rounded-xl bg-linen border border-border">
                <span className="text-muted block">Sodium</span>
                <strong className="font-mono">{product.nutrition.sodium}</strong>
              </div>
              <div className="p-2.5 rounded-xl bg-linen border border-border">
                <span className="text-muted block">Carbs / Sugar</span>
                <strong className="font-mono">{product.nutrition.carbs}</strong>
              </div>
              <div className="p-2.5 rounded-xl bg-linen border border-border">
                <span className="text-muted block">Dietary Fiber</span>
                <strong className="font-mono">{product.nutrition.fiber}</strong>
              </div>
              <div className="p-2.5 rounded-xl bg-linen border border-border">
                <span className="text-muted block">Glycemic Index</span>
                <strong className="font-mono">{product.nutrition.glycemicIndex}</strong>
              </div>
            </div>
            <p className="text-xs text-charcoal">
              <strong>Ingredients:</strong> {product.ingredients}
            </p>
            <p className="text-xs text-amber font-semibold">
              <strong>Allergens:</strong> {product.allergens}
            </p>
          </div>

          {/* 5 & 6. Recall Information + Origin & Traceability */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="font-editorial font-bold text-base text-olive">
                  5. Recall &amp; Safety Warnings
                </h3>
                <EpistemicBadge status={product.recalls.status} />
              </div>
              <p className="text-xs text-charcoal leading-relaxed">
                {product.recalls.summary}
              </p>
            </div>

            <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="font-editorial font-bold text-base text-olive">
                  6. Origin &amp; Traceability
                </h3>
                <EpistemicBadge status={product.originTrace.status} />
              </div>
              <p className="text-xs font-semibold text-charcoal">
                {product.originTrace.farmCluster} ({product.originTrace.distanceKm} km)
              </p>
              <p className="text-xs text-muted leading-relaxed">
                {product.originTrace.transitNote}
              </p>
            </div>
          </div>

          {/* Sustainable Local Swap Recommendation */}
          {product.swap && (
            <div className="bg-sage-bg border border-sage/40 rounded-3xl p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <span className="px-2.5 py-0.5 rounded-full bg-sage text-white text-[10px] font-bold uppercase">
                  Sustainable &amp; Verified Swap
                </span>
                <h4 className="font-editorial font-bold text-lg text-charcoal mt-1">
                  {product.swap.name} ({product.swap.distanceKm} km away)
                </h4>
                <p className="text-xs text-charcoal/85 mt-0.5">{product.swap.reason}</p>
              </div>
              <button
                onClick={() => selectProduct('atta')}
                className="px-4 py-2 rounded-full bg-sage text-white text-xs font-semibold"
              >
                Inspect Verified Benchmark
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 2: FOOD SAFETY COMPLAINTS & GOVERNMENT SURVEILLANCE                */
/* ========================================================================= */
export function SafetyRadarModule({ showToast }) {
  const [complaints, setComplaints] = useState(INITIAL_COMPLAINTS);
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [form, setForm] = useState({
    category: 'Suspected Adulteration',
    product: '',
    ward: 'JP Nagar, Bengaluru (560078)',
    notes: '',
    photoName: 'batch_evidence_01.jpg',
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!form.product.trim()) return;
    const newId = `NVK-2026-${Math.floor(850 + Math.random() * 140)}`;
    const entry = {
      id: newId,
      category: form.category,
      product: form.product,
      ward: form.ward,
      date: '05 Dec 2026 (Just now)',
      status: 'Logged — Officer Assigned',
      evidence: `${form.photoName} + GPS Coordinates`,
      notes: form.notes || 'Citizen submission via NIRVIKAR Safety Radar.',
    };
    setComplaints([entry, ...complaints]);
    setForm({ ...form, product: '', notes: '' });
    showToast(`Complaint submitted! Tracking ID: ${newId}`);
  };

  const advanceStatus = (id) => {
    const order = ['Logged — Officer Assigned', 'Sample Collected', 'Lab Analysis', 'Action Taken'];
    setComplaints((prev) =>
      prev.map((c) => {
        if (c.id !== id) return c;
        const idx = order.indexOf(c.status);
        const next = order[(idx + 1) % order.length];
        return { ...c, status: next };
      })
    );
    showToast(`Updated resolution workflow for ${id}`);
  };

  const visibleComplaints =
    categoryFilter === 'All'
      ? complaints
      : complaints.filter((c) => c.category === categoryFilter);

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-crimson-bg text-crimson text-xs font-bold">
          MODULE 02 • SAFETY RADAR
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Public Food Safety Reporting &amp; Government Surveillance
        </h1>
        <p className="text-sm text-muted mt-1">
          Submit photo-backed food safety complaints with instant tracking IDs and monitor regulator resolution workflows.
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Left: Public Reporting Portal */}
        <div className="lg:col-span-5 bg-alabaster border border-border rounded-3xl p-5 space-y-4">
          <h2 className="font-editorial font-bold text-xl text-olive">
            Report Food Safety Incident
          </h2>
          <form onSubmit={handleSubmit} className="space-y-3 text-xs">
            <div>
              <label className="font-bold text-charcoal block mb-1">Complaint Category</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full bg-linen border border-border rounded-xl px-3 py-2 font-medium"
              >
                <option>Suspected Adulteration</option>
                <option>Suspected Food Poisoning</option>
                <option>Expired / Tampered Label</option>
                <option>Unhygienic Storage / Cold-Chain Breach</option>
              </select>
            </div>

            <div>
              <label className="font-bold text-charcoal block mb-1">Product / Vendor Name &amp; Batch</label>
              <input
                type="text"
                required
                value={form.product}
                onChange={(e) => setForm({ ...form, product: e.target.value })}
                placeholder="e.g., Loose Turmeric / Batch #TM-112"
                className="w-full bg-linen border border-border rounded-xl px-3 py-2"
              />
            </div>

            <div>
              <label className="font-bold text-charcoal block mb-1">Incident Location / Ward</label>
              <div className="flex items-center gap-2 bg-linen border border-border rounded-xl px-3 py-2">
                <MapPin className="w-4 h-4 text-apricot shrink-0" />
                <input
                  type="text"
                  value={form.ward}
                  onChange={(e) => setForm({ ...form, ward: e.target.value })}
                  className="w-full bg-transparent focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="font-bold text-charcoal block mb-1">Supporting Photo Evidence</label>
              <div className="flex items-center justify-between bg-linen border border-dashed border-olive rounded-xl px-3 py-2.5">
                <span className="inline-flex items-center gap-1.5 text-muted">
                  <Camera className="w-4 h-4 text-olive" /> {form.photoName}
                </span>
                <span className="font-mono text-[10px] font-bold text-sage">GPS TAGGED</span>
              </div>
            </div>

            <div>
              <label className="font-bold text-charcoal block mb-1">Incident Details</label>
              <textarea
                rows={3}
                value={form.notes}
                onChange={(e) => setForm({ ...form, notes: e.target.value })}
                placeholder="Describe symptoms, packaging defects, or lab concerns..."
                className="w-full bg-linen border border-border rounded-xl px-3 py-2"
              />
            </div>

            <button
              type="submit"
              className="w-full py-2.5 rounded-full bg-apricot text-white font-bold text-xs shadow-xs"
            >
              Submit Report &amp; Generate Tracking ID
            </button>
          </form>
        </div>

        {/* Right: Government Surveillance Map & Complaint Workflow */}
        <div className="lg:col-span-7 space-y-4">
          {/* Geographic Surveillance Heatmap Card */}
          <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-editorial font-bold text-xl text-olive">
                Government Officer Surveillance Map
              </h2>
              <span className="font-mono text-[11px] font-bold px-2.5 py-1 rounded-full bg-crimson-bg text-crimson">
                3 ACTIVE CLUSTERS
              </span>
            </div>

            {/* Stylized Interactive Ward Map */}
            <div className="relative h-48 rounded-2xl bg-sandstone border border-border overflow-hidden p-4 flex flex-col justify-between">
              <div className="grid grid-cols-3 gap-2 z-10">
                <div className="bg-alabaster/95 border border-crimson/40 rounded-xl p-2.5 text-xs">
                  <span className="font-bold text-crimson block">South Zone (560078)</span>
                  <span className="text-muted text-[11px]">Adulteration &amp; Recall Alert</span>
                </div>
                <div className="bg-alabaster/95 border border-amber/40 rounded-xl p-2.5 text-xs">
                  <span className="font-bold text-amber block">East Zone (560066)</span>
                  <span className="text-muted text-[11px]">2 Food Poisoning Reports</span>
                </div>
                <div className="bg-alabaster/95 border border-sage/40 rounded-xl p-2.5 text-xs">
                  <span className="font-bold text-sage block">North Zone (560058)</span>
                  <span className="text-muted text-[11px]">Inspection Resolved</span>
                </div>
              </div>
              <p className="text-[11px] font-mono text-charcoal bg-alabaster/90 px-3 py-1 rounded-full self-start border border-border">
                Surveillance Stats: {complaints.length} Total Logged • Avg Response SLA: 14.5 hrs
              </p>
            </div>
          </div>

          {/* Filterable Complaint History & Officer Resolution Workflow */}
          <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-editorial font-bold text-lg text-charcoal">
                Complaint Tracking &amp; Resolution Workflow
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {['All', 'Suspected Adulteration', 'Suspected Food Poisoning'].map((cat) => (
                  <button
                    key={cat}
                    onClick={() => setCategoryFilter(cat)}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
                      categoryFilter === cat
                        ? 'bg-olive text-white border-olive'
                        : 'bg-linen text-charcoal border-border'
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-3">
              {visibleComplaints.map((c) => (
                <div
                  key={c.id}
                  className="bg-linen border border-border rounded-2xl p-3.5 space-y-2 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono font-bold text-olive">{c.id}</span>
                    <span className="px-2.5 py-0.5 rounded-full bg-amber-bg text-amber font-bold text-[11px]">
                      {c.status}
                    </span>
                  </div>
                  <p className="font-bold text-charcoal">
                    {c.product} — <span className="text-muted font-normal">{c.category}</span>
                  </p>
                  <p className="text-muted">{c.notes}</p>
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-border">
                    <span className="text-[11px] text-muted">
                      {c.ward} • {c.evidence}
                    </span>
                    <button
                      onClick={() => advanceStatus(c.id)}
                      className="px-3 py-1 rounded-full bg-olive text-white text-[11px] font-semibold"
                    >
                      Advance Officer Stage →
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 3: SMART FOOD WASTE RECOVERY & REDISTRIBUTION                      */
/* ========================================================================= */
export function FoodRescueModule({ showToast }) {
  const [listings, setListings] = useState(SURPLUS_LISTINGS);
  const [donorForm, setDonorForm] = useState({
    donor: 'GreenLeaf Community Hostel',
    foodItem: '',
    quantity: '',
    safeUntil: '20:00 IST Today',
    isEdible: true,
  });

  const handlePublish = (e) => {
    e.preventDefault();
    if (!donorForm.foodItem.trim()) return;
    const newItem = {
      id: `RES-${Math.floor(200 + Math.random() * 700)}`,
      donor: donorForm.donor,
      donorType: 'Verified Donor',
      foodItem: donorForm.foodItem,
      category: donorForm.isEdible ? 'Cooked Surplus' : 'Unsuitable -> Compost/Biogas',
      quantity: donorForm.quantity || '25 Meals',
      prepTime: 'Just logged',
      safeUntil: donorForm.safeUntil,
      hygieneStatus: donorForm.isEdible
        ? 'Edible — Eligibility Passed'
        : 'Unsuitable for Plates -> Composting',
      isEdible: donorForm.isEdible,
      distanceKm: 1.2,
      claimedBy: null,
      custodyCode: `NVK-${Math.floor(1000 + Math.random() * 8999)}-QR`,
    };
    setListings([newItem, ...listings]);
    setDonorForm({ ...donorForm, foodItem: '', quantity: '' });
    showToast('Surplus batch listed with safety eligibility check!');
  };

  const claimBatch = (id) => {
    setListings((prev) =>
      prev.map((item) =>
        item.id === id ? { ...item, claimedBy: 'Asha Community Kitchen (NGO)' } : item
      )
    );
    showToast('Batch matched! QR Collection Custody Pass generated.');
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-sage-bg text-sage text-xs font-bold">
          MODULE 03 • FOOD RESCUE
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Smart Food Waste Recovery &amp; Redistribution
        </h1>
        <p className="text-sm text-muted mt-1">
          Matches safe edible surplus to NGOs with QR collection confirmation while routing spoiled waste to composting &amp; biogas.
        </p>
      </div>

      {/* Edible vs Unsuitable Triage Banner */}
      <div className="grid md:grid-cols-2 gap-4">
        <div className="bg-sage-bg border border-sage/30 rounded-2xl p-4">
          <h3 className="font-editorial font-bold text-base text-sage">
            Stream A: Edible Human Surplus Redistribution
          </h3>
          <p className="text-xs text-charcoal mt-1">
            Passes prep-time, hygiene &amp; temperature eligibility checks → Matched to verified NGOs &amp; shelters with QR pickup confirmation.
          </p>
        </div>
        <div className="bg-amber-bg border border-amber/30 rounded-2xl p-4">
          <h3 className="font-editorial font-bold text-base text-amber">
            Stream B: Unsuitable / Spoiled Waste Recovery
          </h3>
          <p className="text-xs text-charcoal mt-1">
            Excluded from human plates → Routed directly to municipal composting and biogas plants.
          </p>
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Left: Donor Surplus Registration Form */}
        <div className="lg:col-span-4 bg-alabaster border border-border rounded-3xl p-5 space-y-4">
          <h2 className="font-editorial font-bold text-lg text-olive">
            List Surplus Food Batch
          </h2>
          <form onSubmit={handlePublish} className="space-y-3 text-xs">
            <div>
              <label className="font-bold block mb-1">Registered Donor Name</label>
              <input
                type="text"
                value={donorForm.donor}
                onChange={(e) => setDonorForm({ ...donorForm, donor: e.target.value })}
                className="w-full bg-linen border border-border rounded-xl px-3 py-2"
              />
            </div>
            <div>
              <label className="font-bold block mb-1">Food Item &amp; Category</label>
              <input
                type="text"
                required
                value={donorForm.foodItem}
                onChange={(e) => setDonorForm({ ...donorForm, foodItem: e.target.value })}
                placeholder="e.g., 35 Steamed Idli & Sambar Packs"
                className="w-full bg-linen border border-border rounded-xl px-3 py-2"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="font-bold block mb-1">Quantity</label>
                <input
                  type="text"
                  value={donorForm.quantity}
                  onChange={(e) => setDonorForm({ ...donorForm, quantity: e.target.value })}
                  placeholder="35 Meals / 12 kg"
                  className="w-full bg-linen border border-border rounded-xl px-3 py-2"
                />
              </div>
              <div>
                <label className="font-bold block mb-1">Safe Expiry Window</label>
                <input
                  type="text"
                  value={donorForm.safeUntil}
                  onChange={(e) => setDonorForm({ ...donorForm, safeUntil: e.target.value })}
                  className="w-full bg-linen border border-border rounded-xl px-3 py-2"
                />
              </div>
            </div>
            <div>
              <label className="font-bold block mb-1">Safety Eligibility Triage</label>
              <select
                value={donorForm.isEdible ? 'edible' : 'compost'}
                onChange={(e) =>
                  setDonorForm({ ...donorForm, isEdible: e.target.value === 'edible' })
                }
                className="w-full bg-linen border border-border rounded-xl px-3 py-2"
              >
                <option value="edible">Edible Surplus (Suitable for NGO Redistribution)</option>
                <option value="compost">Unsuitable for Human Use (Compost / Biogas Only)</option>
              </select>
            </div>
            <button
              type="submit"
              className="w-full py-2.5 rounded-full bg-olive text-white font-bold text-xs"
            >
              Publish Surplus Listing
            </button>
          </form>
        </div>

        {/* Right: Nearby Donation Discovery & QR Collection Confirmation */}
        <div className="lg:col-span-8 space-y-3">
          {listings.map((item) => (
            <div
              key={item.id}
              className="bg-alabaster border border-border rounded-3xl p-5 flex flex-wrap items-center justify-between gap-4"
            >
              <div className="space-y-1.5 max-w-xl">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
                      item.isEdible ? 'bg-sage-bg text-sage' : 'bg-amber-bg text-amber'
                    }`}
                  >
                    {item.hygieneStatus}
                  </span>
                  <span className="font-mono text-[11px] text-muted">
                    {item.distanceKm} km away • Safe until {item.safeUntil}
                  </span>
                </div>
                <h3 className="font-editorial font-bold text-lg text-charcoal">
                  {item.foodItem}
                </h3>
                <p className="text-xs text-muted">
                  Donor: <strong>{item.donor}</strong> ({item.donorType}) • Qty: {item.quantity}
                </p>
              </div>

              <div className="shrink-0">
                {item.claimedBy ? (
                  <div className="bg-linen border border-olive rounded-2xl p-3 text-xs space-y-1">
                    <div className="flex items-center gap-1.5 font-bold text-olive">
                      <QrCode className="w-4 h-4" />
                      <span>QR Custody: {item.custodyCode}</span>
                    </div>
                    <p className="text-[11px] text-muted">Matched to: {item.claimedBy}</p>
                  </div>
                ) : (
                  <button
                    onClick={() => claimBatch(item.id)}
                    className="px-4 py-2.5 rounded-full bg-apricot text-white text-xs font-bold shadow-xs"
                  >
                    Claim &amp; Generate QR Pass
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 4: FARMER SUPPORT & AGRICULTURAL WASTE RECOVERY                    */
/* ========================================================================= */
export function FarmerSupportModule({ showToast }) {
  const [crops, setCrops] = useState([
    { id: 'c1', crop: 'Rainfed Finger Millet (Ragi)', qty: '45 Quintals', price: '₹3,840 / qtl', buyer: 'Open for Institutional Bids' },
    { id: 'c2', crop: 'Organic Lakadong Turmeric', qty: '18 Quintals', price: '₹14,200 / qtl', buyer: 'Matched: Mysuru Spice FPO' },
  ]);
  const [cropName, setCropName] = useState('');
  const [cropQty, setCropQty] = useState('');

  const addCrop = (e) => {
    e.preventDefault();
    if (!cropName.trim()) return;
    setCrops([
      {
        id: `c-${Date.now()}`,
        crop: cropName,
        qty: cropQty || '20 Quintals',
        price: 'e-NAM Spot Linked',
        buyer: 'Listed for Direct Buyers',
      },
      ...crops,
    ]);
    setCropName('');
    setCropQty('');
    showToast('Produce listed on NIRVIKAR Farmer Marketplace!');
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-sage-bg text-sage text-xs font-bold">
          MODULE 04 • AGRICULTURE
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Farmer Support &amp; Agricultural Waste Recovery
        </h1>
        <p className="text-sm text-muted mt-1">
          Live mandi price discovery, direct institutional buyer connections, soil advisories &amp; circular crop-waste monetization.
        </p>
      </div>

      {/* Live Mandi Price Ticker */}
      <div className="bg-sandstone border border-border rounded-3xl p-5">
        <h2 className="font-editorial font-bold text-lg text-olive mb-3">
          Live APMC &amp; e-NAM Mandi Price Board
        </h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {MANDI_PRICES.map((m) => (
            <div key={m.crop} className="bg-alabaster border border-border rounded-2xl p-3.5">
              <span className="text-[11px] text-muted block">{m.mandi}</span>
              <strong className="text-sm text-charcoal block mt-0.5">{m.crop}</strong>
              <div className="flex items-center justify-between mt-2">
                <span className="font-mono font-bold text-olive text-sm">{m.price}</span>
                <span className="px-2 py-0.5 rounded-full bg-sage-bg text-sage font-mono text-[11px] font-bold">
                  {m.trend}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Crop Listings & Direct Buyer Connection */}
        <div className="lg:col-span-6 bg-alabaster border border-border rounded-3xl p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Sprout className="w-5 h-5 text-sage" />
            <h2 className="font-editorial font-bold text-xl text-olive">
              Crop &amp; Produce Listings
            </h2>
          </div>

          <form onSubmit={addCrop} className="flex flex-wrap gap-2 text-xs">
            <input
              type="text"
              value={cropName}
              onChange={(e) => setCropName(e.target.value)}
              placeholder="Crop / Variety (e.g., Red Lentil)"
              className="flex-1 bg-linen border border-border rounded-xl px-3 py-2"
            />
            <input
              type="text"
              value={cropQty}
              onChange={(e) => setCropQty(e.target.value)}
              placeholder="Qty (e.g., 25 Quintals)"
              className="w-36 bg-linen border border-border rounded-xl px-3 py-2"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-olive text-white font-semibold"
            >
              + List Produce
            </button>
          </form>

          <div className="space-y-2.5">
            {crops.map((c) => (
              <div
                key={c.id}
                className="bg-linen border border-border rounded-2xl p-3.5 flex items-center justify-between gap-3 text-xs"
              >
                <div>
                  <strong className="text-charcoal text-sm block">{c.crop}</strong>
                  <span className="text-muted">
                    Volume: {c.qty} • Rate: {c.price}
                  </span>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-sage-bg text-sage font-semibold text-[11px]">
                  {c.buyer}
                </span>
              </div>
            ))}
          </div>

          <div className="p-3.5 rounded-2xl bg-linen border border-border text-xs">
            <strong className="text-olive block">Soil &amp; Crop Advisory (Soil Health Card Linked):</strong>
            <span className="text-muted">
              Anekal–Mandya Red Loam Zone: Apply vermicompost + bio-fertilizer before Rabi sowing to boost organic carbon.
            </span>
          </div>
        </div>

        {/* Agricultural Waste & By-Product Recovery */}
        <div className="lg:col-span-6 bg-alabaster border border-border rounded-3xl p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Recycle className="w-5 h-5 text-apricot" />
            <h2 className="font-editorial font-bold text-xl text-olive">
              Agricultural Waste &amp; Biogas Recovery
            </h2>
          </div>
          <p className="text-xs text-muted">
            Convert paddy husk, crop residue, and approved agricultural by-products into composting and biogas revenue.
          </p>

          <div className="space-y-3">
            {AGRI_WASTE_LISTINGS.map((w) => (
              <div
                key={w.id}
                className="bg-linen border border-border rounded-2xl p-4 space-y-1.5 text-xs"
              >
                <div className="flex items-center justify-between">
                  <strong className="text-charcoal text-sm">{w.material}</strong>
                  <span className="font-mono font-bold text-sage">{w.rate}</span>
                </div>
                <p className="text-muted">
                  Grower: {w.farmer} → <strong>{w.route}</strong>
                </p>
                <p className="text-olive font-medium">{w.benefit}</p>
                <button
                  onClick={() => showToast(`Pickup request sent to ${w.route}`)}
                  className="mt-1 px-3.5 py-1.5 rounded-full bg-apricot text-white font-semibold text-[11px]"
                >
                  Schedule By-Product Collection
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 5: GOVERNMENT SCHEMES & PUBLIC WELFARE SERVICES                    */
/* ========================================================================= */
export function PublicWelfareModule({ savedItems, onToggleSave }) {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');

  const filtered = GOV_SCHEMES.filter((s) => {
    const matchesCat = category === 'All' || s.category === category;
    const matchesQuery =
      s.name.toLowerCase().includes(search.toLowerCase()) ||
      s.benefit.toLowerCase().includes(search.toLowerCase());
    return matchesCat && matchesQuery;
  });

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4 flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="px-3 py-1 rounded-full bg-amber-bg text-amber text-xs font-bold">
            MODULE 05 • PUBLIC SERVICES
          </span>
          <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
            Government Schemes &amp; Public Welfare Discovery
          </h1>
          <p className="text-sm text-muted mt-1">
            Official eligibility, required documents &amp; direct application links for 12+ schemes. NIRVIKAR never pretends to approve applications directly.
          </p>
        </div>
      </div>

      {/* Search & Beneficiary Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-alabaster border border-border rounded-2xl p-3.5">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search PM-KISAN, ONORC, POSHAN, Soil Health Card..."
          className="flex-1 min-w-[220px] bg-linen border border-border rounded-xl px-3.5 py-2 text-xs"
        />
        <div className="flex flex-wrap gap-1.5">
          {['All', 'Farmer', 'Consumer', 'Student', 'Organisation'].map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold border ${
                category === cat
                  ? 'bg-olive text-white border-olive'
                  : 'bg-linen text-charcoal border-border'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Schemes Grid */}
      <div className="grid md:grid-cols-2 gap-4">
        {filtered.map((scheme) => {
          const isSaved = savedItems.some((i) => i.id === `scheme-${scheme.id}`);
          return (
            <div
              key={scheme.id}
              className="bg-alabaster border border-border rounded-3xl p-5 flex flex-col justify-between space-y-3"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="px-2.5 py-0.5 rounded-full bg-sandstone text-charcoal text-[11px] font-bold">
                    {scheme.category}
                  </span>
                  <button
                    onClick={() =>
                      onToggleSave({
                        id: `scheme-${scheme.id}`,
                        type: 'Govt Scheme',
                        title: scheme.name,
                      })
                    }
                    className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
                      isSaved
                        ? 'bg-olive text-white border-olive'
                        : 'bg-linen text-charcoal border-border'
                    }`}
                  >
                    <Bookmark className="w-3 h-3" /> {isSaved ? 'Saved' : 'Save'}
                  </button>
                </div>

                <h3 className="font-editorial font-bold text-lg text-olive">
                  {scheme.name}
                </h3>
                <p className="text-xs text-charcoal leading-relaxed">{scheme.benefit}</p>

                <div className="bg-linen border border-border rounded-2xl p-3 space-y-1 text-xs">
                  <p>
                    <strong>Eligibility:</strong> {scheme.eligibility}
                  </p>
                  <p>
                    <strong>Required Documents:</strong> {scheme.documents}
                  </p>
                  <p className="font-mono text-[11px] text-muted">
                    Window: {scheme.deadline}
                  </p>
                </div>
              </div>

              <a
                href={scheme.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center justify-center gap-1.5 w-full py-2.5 rounded-full bg-olive hover:bg-olive-dark text-white text-xs font-semibold"
              >
                <span>Open Official Government Portal</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          );
        })}
      </div>
    </div>
  );
}
