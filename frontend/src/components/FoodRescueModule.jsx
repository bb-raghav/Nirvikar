import React, { useCallback, useEffect, useRef, useState } from 'react';
import { BrowserMultiFormatReader } from '@zxing/browser';
import { Camera, CheckCircle2, MapPin, Plus, Recycle, RefreshCw, Users, X } from 'lucide-react';

const API = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');
const ROLES = [
  { id: 'donor', label: 'Donor', detail: 'Publish surplus and verify pickup', icon: Plus },
  { id: 'ngo', label: 'NGO / Shelter', detail: 'Find edible surplus and claim it', icon: Users },
  { id: 'recovery_partner', label: 'Recovery partner', detail: 'Collect food for compost or biogas', icon: Recycle },
];
const EMPTY_FORM = { food_name: '', category: 'Cooked meals', quantity: '', unit: 'meals', stream: 'EDIBLE', prepared_at: '', safe_until: '', storage_condition: '', pickup_location: '', image_url: '', notes: '' };

function roleIdentity(role) {
  const key = `nirvikar-food-rescue-user-${role}`;
  let id = localStorage.getItem(key);
  if (!id) { id = crypto.randomUUID(); localStorage.setItem(key, id); }
  return id;
}

function prettyDate(value) {
  if (!value) return 'Not provided';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export default function FoodRescueModule() {
  const [role, setRole] = useState('donor');
  const [actorId, setActorId] = useState(() => roleIdentity('donor'));
  const [organisation, setOrganisation] = useState(() => localStorage.getItem('nirvikar-food-rescue-name-donor') || '');
  const [location, setLocation] = useState(() => localStorage.getItem('nirvikar-food-rescue-location-donor') || '');
  const [form, setForm] = useState(EMPTY_FORM);
  const [market, setMarket] = useState([]);
  const [mine, setMine] = useState([]);
  const [claims, setClaims] = useState([]);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [claimingId, setClaimingId] = useState('');
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [pickupPass, setPickupPass] = useState(null);
  const [scanOpen, setScanOpen] = useState(false);
  const [scanBusy, setScanBusy] = useState(false);
  const [scanToken, setScanToken] = useState('');
  const videoRef = useRef(null);
  const controlsRef = useRef(null);

  const headers = useCallback(() => ({
    'Content-Type': 'application/json',
    'X-Demo-Role': role,
    'X-Demo-User-Id': actorId,
    'X-Demo-Name': organisation.trim(),
    'X-Demo-Location': location.trim(),
  }), [role, actorId, organisation, location]);

  const request = useCallback(async (path, options = {}) => {
    const response = await fetch(`${API}/api/food${path}`, { ...options, headers: { ...headers(), ...(options.headers || {}) } });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || `Food Rescue request failed (${response.status}).`);
    return payload;
  }, [headers]);

  const loadData = useCallback(async () => {
    if (!organisation.trim()) return;
    setLoading(true); setError('');
    try {
      const params = new URLSearchParams();
      if (categoryFilter) params.set('category', categoryFilter);
      if (locationFilter) params.set('location', locationFilter);
      const [listings, myListingsOrClaims] = await Promise.all([
        request(`/listings${params.size ? `?${params}` : ''}`),
        request(role === 'donor' ? '/my-listings' : '/my-claims'),
      ]);
      if (role === 'donor') { setMine(listings); setMarket([]); setClaims([]); }
      else {
        setMarket(listings);
        setClaims(myListingsOrClaims.map((item) => {
          const pass = localStorage.getItem(`nirvikar-food-rescue-pass-${item.claim_id}`);
          return { ...item, pass: pass ? JSON.parse(pass) : null };
        }));
        setMine([]);
      }
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [organisation, role, categoryFilter, locationFilter, request]);

  useEffect(() => {
    if (organisation.trim().length < 2) return undefined;
    const timer = window.setTimeout(() => { void loadData(); }, 250);
    return () => window.clearTimeout(timer);
  }, [loadData, organisation]);
  useEffect(() => () => controlsRef.current?.stop(), []);

  const switchRole = (nextRole) => {
    setRole(nextRole);
    setActorId(roleIdentity(nextRole));
    setOrganisation(localStorage.getItem(`nirvikar-food-rescue-name-${nextRole}`) || '');
    setLocation(localStorage.getItem(`nirvikar-food-rescue-location-${nextRole}`) || '');
    setMessage(''); setError(''); setPickupPass(null);
  };

  const updateOrganisation = (value) => {
    setOrganisation(value);
    localStorage.setItem(`nirvikar-food-rescue-name-${role}`, value);
  };

  const updateLocation = (value) => {
    setLocation(value);
    localStorage.setItem(`nirvikar-food-rescue-location-${role}`, value);
  };

  const publishListing = async (event) => {
    event.preventDefault(); setSaving(true); setError(''); setMessage('');
    const dateOrNull = (value) => value ? new Date(value).toISOString() : null;
    try {
      const listing = await request('/listings', { method: 'POST', body: JSON.stringify({
        ...form,
        quantity: Number(form.quantity),
        prepared_at: dateOrNull(form.prepared_at),
        safe_until: dateOrNull(form.safe_until),
        image_url: form.image_url || null,
        notes: form.notes || null,
        storage_condition: form.storage_condition || null,
      }) });
      setMine((prev) => [listing, ...prev]);
      setForm(EMPTY_FORM);
      setMessage(listing.status === 'REQUIRES_REVIEW' ? 'Listing saved but withheld from the edible marketplace for review.' : 'Listing published to its recovery stream.');
    } catch (err) { setError(err.message); }
    finally { setSaving(false); }
  };

  const claimListing = async (id) => {
    setClaimingId(id); setError(''); setMessage('');
    try {
      const pass = await request(`/listings/${id}/claim`, { method: 'POST' });
      const claim = { claim_id: pass.claim_id, listing: pass.listing, claim_status: pass.claim_status, pass: { pickup_token: pass.pickup_token, qr_data_uri: pass.qr_data_uri } };
      localStorage.setItem(`nirvikar-food-rescue-pass-${pass.claim_id}`, JSON.stringify(claim.pass));
      setPickupPass(claim); setClaims((prev) => [claim, ...prev]);
      setMarket((prev) => prev.filter((item) => item.id !== id));
      setMessage('Claim confirmed. Show this single-use QR at pickup.');
    } catch (err) { setError(err.message); }
    finally { setClaimingId(''); }
  };

  const verifyPickup = async (token) => {
    if (!token.trim()) return;
    setScanBusy(true); setError(''); setMessage('');
    try {
      const result = await request('/pickup/verify', { method: 'POST', body: JSON.stringify({ token: token.trim() }) });
      setScanToken(''); setScanOpen(false); controlsRef.current?.stop(); controlsRef.current = null;
      setMessage(`Pickup confirmed: ${result.status === 'RECOVERED' ? 'recovery collection completed' : 'food picked up'} at ${prettyDate(result.verified_at)}.`);
      await loadData();
    } catch (err) { setError(err.message); }
    finally { setScanBusy(false); }
  };

  const startQrCamera = async () => {
    setError('');
    try {
      const reader = new BrowserMultiFormatReader();
      controlsRef.current = await reader.decodeFromVideoDevice(undefined, videoRef.current, (result) => {
        if (result) { const token = result.getText().trim(); controlsRef.current?.stop(); controlsRef.current = null; void verifyPickup(token); }
      });
    } catch (err) { setError(err.name === 'NotAllowedError' ? 'Camera permission denied. Allow camera access or enter the token manually.' : `Could not start camera: ${err.message}`); }
  };

  const categories = [...new Set(market.map((item) => item.category))];
  const card = (item, showClaim = false) => (
    <article key={item.id} className="rounded-3xl border border-border bg-alabaster p-5 space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div><span className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${item.stream === 'EDIBLE' ? 'bg-sage-bg text-sage' : 'bg-amber-bg text-amber'}`}>{item.stream === 'EDIBLE' ? 'Edible food redistribution' : 'Waste recovery'}</span><h3 className="mt-2 font-editorial text-xl font-bold text-olive">{item.food_name}</h3><p className="text-sm text-muted">{item.category} · {item.quantity} {item.unit}</p></div>
        <span className="rounded-full border border-border bg-linen px-3 py-1 text-xs font-bold">{item.status.replaceAll('_', ' ')}</span>
      </div>
      {item.image_url && <img src={item.image_url} alt={`Surplus ${item.food_name}`} className="max-h-48 rounded-xl object-cover" />}
      <div className="grid gap-2 text-sm sm:grid-cols-2">
        <p><strong>Donor:</strong> {item.donor_name || 'Organisation'}</p>
        <p className="flex items-start gap-1"><MapPin size={15} className="mt-0.5 shrink-0" /><span>{item.pickup_location}</span></p>
        <p><strong>Prepared:</strong> {prettyDate(item.prepared_at)}</p>
        {item.stream === 'EDIBLE' && <p><strong>Safe-until:</strong> {prettyDate(item.safe_until)}</p>}
        {item.storage_condition && <p className="sm:col-span-2"><strong>Storage:</strong> {item.storage_condition}</p>}
      </div>
      {item.stream === 'EDIBLE' && <p className="rounded-xl bg-sage-bg p-3 text-xs text-sage">Eligible based on submitted information. This is not a scientific food-safety certification; inspect before accepting.</p>}
      {item.stream === 'WASTE' && <p className="rounded-xl bg-amber-bg p-3 text-xs text-amber">Unsuitable for human consumption. Listed only for composting / biogas recovery.</p>}
      {item.status === 'REQUIRES_REVIEW' && <p className="rounded-xl bg-amber-bg p-3 text-xs text-amber">Requires review: incomplete or concerning safety information. Hidden from NGO search.</p>}
      {item.notes && <p className="text-sm text-muted">{item.notes}</p>}
      {item.claimed_organization && <p className="rounded-xl bg-linen p-3 text-sm"><strong>Claimed by:</strong> {item.claimed_organization} · pickup pending</p>}
      {showClaim && <button type="button" disabled={claimingId === item.id} onClick={() => claimListing(item.id)} className="rounded-full bg-olive px-4 py-2.5 text-sm font-bold text-white disabled:opacity-50">{claimingId === item.id ? 'Claiming…' : 'Claim and generate pickup QR'}</button>}
      {role === 'donor' && item.status === 'CLAIMED' && <button type="button" onClick={() => { setScanOpen(true); setScanToken(''); }} className="inline-flex items-center gap-2 rounded-full bg-apricot px-4 py-2.5 text-sm font-bold text-white"><Camera size={16} /> Scan pickup QR</button>}
    </article>
  );

  return <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 animate-reveal">
    <header className="border-b border-border pb-4"><span className="rounded-full bg-sage-bg px-3 py-1 text-xs font-bold text-sage">MODULE 03 • FOOD RESCUE</span><h1 className="mt-2 font-editorial text-3xl font-bold text-olive">Smart Food Waste Recovery &amp; Redistribution</h1><p className="mt-1 text-sm text-muted">Redistribute eligible surplus to people; route unsuitable food to recovery partners.</p></header>
    <div className="grid gap-3 md:grid-cols-3">{ROLES.map((item) => { const Icon = item.icon; return <button type="button" key={item.id} onClick={() => switchRole(item.id)} className={`rounded-2xl border p-4 text-left ${role === item.id ? 'border-olive bg-olive text-white' : 'border-border bg-alabaster hover:bg-white'}`}><Icon size={18} /><strong className="mt-2 block">{item.label}</strong><span className={`text-xs ${role === item.id ? 'text-white/75' : 'text-muted'}`}>{item.detail}</span></button>; })}</div>
    <section className="grid gap-3 rounded-2xl border border-amber/30 bg-amber-bg p-4 sm:grid-cols-2"><div><h2 className="font-bold text-sage">Stream A · edible-food redistribution</h2><p className="mt-1 text-xs">Listings are only “eligible based on submitted information”; donors’ declarations do not certify safety.</p></div><div><h2 className="font-bold text-amber">Stream B · compost / biogas</h2><p className="mt-1 text-xs">Waste-stream listings never appear in the NGO marketplace.</p></div></section>
    <section className="grid gap-3 rounded-2xl border border-dashed border-amber/50 bg-white/70 p-4 sm:grid-cols-2"><label className="text-sm font-semibold">Organisation name<input value={organisation} onChange={(e) => updateOrganisation(e.target.value)} placeholder="Enter your organisation" className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><label className="text-sm font-semibold">Organisation location<input value={location} onChange={(e) => updateLocation(e.target.value)} placeholder="City / area" className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><p className="text-xs text-muted sm:col-span-2">Local development persona. These role tabs are not account authentication; production use requires authenticated organisation accounts.</p></section>
    {error && <p role="alert" className="rounded-xl bg-crimson-bg p-3 text-sm text-crimson">{error}</p>}{message && <p role="status" className="rounded-xl bg-sage-bg p-3 text-sm text-sage">{message}</p>}
    {!organisation.trim() && <p className="rounded-2xl bg-linen p-5 text-sm">Enter an organisation name to connect to the saved Food Rescue dashboard.</p>}
    {role === 'donor' && <section className="grid gap-6 lg:grid-cols-5"><form onSubmit={publishListing} className="lg:col-span-2 space-y-3 rounded-3xl border border-border bg-alabaster p-5"><h2 className="font-editorial text-xl font-bold text-olive">Publish a food listing</h2><label className="block text-sm font-medium">Recovery stream<select value={form.stream} onChange={(e) => setForm({ ...form, stream: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2"><option value="EDIBLE">Edible food for people</option><option value="WASTE">Unsuitable food · compost / biogas</option></select></label><label className="block text-sm font-medium">Food name<input required minLength={2} maxLength={255} value={form.food_name} onChange={(e) => setForm({ ...form, food_name: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><div className="grid grid-cols-2 gap-2"><label className="text-sm font-medium">Category<input required value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><label className="text-sm font-medium">Quantity<input required type="number" min="0.001" step="0.001" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><label className="text-sm font-medium">Unit<input required value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })} placeholder="meals, kg" className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><label className="text-sm font-medium">Pickup location<input required minLength={3} value={form.pickup_location} onChange={(e) => setForm({ ...form, pickup_location: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label></div>{form.stream === 'EDIBLE' && <div className="grid gap-2 sm:grid-cols-2"><label className="text-sm font-medium">Prepared at<input type="datetime-local" value={form.prepared_at} onChange={(e) => setForm({ ...form, prepared_at: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-2 py-2" /></label><label className="text-sm font-medium">Safe until<input type="datetime-local" value={form.safe_until} onChange={(e) => setForm({ ...form, safe_until: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-2 py-2" /></label><label className="text-sm font-medium sm:col-span-2">Storage condition<input value={form.storage_condition} onChange={(e) => setForm({ ...form, storage_condition: e.target.value })} placeholder="e.g., covered and held above 60°C" className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label></div>}<label className="block text-sm font-medium">Food image URL (optional)<input type="url" value={form.image_url} onChange={(e) => setForm({ ...form, image_url: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><label className="block text-sm font-medium">Notes<textarea rows={3} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="mt-1 w-full rounded-xl border border-border bg-linen px-3 py-2" /></label><button disabled={saving || !organisation.trim()} className="w-full rounded-full bg-olive px-4 py-3 text-sm font-bold text-white disabled:opacity-50">{saving ? 'Saving…' : 'Publish listing'}</button></form><div className="lg:col-span-3 space-y-3"><div className="flex items-center justify-between"><h2 className="font-editorial text-xl font-bold text-olive">Your published listings</h2><button type="button" onClick={loadData} className="rounded-full border border-border p-2" aria-label="Refresh listings"><RefreshCw size={16} /></button></div>{loading && <p className="text-sm text-muted">Loading your listings…</p>}{!loading && mine.length === 0 && <p className="rounded-2xl bg-alabaster p-5 text-sm text-muted">No listings yet.</p>}{mine.map((item) => card(item))}</div></section>}
    {role !== 'donor' && <section className="space-y-5"><div className="flex flex-wrap items-end gap-3 rounded-2xl border border-border bg-alabaster p-4"><label className="text-sm font-medium">Category<select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="mt-1 block rounded-xl border border-border bg-linen px-3 py-2"><option value="">All categories</option>{categories.map((category) => <option key={category}>{category}</option>)}</select></label><label className="text-sm font-medium">Pickup area<input value={locationFilter} onChange={(e) => setLocationFilter(e.target.value)} placeholder="Filter by area" className="mt-1 block rounded-xl border border-border bg-linen px-3 py-2" /></label><button type="button" onClick={loadData} className="inline-flex items-center gap-2 rounded-full bg-olive px-4 py-2.5 text-sm font-bold text-white"><RefreshCw size={15} /> Find food</button></div><div className="grid gap-4 md:grid-cols-2">{market.map((item) => card(item, true))}</div>{loading && <p className="text-sm text-muted">Loading available listings…</p>}{!loading && market.length === 0 && <p className="rounded-2xl bg-alabaster p-5 text-sm text-muted">No available listings for this stream and filter.</p>}<div className="space-y-3"><h2 className="font-editorial text-xl font-bold text-olive">Your claims</h2>{claims.map((claim) => <article key={claim.claim_id} className="rounded-3xl border border-border bg-alabaster p-5"><h3 className="font-bold">{claim.listing.food_name}</h3><p className="text-sm text-muted">{claim.listing.quantity} {claim.listing.unit} · {claim.listing.pickup_location} · {claim.claim_status}</p>{claim.pass?.qr_data_uri && <div className="mt-3 flex items-center gap-3"><img src={claim.pass.qr_data_uri} alt="Single-use pickup verification QR" className="h-32 w-32 rounded-lg bg-white p-2" /><p className="max-w-sm text-xs text-muted">Present this pass to the donor at pickup. The token is stored in your browser for this local demo identity.</p></div>}</article>)}</div></section>}
    {pickupPass && <section className="rounded-3xl border border-sage/40 bg-sage-bg p-5"><div className="flex flex-wrap items-center gap-4"><CheckCircle2 className="text-sage" size={28} /><div><h2 className="font-editorial text-xl font-bold text-sage">Pickup QR pass created</h2><p className="text-sm">{pickupPass.listing.food_name} · show this QR to the donor at pickup.</p></div><img src={pickupPass.qr_data_uri} alt="Single-use pickup verification QR" className="h-36 w-36 rounded-xl bg-white p-2" /><details><summary className="cursor-pointer text-xs">Manual token fallback</summary><code className="mt-2 block max-w-xs break-all text-[10px]">{pickupPass.pickup_token}</code></details></div></section>}
    {scanOpen && <div className="fixed inset-0 z-[80] grid place-items-center bg-black/60 p-4"><section className="w-full max-w-lg space-y-3 rounded-3xl bg-alabaster p-5"><header className="flex items-center justify-between"><h2 className="font-editorial text-xl font-bold text-olive">Verify pickup QR</h2><button type="button" onClick={() => { setScanOpen(false); controlsRef.current?.stop(); }} aria-label="Close scanner"><X /></button></header><p className="text-sm text-muted">Scan the claimant’s single-use token. The donor’s organisation must verify handoff.</p><video ref={videoRef} className="aspect-video w-full rounded-2xl bg-charcoal object-cover" muted playsInline /><button type="button" onClick={startQrCamera} disabled={scanBusy} className="inline-flex items-center gap-2 rounded-full bg-olive px-4 py-2.5 text-sm font-bold text-white"><Camera size={16} /> Start camera scanner</button><form onSubmit={(e) => { e.preventDefault(); void verifyPickup(scanToken); }} className="flex gap-2"><input value={scanToken} onChange={(e) => setScanToken(e.target.value)} placeholder="Or paste pickup token" className="min-w-0 flex-1 rounded-xl border border-border bg-linen px-3 py-2 text-sm" /><button disabled={scanBusy || scanToken.length < 32} className="rounded-full bg-apricot px-4 text-sm font-bold text-white">{scanBusy ? 'Verifying…' : 'Verify'}</button></form>{error && <p role="alert" className="text-sm text-crimson">{error}</p>}</section></div>}
  </main>;
}
