import React, { useState } from 'react';
import {
  ShieldCheck,
  Globe,
  UserCheck,
  Menu,
  X,
  Volume2,
  Eye,
  Type,
  Bookmark,
  ChevronDown,
  Truck,
  Recycle,
  FlaskConical,
  HeartPulse,
  Sparkles,
} from 'lucide-react';
import { TRANSLATIONS, USER_ROLES } from '../data/nirvikarData';
import LanguageSearchSelect, { LANGUAGE_OPTIONS } from './LanguageSearchSelect';

export default function Navbar({
  activeTab,
  setActiveTab,
  lang,
  setLang,
  role,
  setRole,
  highContrast,
  setHighContrast,
  largeText,
  setLargeText,
  onReadAloud,
  savedCount,
  onOpenSaved,
}) {
  const [moreOpen, setMoreOpen] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [a11yOpen, setA11yOpen] = useState(false);
  // The website currently has complete UI translations only for these three languages.
  const languages = LANGUAGE_OPTIONS.filter((language) => language.priority);

  const t = TRANSLATIONS[lang] || TRANSLATIONS.en;

  const primaryLinks = [
    { id: 'home', label: t.nav.home },
    { id: 'trust', label: t.nav.trust },
    { id: 'radar', label: t.nav.radar },
    { id: 'rescue', label: t.nav.rescue },
    { id: 'agriculture', label: t.nav.agriculture },
    { id: 'welfare', label: t.nav.welfare },
  ];

  const moreModules = [
    { id: 'coldchain', label: 'Supplier & Cold-Chain (Mod 6)', icon: Truck },
    { id: 'packaging', label: 'Circular Packaging (Mod 7)', icon: Recycle },
    { id: 'lab', label: 'Laboratory Portal (Mod 9)', icon: FlaskConical },
    { id: 'nutrition', label: 'Nutrition & Health (Mod 10)', icon: HeartPulse },
    { id: 'kids', label: 'Little Food Detectives (Mod 11)', icon: Sparkles },
  ];

  const handleNavigate = (tabId) => {
    setActiveTab(tabId);
    setMoreOpen(false);
    setMobileDrawerOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const currentRoleObj = USER_ROLES.find((r) => r.id === role) || USER_ROLES[0];

  return (
    <header className="sticky top-0 z-40 bg-sandstone/95 backdrop-blur-xs border-b border-border">
      {/* Top Civic Utility Strip: Role Switcher, Language & Accessibility */}
      <div className="bg-olive text-white text-xs">
        <div className="max-w-7xl mx-auto px-4 py-1.5 flex flex-wrap items-center justify-between gap-2">
          {/* Role Switcher */}
          <div className="flex items-center gap-2">
            <UserCheck className="w-3.5 h-3.5 text-apricot-light shrink-0" />
            <label htmlFor="role-select" className="text-apricot-light font-medium hidden sm:inline">
              Viewing as:
            </label>
            <select
              id="role-select"
              value={role}
              onChange={(e) => {
                const newRole = e.target.value;
                setRole(newRole);
                const found = USER_ROLES.find((r) => r.id === newRole);
                if (found) handleNavigate(found.defaultTab);
              }}
              className="bg-olive-dark text-white border border-white/25 rounded-full px-2.5 py-0.5 text-xs font-semibold focus:outline-none"
            >
              {USER_ROLES.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>

          {/* Language, Saved Offline & Accessibility Controls */}
          <div className="flex items-center gap-2">
            {/* Multilingual Toggle */}
            <div className="flex items-center bg-olive-dark rounded-full p-0.5 border border-white/20">
              <Globe className="w-3 h-3 mx-1.5 text-apricot-light" />
              {[
                { code: 'en', label: 'EN' },
                { code: 'hi', label: 'हिन्दी' },
                { code: 'kn', label: 'ಕನ್ನಡ' },
              ].map((l) => (
                <button
                  key={l.code}
                  onClick={() => setLang(l.code)}
                  className={`px-2 py-0.5 rounded-full text-[11px] font-semibold transition-colors ${
                    lang === l.code ? 'bg-apricot text-white' : 'text-white/85 hover:text-white'
                  }`}
                >
                  {l.label}
                </button>
              ))}
            </div>
            <LanguageSearchSelect languages={languages} value={`${lang}-IN`} onChange={(code) => setLang(code.split('-')[0])} className="compact" />

            {/* Saved / Offline Vault Button */}
            <button
              onClick={onOpenSaved}
              className="inline-flex items-center gap-1 bg-olive-dark hover:bg-black/20 border border-white/20 rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
              title="Offline Saved Schemes & Products"
            >
              <Bookmark className="w-3 h-3 text-apricot-light" />
              <span>Saved ({savedCount})</span>
            </button>

            {/* Accessibility Menu Toggle */}
            <button
              onClick={() => setA11yOpen(!a11yOpen)}
              className="inline-flex items-center gap-1 bg-apricot hover:opacity-95 text-white rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
              aria-expanded={a11yOpen}
            >
              <Eye className="w-3 h-3" />
              <span className="hidden sm:inline">Accessibility</span>
            </button>
          </div>
        </div>

        {/* Expandable Accessibility Toolbar */}
        {a11yOpen && (
          <div className="bg-olive-dark border-t border-white/15">
            <div className="max-w-7xl mx-auto px-4 py-2 flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="text-apricot-light font-medium">
                Inclusive Controls (Module 12):
              </span>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={onReadAloud}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 hover:bg-white/20 font-medium"
                >
                  <Volume2 className="w-3.5 h-3.5" /> Read Aloud (TTS)
                </button>
                <button
                  onClick={() => setHighContrast(!highContrast)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full font-medium ${
                    highContrast ? 'bg-apricot text-white' : 'bg-white/10 hover:bg-white/20'
                  }`}
                >
                  <Eye className="w-3.5 h-3.5" /> High Contrast: {highContrast ? 'ON' : 'OFF'}
                </button>
                <button
                  onClick={() => setLargeText(!largeText)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full font-medium ${
                    largeText ? 'bg-apricot text-white' : 'bg-white/10 hover:bg-white/20'
                  }`}
                >
                  <Type className="w-3.5 h-3.5" /> Larger Text: {largeText ? 'ON' : 'OFF'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Main Primary Navigation Bar */}
      <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-4">
        {/* Brand Logo */}
        <button
          onClick={() => handleNavigate('home')}
          className="flex items-center gap-2.5 text-left group"
        >
          <div className="w-10 h-10 rounded-full bg-olive flex items-center justify-center text-alabaster shadow-xs group-hover:scale-105 transition-transform">
            <ShieldCheck className="w-5 h-5 text-apricot-light" />
          </div>
          <div>
            <span className="font-editorial font-bold text-lg tracking-tight text-olive block leading-none">
              {t.brand}
            </span>
            <span className="text-[11px] text-muted font-medium">
              {currentRoleObj.label} View
            </span>
          </div>
        </button>

        {/* Desktop Links (7 Hubs + More Dropdown) */}
        <nav className="hidden lg:flex items-center gap-1">
          {primaryLinks.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleNavigate(item.id)}
                className={`px-3 py-1.5 rounded-full text-sm font-semibold transition-all ${
                  active
                    ? 'bg-olive text-white shadow-xs'
                    : 'text-charcoal hover:bg-alabaster/80'
                }`}
              >
                {item.label}
              </button>
            );
          })}

          {/* More Dropdown for Remaining Modules */}
          <div className="relative">
            <button
              onClick={() => setMoreOpen(!moreOpen)}
              className={`inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full text-sm font-semibold transition-all ${
                ['coldchain', 'packaging', 'lab', 'nutrition', 'kids'].includes(activeTab)
                  ? 'bg-apricot text-white'
                  : 'bg-alabaster border border-border text-charcoal hover:border-olive'
              }`}
            >
              <span>{t.nav.more}</span>
              <ChevronDown className="w-4 h-4" />
            </button>

            {moreOpen && (
              <div className="absolute right-0 mt-2 w-72 rounded-2xl bg-alabaster border border-border shadow-lg p-2 z-50">
                {moreModules.map((mod) => {
                  const Icon = mod.icon;
                  return (
                    <button
                      key={mod.id}
                      onClick={() => handleNavigate(mod.id)}
                      className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-left text-xs font-semibold transition-colors ${
                        activeTab === mod.id
                          ? 'bg-olive text-white'
                          : 'text-charcoal hover:bg-linen'
                      }`}
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span>{mod.label}</span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </nav>

        {/* Mobile Drawer Toggle */}
        <button
          onClick={() => setMobileDrawerOpen(!mobileDrawerOpen)}
          className="lg:hidden p-2 rounded-xl bg-alabaster border border-border text-charcoal"
          aria-label="Toggle Menu"
        >
          {mobileDrawerOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Expandable Mobile Menu */}
      {mobileDrawerOpen && (
        <div className="lg:hidden bg-alabaster border-t border-border px-4 py-3 space-y-2">
          <p className="text-[11px] font-bold uppercase tracking-wider text-muted">
            All 12 Platform Modules
          </p>
          <div className="grid grid-cols-2 gap-2">
            {[
              ...primaryLinks,
              { id: 'coldchain', label: 'Cold-Chain (Mod 6)' },
              { id: 'packaging', label: 'Packaging (Mod 7)' },
              { id: 'lab', label: 'Lab Portal (Mod 9)' },
              { id: 'nutrition', label: 'Nutrition (Mod 10)' },
              { id: 'kids', label: 'Kids Zone (Mod 11)' },
            ].map((link) => (
              <button
                key={link.id}
                onClick={() => handleNavigate(link.id)}
                className={`px-3 py-2 rounded-xl text-left text-xs font-semibold border ${
                  activeTab === link.id
                    ? 'bg-olive text-white border-olive'
                    : 'bg-linen text-charcoal border-border'
                }`}
              >
                {link.label}
              </button>
            ))}
          </div>
        </div>
      )}
    </header>
  );
}
