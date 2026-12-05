import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import HomePage from './components/HomePage';
import {
  FoodTrustModule,
  SafetyRadarModule,
  FarmerSupportModule,
  PublicWelfareModule,
} from './components/PrimaryModules';
import {
  ColdChainModule,
  CircularPackagingModule,
  LabPortalModule,
  NutritionAwarenessModule,
  KidsZoneModule,
} from './components/ExtendedModules';
import { TRANSLATIONS } from './data/nirvikarData';
import VoiceAssistantModule from './components/VoiceAssistantModule';
import FSSAIComplaintModule from './components/FSSAIComplaintModule';
import FoodRescueModule from './components/FoodRescueModule';
import { X, Bookmark } from 'lucide-react';

export default function App() {
  const [activeTab, setActiveTab] = useState('home');
  const [lang, setLang] = useState('en');
  const [role, setRole] = useState('consumer');
  const [highContrast, setHighContrast] = useState(false);
  const [largeText, setLargeText] = useState(false);
  const [toast, setToast] = useState('');
  const [savedDrawerOpen, setSavedDrawerOpen] = useState(false);
  const [savedItems, setSavedItems] = useState([
    { id: 'prod-atta', type: 'Product Dossier', title: 'GlucoCare Diabetic Finger Millet Atta (BATCH #GM-884)' },
    { id: 'scheme-pm-kisan', type: 'Govt Scheme', title: 'PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)' },
  ]);

  useEffect(() => {
    document.documentElement.classList.toggle('a11y-contrast', highContrast);
  }, [highContrast]);

  useEffect(() => {
    document.documentElement.classList.toggle('a11y-large', largeText);
  }, [largeText]);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3200);
  };

  const handleToggleSave = (item) => {
    setSavedItems((prev) => {
      const exists = prev.some((i) => i.id === item.id);
      if (exists) {
        showToast(`Removed from offline vault: ${item.title}`);
        return prev.filter((i) => i.id !== item.id);
      }
      showToast(`Saved for offline access: ${item.title}`);
      return [item, ...prev];
    });
  };

  const handleReadAloud = () => {
    const t = TRANSLATIONS[lang] || TRANSLATIONS.en;
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(`${t.brand}. ${t.tagline}. ${t.heroHeadline}`);
      window.speechSynthesis.speak(utter);
      showToast('Reading page summary aloud...');
    } else {
      showToast('Text-to-speech not supported in this browser.');
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-linen text-charcoal">
      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-16 sm:bottom-6 right-4 z-50 bg-olive text-white px-4 py-2.5 rounded-2xl shadow-lg text-xs font-semibold border border-white/20">
          {toast}
        </div>
      )}

      {/* Global Navigation & Accessibility Header */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        lang={lang}
        setLang={setLang}
        role={role}
        setRole={setRole}
        highContrast={highContrast}
        setHighContrast={setHighContrast}
        largeText={largeText}
        setLargeText={setLargeText}
        onReadAloud={handleReadAloud}
        savedCount={savedItems.length}
        onOpenSaved={() => setSavedDrawerOpen(true)}
      />

      {/* Main Module Viewport */}
      <main className="flex-1 pb-16 lg:pb-0">
        {activeTab === 'home' && (
          <HomePage lang={lang} role={role} onNavigate={setActiveTab} />
        )}
        {activeTab === 'trust' && (
          <FoodTrustModule
            savedItems={savedItems}
            onToggleSave={handleToggleSave}
            showToast={showToast}
          />
        )}
        {activeTab === 'radar' && <FSSAIComplaintModule />}
        {activeTab === 'rescue' && <FoodRescueModule />}
        {activeTab === 'agriculture' && <FarmerSupportModule showToast={showToast} />}
        {activeTab === 'welfare' && (
          <PublicWelfareModule savedItems={savedItems} onToggleSave={handleToggleSave} />
        )}
        {activeTab === 'coldchain' && <ColdChainModule showToast={showToast} />}
        {activeTab === 'packaging' && <CircularPackagingModule showToast={showToast} />}
        {activeTab === 'lab' && <LabPortalModule showToast={showToast} />}
        {activeTab === 'nutrition' && <NutritionAwarenessModule />}
        {activeTab === 'kids' && <KidsZoneModule showToast={showToast} />}
      </main>
      {activeTab !== 'radar' && <VoiceAssistantModule />}

      {/* Mobile Bottom Dock (Thumb-Friendly Primary Destinations) */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-alabaster border-t border-border px-2 py-1.5 grid grid-cols-5 gap-1 text-[10px] font-bold">
        {[
          { id: 'home', label: 'Home' },
          { id: 'trust', label: 'Food Trust' },
          { id: 'radar', label: 'Radar' },
          { id: 'rescue', label: 'Rescue' },
          { id: 'welfare', label: 'Welfare' },
        ].map((item) => (
          <button
            key={item.id}
            onClick={() => setActiveTab(item.id)}
            className={`py-2 rounded-xl transition-colors ${
              activeTab === item.id ? 'bg-olive text-white' : 'text-charcoal'
            }`}
          >
            {item.label}
          </button>
        ))}
      </nav>

      {/* Saved / Offline Vault Modal */}
      {savedDrawerOpen && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-alabaster border border-border rounded-3xl max-w-md w-full p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Bookmark className="w-4 h-4 text-olive" />
                <h3 className="font-editorial font-bold text-lg text-olive">
                  Offline Saved Vault
                </h3>
              </div>
              <button
                onClick={() => setSavedDrawerOpen(false)}
                className="p-1.5 rounded-full hover:bg-linen"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-muted">
              Cached locally via Service Worker for low-bandwidth &amp; offline access.
            </p>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {savedItems.length === 0 ? (
                <p className="text-xs text-muted">No saved items yet.</p>
              ) : (
                savedItems.map((item) => (
                  <div
                    key={item.id}
                    className="p-3 rounded-2xl bg-linen border border-border flex items-center justify-between gap-2 text-xs"
                  >
                    <div>
                      <span className="font-mono text-[10px] font-bold text-apricot block">
                        {item.type}
                      </span>
                      <strong className="text-charcoal">{item.title}</strong>
                    </div>
                    <button
                      onClick={() => handleToggleSave(item)}
                      className="text-crimson font-semibold"
                    >
                      Remove
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Editorial Olive Footer */}
      <footer className="bg-olive text-white py-6 px-4 mt-10">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4 text-xs">
          <div>
            <strong className="font-editorial text-base tracking-tight">NIRVIKAR</strong>
            <span className="text-apricot-light ml-2">
              Food Safety. Trusted Health. Informed Choices.
            </span>
          </div>
          <p className="text-white/80">
            React + Vite + Tailwind v4 PWA • Demonstration &amp; Civic Intelligence Ecosystem
          </p>
        </div>
      </footer>
    </div>
  );
}
