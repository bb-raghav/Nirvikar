import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Check, ChevronDown, Globe2, Search } from 'lucide-react';

export const LANGUAGE_OPTIONS = [
  { code: 'en-IN', short: 'en', name: 'English', native: 'English', priority: true },
  { code: 'hi-IN', short: 'hi', name: 'Hindi', native: 'हिन्दी', priority: true },
  { code: 'kn-IN', short: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ', priority: true },
  { code: 'ta-IN', short: 'ta', name: 'Tamil', native: 'தமிழ்' },
  { code: 'te-IN', short: 'te', name: 'Telugu', native: 'తెలుగు' },
  { code: 'ml-IN', short: 'ml', name: 'Malayalam', native: 'മലയാളം' },
  { code: 'mr-IN', short: 'mr', name: 'Marathi', native: 'मराठी' },
  { code: 'bn-IN', short: 'bn', name: 'Bengali', native: 'বাংলা' },
  { code: 'gu-IN', short: 'gu', name: 'Gujarati', native: 'ગુજરાતી' },
  { code: 'pa-IN', short: 'pa', name: 'Punjabi', native: 'ਪੰਜਾਬੀ' },
  { code: 'od-IN', short: 'od', name: 'Odia', native: 'ଓଡ଼ିଆ' },
];

export function useSupportedLanguages() {
  const [languages, setLanguages] = useState(LANGUAGE_OPTIONS);
  useEffect(() => {
    fetch('/api/voice/languages').then((r) => r.ok ? r.json() : null).then((items) => {
      if (Array.isArray(items) && items.length) setLanguages(items.map((x) => ({ code: x.code, short: x.short_code, name: x.name, native: x.native_name, priority: x.priority })));
    }).catch(() => {});
  }, []);
  return languages;
}

export default function LanguageSearchSelect({ value, onChange, languages = LANGUAGE_OPTIONS, className = '', label = 'Search language' }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const rootRef = useRef(null);
  const selected = languages.find((item) => item.code === value) || { code: value, name: value === 'unknown' ? 'Detect language' : 'Same as spoken', native: 'Auto' };
  const popular = languages.filter((item) => item.priority);
  const filtered = useMemo(() => languages.filter((item) => `${item.name} ${item.native} ${item.code}`.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase())), [languages, query]);
  useEffect(() => {
    const close = (event) => { if (!rootRef.current?.contains(event.target)) setOpen(false); };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);
  const choose = (item) => { onChange(item.code); setQuery(''); setOpen(false); };
  const triggerStyle = className.includes('compact')
    ? 'h-7 min-w-[4.2rem] justify-center border-white/25 bg-olive-dark px-2 text-white hover:bg-black/20'
    : 'w-full justify-between border-border bg-linen px-3 py-2 text-sm text-charcoal hover:bg-sandstone';
  return <div ref={rootRef} className={`relative ${className.replace('compact', '')}`}>
    <button type="button" aria-label={`${label}: ${selected.name}`} aria-haspopup="dialog" aria-expanded={open} onClick={() => { setOpen((prev) => !prev); setQuery(''); }} className={`inline-flex items-center gap-1.5 rounded-full border font-semibold transition-colors ${triggerStyle}`}>
      {className.includes('compact') && <Globe2 className="h-3.5 w-3.5 text-apricot-light" />}
      <span className="truncate">{className.includes('compact') ? selected.short?.toUpperCase() || selected.code : `${selected.name} · ${selected.native}`}</span>
      <ChevronDown className="h-3.5 w-3.5 shrink-0 opacity-75" />
    </button>
    {open && <div role="dialog" aria-label={label} className="absolute right-0 z-[70] mt-2 w-72 overflow-hidden rounded-2xl border border-border bg-alabaster p-2 text-charcoal shadow-xl">
      <div className="relative"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" /><input autoFocus aria-label={label} value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search by language or script" className="w-full rounded-xl border border-border bg-linen py-2 pl-9 pr-3 text-sm outline-none focus:border-olive" /></div>
      {!query && popular.length > 0 && <><p className="px-2 pb-1 pt-3 text-[10px] font-bold uppercase tracking-wider text-muted">Popular</p><div className="flex gap-1">{popular.map((item) => <button type="button" key={item.code} onClick={() => choose(item)} className={`flex-1 rounded-lg px-2 py-1.5 text-xs font-semibold ${value === item.code ? 'bg-olive text-white' : 'bg-linen hover:bg-sandstone'}`}>{item.short?.toUpperCase() || item.name}</button>)}</div></>}
      <p className="px-2 pb-1 pt-3 text-[10px] font-bold uppercase tracking-wider text-muted">{query ? 'Matches' : 'All languages'}</p>
      <div className="max-h-56 space-y-0.5 overflow-y-auto">{filtered.map((item) => <button type="button" key={item.code} onClick={() => choose(item)} className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-sm hover:bg-linen"><span><span className="font-medium">{item.name}</span><span className="ml-2 text-muted">{item.native}</span></span>{value === item.code && <Check className="h-4 w-4 text-olive" />}</button>)}{!filtered.length && <p className="px-2 py-4 text-center text-sm text-muted">No languages found</p>}</div>
    </div>}
  </div>;
}
