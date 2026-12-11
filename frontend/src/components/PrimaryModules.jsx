import React, { useEffect, useRef, useState } from 'react';
import { BrowserMultiFormatReader } from '@zxing/browser';
import { Capacitor } from '@capacitor/core';
import { BarcodeFormat as MlKitBarcodeFormat, BarcodeScanner, LensFacing, Resolution } from '@capacitor-mlkit/barcode-scanning';
import {
  ScanBarcode,
  Search,
  ShieldCheck,
  AlertTriangle,
  FlaskConical,
  MapPin,
  Bookmark,
  ExternalLink,
  Camera,
  CheckCircle2,
  Sprout,
  Recycle,
  Scale,
  Mic,
  Square,
} from 'lucide-react';
import {
  SAMPLE_PRODUCTS,
  INITIAL_COMPLAINTS,
  MANDI_PRICES,
  AGRI_WASTE_LISTINGS,
  GOV_SCHEMES,
} from '../data/nirvikarData';

// Browser deployments use same-origin Vercel service rewrites. Native shells need an explicit API host.
const PRODUCT_API_BASE = Capacitor.isNativePlatform()
  ? (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
  : '';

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

function trustifiedValue(value) {
  if (value == null || value === '') return '—';
  const text = typeof value === 'object' ? JSON.stringify(value) : String(value);
  return text.length > 240 ? `${text.slice(0, 237)}…` : text;
}

function trustifiedFieldLabel(value) {
  return value.replace(/[_-]+/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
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
  const [scannedNutrition, setScannedNutrition] = useState(null);
  const [trustifiedState, setTrustifiedState] = useState({ status: 'idle', products: [], message: '' });
  const [decodedBarcode, setDecodedBarcode] = useState('');
  const videoRef = useRef(null);
  const scanControlsRef = useRef(null);
  const nativeScanListenerRef = useRef(null);
  const nativeScanErrorListenerRef = useRef(null);
  const barcodeHandledRef = useRef(false);
  const [history, setHistory] = useState(['atta', 'paneer', 'turmeric']);

  const product = SAMPLE_PRODUCTS.find((p) => p.id === selectedId) || SAMPLE_PRODUCTS[0];

  useEffect(() => {
    const query = scannedProduct?.name?.trim().slice(0, 120);
    if (!query) {
      setTrustifiedState({ status: 'idle', products: [], message: '' });
      return undefined;
    }

    const controller = new AbortController();
    setTrustifiedState({ status: 'loading', products: [], message: '' });
    fetch(`${PRODUCT_API_BASE}/api/trustified/search?q=${encodeURIComponent(query)}`, { signal: controller.signal })
      .then(async (response) => {
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) {
          const error = new Error(payload.detail || `Trustified lookup failed (${response.status}).`);
          error.status = response.status;
          throw error;
        }
        setTrustifiedState({ status: 'ready', products: payload.products || [], message: '' });
      })
      .catch((error) => {
        if (error.name === 'AbortError') return;
        setTrustifiedState({
          status: error.status === 503 ? 'unavailable' : 'error',
          products: [],
          message: error.message,
        });
      });
    return () => controller.abort();
  }, [scannedProduct]);

  const startBarcodeScan = async () => {
    setScanError('');
    setScannedProduct(null);
    setDecodedBarcode('');
    barcodeHandledRef.current = false;
    if (Capacitor.isNativePlatform()) {
      startNativeBarcodeScan();
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setScanError('Camera access requires HTTPS or localhost in a supported browser.');
      return;
    }
    setScanning(true);
    await new Promise((resolve) => requestAnimationFrame(resolve));
    try {
      const reader = new BrowserMultiFormatReader();
      scanControlsRef.current = await reader.decodeFromVideoDevice(undefined, videoRef.current, (result, _error, controls) => {
        if (controls) scanControlsRef.current = controls;
        if (!result || barcodeHandledRef.current) return;
        const barcode = result.getText().trim();
        controls?.stop();
        scanControlsRef.current = null;
        void handleDecodedBarcode(barcode);
      });
    } catch (err) {
      setScanning(false);
      setScanError(err.name === 'NotAllowedError' ? 'Camera permission was denied. Allow camera access, then try again.' : `Could not start barcode scanner: ${err.message}`);
    }
  };

  const handleDecodedBarcode = async (barcode) => {
    if (barcodeHandledRef.current) return;
    barcodeHandledRef.current = true;
    setScanError('');
    setScannedNutrition(null);
    setDecodedBarcode(barcode);
    setSearchQuery(barcode);
    setApiSearchState('Barcode decoded. Checking the product database…');
    setScanning(false);
    if (Capacitor.isNativePlatform()) {
      await BarcodeScanner.stopScan().catch(() => {});
      await nativeScanListenerRef.current?.remove();
      await nativeScanErrorListenerRef.current?.remove();
      nativeScanListenerRef.current = null;
      nativeScanErrorListenerRef.current = null;
      document.body.classList.remove('barcode-scanner-active');
    }
    try {
      const response = await fetch(`${PRODUCT_API_BASE}/api/products/${encodeURIComponent(barcode)}`);
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || `Lookup failed (${response.status}).`);
      setScannedProduct(payload);
      const nutritionResponse = await fetch(`${PRODUCT_API_BASE}/api/products/${encodeURIComponent(barcode)}/nutrition`).catch(() => null);
      if (nutritionResponse?.ok) setScannedNutrition(await nutritionResponse.json());
      setScanError('');
      setApiSearchState('');
    } catch (err) {
      setApiSearchState('');
      setScanError(`Barcode ${barcode} was read, but product lookup failed: ${err.message}`);
    }
  };

  const startNativeBarcodeScan = async () => {
    setScanning(true);
    document.body.classList.add('barcode-scanner-active');
    try {
      const permission = await BarcodeScanner.requestPermissions();
      if (permission.camera !== 'granted') throw new Error('Camera permission was not granted. Enable it in Android app settings and try again.');
      nativeScanListenerRef.current = await BarcodeScanner.addListener('barcodesScanned', ({ barcodes }) => {
        const value = barcodes.find((item) => item.rawValue)?.rawValue;
        if (value) void handleDecodedBarcode(value);
      });
      nativeScanErrorListenerRef.current = await BarcodeScanner.addListener('scanError', ({ message }) => {
        setScanError(message || 'The camera could not read this barcode. Try again with better lighting.');
      });
      await BarcodeScanner.startScan({
        formats: [
          MlKitBarcodeFormat.Ean13,
          MlKitBarcodeFormat.Ean8,
          MlKitBarcodeFormat.UpcA,
          MlKitBarcodeFormat.UpcE,
          MlKitBarcodeFormat.QrCode,
        ],
        lensFacing: LensFacing.Back,
        resolution: Resolution['1280x720'],
      });
    } catch (err) {
      await BarcodeScanner.stopScan().catch(() => {});
      await nativeScanListenerRef.current?.remove().catch(() => {});
      await nativeScanErrorListenerRef.current?.remove().catch(() => {});
      nativeScanListenerRef.current = null;
      nativeScanErrorListenerRef.current = null;
      document.body.classList.remove('barcode-scanner-active');
      setScanning(false);
      setScanError(err.message || 'Could not start the native barcode scanner.');
    }
  };

  const stopBarcodeScan = async () => {
    scanControlsRef.current?.stop();
    scanControlsRef.current = null;
    if (Capacitor.isNativePlatform()) {
      await BarcodeScanner.stopScan().catch(() => {});
      await nativeScanListenerRef.current?.remove();
      await nativeScanErrorListenerRef.current?.remove();
      nativeScanListenerRef.current = null;
      nativeScanErrorListenerRef.current = null;
      document.body.classList.remove('barcode-scanner-active');
    }
    setScanning(false);
  };

  useEffect(() => () => {
    scanControlsRef.current?.stop();
    scanControlsRef.current = null;
    if (Capacitor.isNativePlatform()) {
      document.body.classList.remove('barcode-scanner-active');
      void BarcodeScanner.stopScan().catch(() => {});
      void nativeScanListenerRef.current?.remove();
      void nativeScanErrorListenerRef.current?.remove();
      nativeScanListenerRef.current = null;
      nativeScanErrorListenerRef.current = null;
    }
  }, []);

  const selectProduct = (id) => {
    setScannedProduct(null);
    setScannedNutrition(null);
    setDecodedBarcode('');
    setScanError('');
    setSelectedId(id);
    setHistory((prev) => [id, ...prev.filter((item) => item !== id)]);
    const found = SAMPLE_PRODUCTS.find((p) => p.id === id);
    if (found) showToast(`Loaded verification dossier for ${found.name}`);
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    const q = searchQuery.trim();
    if (!q) return;
    if (/^\d{8,14}$/.test(q)) {
      barcodeHandledRef.current = false;
      setScanError('');
      setDecodedBarcode(q);
      await handleDecodedBarcode(q);
      return;
    }
    setScannedProduct(null);
    setScannedNutrition(null);
    setDecodedBarcode('');
    setScanError('');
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

  const nutrientLabel = (key) => {
    const item = scannedProduct?.nutrition?.[key];
    return item?.available && item.value !== null ? `${item.value} ${item.unit}` : 'Not listed';
  };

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

            {scanning && <p className="text-xs text-muted">Point the rear camera at the barcode. Hold steady, keep the full barcode in view, and avoid glare.</p>}

            {scanning && !Capacitor.isNativePlatform() && <video ref={videoRef} className="w-full aspect-video rounded-xl bg-black object-cover" autoPlay muted playsInline aria-label="Barcode camera preview" />}
            {scanning && Capacitor.isNativePlatform() && <div className="barcode-scanner-modal"><div className="rounded-2xl border border-white/50 bg-black/40 px-5 py-4 text-center text-white backdrop-blur-sm"><p className="text-base font-bold">Scan a product barcode</p><p className="mt-1 text-xs">Center an EAN-13, EAN-8, UPC, or QR code in the camera view.</p><button type="button" onClick={stopBarcodeScan} className="mt-3 rounded-full bg-white px-4 py-2 text-sm font-semibold text-charcoal">Cancel</button></div></div>}
            {decodedBarcode && <p className="rounded-xl bg-sage-bg border border-sage/30 p-3 text-xs">Barcode read: <strong className="font-mono">{decodedBarcode}</strong></p>}
            {apiSearchState && <p role="status" className="text-xs text-muted">{apiSearchState}</p>}
            {scanError && <p role="alert" className="text-xs text-crimson">{scanError}</p>}

            {/* Sample viewfinder is hidden after a live product is scanned. */}
            {!scannedProduct && <>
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
            </>}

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

            {!scannedProduct && (apiSearchState || apiResults.length > 0) && (
              <div className="rounded-xl border border-border bg-alabaster p-3 space-y-2">
                <p className="text-[11px] font-bold uppercase tracking-wider text-muted">Live product database</p>
                {apiSearchState && <p className="text-xs text-muted">{apiSearchState}</p>}
                {apiResults.map((item) => (
                  <button type="button" key={item.barcode} onClick={() => { barcodeHandledRef.current = false; void handleDecodedBarcode(item.barcode); }} className="block w-full rounded-lg bg-linen p-2 text-left text-xs hover:ring-1 hover:ring-olive">
                    <strong>{item.name}</strong>
                    <span className="block text-muted">{[item.brand_display, item.barcode].filter(Boolean).join(' · ')}</span>
                  </button>
                ))}
              </div>
            )}

            {/* Sample Presets */}
            {!scannedProduct && <div className="space-y-2">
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
            </div>}

            {/* Verification History */}
            {!scannedProduct && <div className="pt-2 border-t border-border">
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
            </div>}
          </div>
        </div>

        {/* Live scan results replace the static demo dossier. */}
        {scannedProduct ? (
          <section className="lg:col-span-8 space-y-4">
            <article className="rounded-3xl border border-border bg-alabaster p-5 sm:p-7 space-y-5">
              <header className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-4">
                <div className="flex gap-4">
                  {scannedProduct.images?.front_url && <img src={scannedProduct.images.front_url} alt="" className="h-20 w-20 rounded-xl border border-border bg-white object-contain" />}
                  <div>
                    <span className="text-[11px] font-bold uppercase tracking-wide text-muted">Open Food Facts product record</span>
                    <h2 className="mt-1 font-editorial text-2xl font-bold text-olive">{scannedProduct.name}</h2>
                    <p className="text-sm text-muted">{[scannedProduct.brand_display, scannedProduct.quantity].filter(Boolean).join(' · ') || 'Brand and size not listed'}</p>
                  </div>
                </div>
                <button type="button" onClick={startBarcodeScan} className="rounded-full border border-olive px-4 py-2 text-xs font-semibold text-olive hover:bg-linen">Scan another</button>
              </header>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
                <div className="rounded-xl bg-linen p-3"><span className="block text-xs text-muted">Barcode</span><strong className="font-mono">{scannedProduct.barcode}</strong></div>
                <div className="rounded-xl bg-linen p-3"><span className="block text-xs text-muted">Nutrition data</span><strong>{scannedProduct.nutrition?.completeness_status || 'unavailable'}</strong></div>
                <div className="rounded-xl bg-linen p-3"><span className="block text-xs text-muted">Nutri-Score</span><strong>{scannedProduct.nutriscore_grade?.toUpperCase() || 'Not listed'}</strong></div>
              </div>

              <section>
                <h3 className="mb-3 font-editorial text-lg font-bold text-olive">Nutrition per 100 g</h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {[
                    ['Energy', 'energy_kcal'], ['Protein', 'protein_g'], ['Carbohydrates', 'carbohydrates_g'],
                    ['Total sugars', 'total_sugar_g'], ['Total fat', 'total_fat_g'], ['Sodium', 'sodium_mg'],
                  ].map(([label, key]) => <div key={key} className="rounded-xl border border-border bg-white p-3"><span className="block text-xs text-muted">{label}</span><strong className="font-mono text-sm">{nutrientLabel(key)}</strong></div>)}
                </div>
              </section>

              {scannedNutrition?.assessment && <section className="rounded-2xl bg-sandstone p-4"><h3 className="font-semibold text-olive">Nutrition assessment</h3><p className="mt-1 text-sm">{scannedNutrition.assessment.overall_summary}</p></section>}
              <div className="grid sm:grid-cols-2 gap-4 text-sm">
                <section className="rounded-2xl bg-linen p-4"><h3 className="font-semibold text-olive">Ingredients</h3><p className="mt-1">{scannedProduct.ingredients_text || 'Ingredients are not listed for this product.'}</p></section>
                <section className="rounded-2xl bg-linen p-4"><h3 className="font-semibold text-olive">Allergens</h3><p className="mt-1">{scannedProduct.allergens?.length ? scannedProduct.allergens.join(', ') : 'Allergen information is not listed.'}</p></section>
              </div>

              <section className="rounded-2xl border border-border bg-white p-4 sm:p-5" aria-live="polite">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-editorial text-lg font-bold text-olive">Independent lab reports</h3>
                    <p className="text-xs text-muted">Trustified reports matched by product name</p>
                  </div>
                  {trustifiedState.status === 'loading' && <span className="text-xs text-muted">Checking Trustified…</span>}
                </div>

                {trustifiedState.status === 'unavailable' && (
                  <div className="mt-3 rounded-xl bg-amber-bg p-3 text-sm text-charcoal">
                    <p>{trustifiedState.message}</p>
                    <p className="mt-1 text-xs text-muted">From the backend folder, run <code className="rounded bg-white px-1 py-0.5">python scripts/extract_trustified_products.py</code> to download the catalogue.</p>
                  </div>
                )}
                {trustifiedState.status === 'error' && <p className="mt-3 text-sm text-crimson">{trustifiedState.message}</p>}
                {trustifiedState.status === 'ready' && trustifiedState.products.length === 0 && (
                  <p className="mt-3 text-sm text-muted">No Trustified product or lab report matched this name.</p>
                )}
                {trustifiedState.products.length > 0 && (
                  <div className="mt-3 space-y-3">
                    {trustifiedState.products.map((match, productIndex) => {
                      const reports = Array.isArray(match.reports) ? match.reports : match.reports ? [match.reports] : [];
                      return (
                      <article key={`${match.source_url || match.name}-${productIndex}`} className="rounded-xl bg-linen p-3">
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <h4 className="font-semibold">{match.name || 'Trustified product'}</h4>
                            {match.brand && <p className="text-xs text-muted">{match.brand}</p>}
                          </div>
                          {match.source_url && <a className="inline-flex items-center gap-1 text-xs font-semibold text-olive underline" href={match.source_url} target="_blank" rel="noreferrer">View on Trustified <ExternalLink size={12} /></a>}
                        </div>
                        {reports.length ? (
                          <div className="mt-3 space-y-2">
                            {reports.map((report, reportIndex) => {
                              const fields = report && typeof report === 'object' && !Array.isArray(report) ? Object.entries(report).slice(0, 12) : [];
                              return (
                                <div key={(report && typeof report === 'object' && report.id) || reportIndex} className="rounded-lg border border-border bg-white p-3 text-sm">
                                  {fields.length > 0 ? (
                                    <dl className="grid gap-x-4 gap-y-2 sm:grid-cols-2">
                                      {fields.map(([key, value]) => <div key={key}><dt className="text-xs text-muted">{trustifiedFieldLabel(key)}</dt><dd className="break-words">{trustifiedValue(value)}</dd></div>)}
                                    </dl>
                                  ) : <p>{trustifiedValue(report)}</p>}
                                </div>
                              );
                            })}
                          </div>
                        ) : <p className="mt-2 text-sm text-muted">Trustified lists this product, but no lab reports are available in the catalogue.</p>}
                        <p className="mt-2 text-[11px] text-muted">Historical sample results; these reports do not verify the scanned package’s batch.</p>
                      </article>
                      );
                    })}
                  </div>
                )}
              </section>

              <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3 text-xs text-muted"><span>Source: {scannedProduct.source || 'Open Food Facts'} · Community-contributed data</span>{scannedProduct.source_url && <a className="font-semibold text-olive underline" href={scannedProduct.source_url} target="_blank" rel="noreferrer">View source record</a>}</footer>
            </article>
          </section>
        ) : (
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
        )}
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
  const [schemeCatalogue, setSchemeCatalogue] = useState(GOV_SCHEMES);
  const [farmerProfile, setFarmerProfile] = useState('');
  const [schemeLanguage, setSchemeLanguage] = useState('en-IN');
  const [schemeRecommendations, setSchemeRecommendations] = useState(null);
  const [schemeBusy, setSchemeBusy] = useState(false);
  const [schemeError, setSchemeError] = useState('');
  const [recording, setRecording] = useState(false);
  const recorderRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    fetch('/api/schemes').then((response) => response.ok ? response.json() : null).then((items) => {
      if (Array.isArray(items) && items.length) setSchemeCatalogue(items);
    }).catch(() => {});
  }, []);

  const recommendSchemes = async (profile, language = schemeLanguage) => {
    if (!profile.trim()) return;
    setSchemeBusy(true); setSchemeError('');
    try {
      const response = await fetch('/api/schemes/recommend', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ farmer_profile: profile, language }) });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || 'Could not find matching schemes.');
      setSchemeRecommendations(payload);
    } catch (error) { setSchemeError(error.message); }
    finally { setSchemeBusy(false); }
  };

  const transcribeFarmerVoice = async (blob) => {
    try {
      const context = new (window.AudioContext || window.webkitAudioContext)();
      const audio = await context.decodeAudioData(await blob.arrayBuffer());
      const samples = audio.getChannelData(0);
      const wav = new ArrayBuffer(44 + samples.length * 2); const view = new DataView(wav);
      const write = (offset, value) => [...value].forEach((char, index) => view.setUint8(offset + index, char.charCodeAt(0)));
      write(0, 'RIFF'); view.setUint32(4, wav.byteLength - 8, true); write(8, 'WAVE'); write(12, 'fmt ');
      view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
      view.setUint32(24, audio.sampleRate, true); view.setUint32(28, audio.sampleRate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
      write(36, 'data'); view.setUint32(40, samples.length * 2, true);
      for (let i = 0; i < samples.length; i++) { const sample = Math.max(-1, Math.min(1, samples[i])); view.setInt16(44 + i * 2, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true); }
      await context.close();
      const body = new FormData(); body.append('file', new Blob([wav], { type: 'audio/wav' }), 'farmer-request.wav'); body.append('language_code', 'unknown');
      const response = await fetch('/api/voice/transcribe', { method: 'POST', body }); const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Speech transcription failed.');
      setFarmerProfile((previous) => [previous.trim(), result.transcript].filter(Boolean).join(' '));
      setSchemeLanguage(result.language_code || 'en-IN');
      await recommendSchemes([farmerProfile.trim(), result.transcript].filter(Boolean).join(' '), result.language_code || 'en-IN');
    } catch (error) { setSchemeError(error.message); setSchemeBusy(false); }
  };

  const toggleFarmerRecording = async () => {
    if (recording && recorderRef.current?.state === 'recording') { recorderRef.current.stop(); setRecording(false); setSchemeBusy(true); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); streamRef.current = stream;
      const recorder = new MediaRecorder(stream); recorderRef.current = recorder; const chunks = [];
      recorder.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data); };
      recorder.onstop = () => { stream.getTracks().forEach((track) => track.stop()); streamRef.current = null; void transcribeFarmerVoice(new Blob(chunks, { type: recorder.mimeType || 'audio/webm' })); };
      recorder.start(); setRecording(true); setSchemeError('');
    } catch (error) { setSchemeError(error.name === 'NotAllowedError' ? 'Allow microphone access to record your request.' : error.message); }
  };

  const filtered = schemeCatalogue.filter((s) => {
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

      <section className="grid gap-5 lg:grid-cols-5 rounded-3xl border border-border bg-alabaster p-5 sm:p-6">
        <div className="space-y-3 lg:col-span-2">
          <div><h2 className="font-editorial text-xl font-bold text-olive">Find schemes for your farm</h2><p className="mt-1 text-sm text-muted">Tell us about your land, crops, location, and what support you need. Speak in your language or type.</p></div>
          <textarea rows={5} value={farmerProfile} onChange={(event) => setFarmerProfile(event.target.value)} placeholder="For example: I grow paddy on 2 acres in Mandya and need help with crop insurance and drip irrigation." className="w-full rounded-2xl border border-border bg-linen p-3 text-sm" />
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={toggleFarmerRecording} disabled={schemeBusy} className={`inline-flex items-center gap-2 rounded-full px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50 ${recording ? 'bg-crimson' : 'bg-apricot'}`}>{recording ? <><Square size={16} /> Stop recording</> : <><Mic size={16} /> Speak in any supported language</>}</button>
            <button type="button" onClick={() => recommendSchemes(farmerProfile)} disabled={schemeBusy || !farmerProfile.trim()} className="rounded-full bg-olive px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50">{schemeBusy ? 'Finding schemes…' : 'Find my schemes'}</button>
          </div>
          {schemeError && <p role="alert" className="text-sm text-crimson">{schemeError}</p>}
        </div>
        <div className="space-y-3 lg:col-span-3">
          {!schemeRecommendations && <div className="flex h-full min-h-40 items-center justify-center rounded-2xl bg-linen p-5 text-center text-sm text-muted">Your speech will be transcribed, then Gemini will match your needs against the listed schemes.</div>}
          {schemeRecommendations?.recommendations?.length === 0 && <p className="rounded-xl bg-linen p-4 text-sm">No close match yet. Add more details about your state, landholding, crop, or the support you need.</p>}
          {schemeRecommendations?.recommendations?.map((match) => {
            const scheme = schemeCatalogue.find((item) => item.id === match.scheme_id);
            if (!scheme) return null;
            return <article key={scheme.id} className="rounded-2xl border border-border bg-white p-4">
              <div className="flex flex-wrap items-start justify-between gap-2"><h3 className="font-editorial text-lg font-bold text-olive">{scheme.name}</h3><span className="rounded-full bg-sage-bg px-2.5 py-1 text-xs font-bold">{scheme.category}</span></div>
              <p className="mt-2 text-sm">{match.reason}</p>
              <p className="mt-2 text-xs text-muted"><strong>Eligibility to check:</strong> {match.eligibility_notes}</p>
              <p className="mt-1 text-xs text-muted"><strong>Next step:</strong> {match.next_step}</p>
              <p className="mt-2 text-xs"><strong>Benefit:</strong> {scheme.benefit}</p>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2"><span className="text-xs text-muted">Documents: {scheme.documents}</span><a href={scheme.url} target="_blank" rel="noreferrer" className="rounded-full bg-olive px-3 py-2 text-xs font-semibold text-white">Official application portal <ExternalLink className="ml-1 inline h-3 w-3" /></a></div>
            </article>;
          })}
          {schemeRecommendations?.follow_up_questions?.length > 0 && <div className="rounded-2xl bg-sandstone p-4 text-sm"><strong>To improve these matches, add:</strong><ul className="mt-1 list-disc pl-5">{schemeRecommendations.follow_up_questions.map((question) => <li key={question}>{question}</li>)}</ul></div>}
          {schemeRecommendations?.disclaimer && <p className="text-xs text-muted">{schemeRecommendations.disclaimer}</p>}
        </div>
      </section>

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
