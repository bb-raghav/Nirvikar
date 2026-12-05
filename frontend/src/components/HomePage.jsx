
import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  ScanBarcode,
  Sprout,
  FlaskConical,
  ShieldCheck,
  Sparkles,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';

import {
  TRANSLATIONS,
  ECOSYSTEM_PILLARS,
  IMPACT_METRICS,
  DISCOVER_PREVIEWS,
  USER_ROLES,
} from '../data/nirvikarData';

// Real product photographs
const FOOD_PRODUCTS = [
  {
    id: 'maggi',
    name: 'Maggi',
    category: 'Instant Noodles',
    image: '/products/maggi.jpg',
  },
  {
    id: 'amul',
    name: 'Amul Milk',
    category: 'Milk & Dairy',
    image: '/products/amul.jpg',
  },
  {
    id: 'britannia',
    name: 'Britannia',
    category: 'Biscuits & Snacks',
    image: '/products/britannia.jpg',
  },
];

// Multilingual support for the new UI
const FOOD_TRANSLATIONS = {
  en: {
    badge: 'PACKAGED FOOD VERIFICATION',
    heading: "Know What's Really In Your Food.",
    description:
      'Discover ingredients, allergens, nutrition and available laboratory reports for everyday packaged food products.',
    disclaimer: 'Example products for verification',
  },
  kn: {
    badge: 'ಪ್ಯಾಕ್ ಮಾಡಿದ ಆಹಾರ ಪರಿಶೀಲನೆ',
    heading: 'ನಿಮ್ಮ ಆಹಾರದಲ್ಲಿ ನಿಜವಾಗಿಯೂ ಏನಿದೆ ಎಂದು ತಿಳಿಯಿರಿ.',
    description:
      'ಆಹಾರ ಉತ್ಪನ್ನಗಳ ಪದಾರ್ಥಗಳು, ಅಲರ್ಜಿಕಾರಕಗಳು, ಪೌಷ್ಟಿಕಾಂಶ ಮತ್ತು ಲಭ್ಯವಿರುವ ಪ್ರಯೋಗಾಲಯ ವರದಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.',
    disclaimer: 'ಪರಿಶೀಲನೆಗಾಗಿ ಉದಾಹರಣೆ ಉತ್ಪನ್ನಗಳು',
  },
  hi: {
    badge: 'पैकेज्ड खाद्य सत्यापन',
    heading: 'जानिए आपके भोजन में वास्तव में क्या है।',
    description:
      'रोजमर्रा के खाद्य उत्पादों की सामग्री, एलर्जी कारक, पोषण और उपलब्ध प्रयोगशाला रिपोर्ट देखें।',
    disclaimer: 'सत्यापन के लिए उदाहरण उत्पाद',
  },
};

export default function HomePage({ lang, role, onNavigate }) {
  const t = TRANSLATIONS[lang] || TRANSLATIONS.en;

  const foodCard =
    FOOD_TRANSLATIONS[lang] || FOOD_TRANSLATIONS.en;

  const currentRole =
    USER_ROLES.find((r) => r.id === role) || USER_ROLES[0];

  const [counterProgress, setCounterProgress] = useState(0);

  useEffect(() => {
    let start = null;
    const duration = 1100;
    let raf;

    const animate = (timestamp) => {
      if (!start) start = timestamp;

      const pct = Math.min((timestamp - start) / duration, 1);
      const eased = 1 - Math.pow(1 - pct, 3);

      setCounterProgress(eased);

      if (pct < 1) {
        raf = requestAnimationFrame(animate);
      }
    };

    raf = requestAnimationFrame(animate);

    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <div className="space-y-12 pb-12">

      {/* ================================================= */}
      {/* 1. HOMEPAGE HERO SECTION                          */}
      {/* ================================================= */}

      <section className="relative bg-sandstone pt-10 pb-16 overflow-hidden">

        <div className="max-w-7xl mx-auto px-4 grid lg:grid-cols-12 gap-10 items-center">

          {/* Left Hero Section */}

          <div className="lg:col-span-6 space-y-5 animate-reveal">

            {/* Original Tagline */}

            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-alabaster border border-border text-xs font-semibold text-olive">

              <Sparkles className="w-3.5 h-3.5 text-apricot" />

              <span>{t.tagline}</span>

            </div>

            {/* Original Main Heading */}

            <h1 className="font-editorial font-bold text-4xl sm:text-5xl text-olive leading-[1.12] tracking-tight">

              {t.heroHeadline}

            </h1>

            {/* ========================================= */}
            {/* NEW PACKAGED FOOD VERIFICATION CARD       */}
            {/* ========================================= */}

            <div className="bg-alabaster border border-border rounded-3xl p-5 sm:p-6 space-y-4 shadow-sm max-w-xl">

              <span className="inline-block px-3 py-1.5 rounded-full bg-apricot-light text-olive text-[11px] font-bold tracking-wider">

                {foodCard.badge}

              </span>

              <h2 className="font-editorial font-bold text-2xl sm:text-3xl text-olive leading-tight">

                {foodCard.heading}

              </h2>

              <p className="text-sm text-charcoal/90 leading-relaxed">

                {foodCard.description}

              </p>

              {/* Real Product Photographs */}

              <div className="grid grid-cols-3 gap-2 sm:gap-3">

                {FOOD_PRODUCTS.map((product) => (

                  <div
                    key={product.id}
                    className="group bg-linen border border-border rounded-2xl p-2 sm:p-3 text-center transition-all duration-300 hover:shadow-md hover:-translate-y-1"
                  >

                    <div className="bg-white rounded-xl h-24 sm:h-32 flex items-center justify-center overflow-hidden">

                      <img
                        src={product.image}
                        alt={product.name}
                        className="w-full h-full object-contain p-2 transition-transform duration-300 group-hover:scale-105"
                        loading="lazy"
                        onError={(event) => {
                          event.currentTarget.style.display = 'none';
                        }}
                      />

                    </div>

                    <h3 className="text-xs sm:text-sm font-bold text-olive mt-2.5">

                      {product.name}

                    </h3>

                    <p className="text-[10px] text-muted mt-1">

                      {product.category}

                    </p>

                  </div>

                ))}

              </div>

              <p className="text-[10px] text-muted text-center">

                {foodCard.disclaimer}

              </p>

            </div>

            {/* END OF NEW UI CARD */}

            {/* Original Primary CTA Buttons */}

            <div className="flex flex-wrap items-center gap-3 pt-1">

              <button
                onClick={() => onNavigate('trust')}
                className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-apricot hover:opacity-95 text-white font-semibold text-sm shadow-sm transition-transform active:scale-95"
              >

                <ScanBarcode className="w-4 h-4" />

                <span>{t.verifyBtn}</span>

              </button>

              <button
                onClick={() => {
                  const el =
                    document.getElementById('ecosystem-section');

                  if (el) {
                    el.scrollIntoView({ behavior: 'smooth' });
                  }
                }}
                className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-olive hover:bg-olive-dark text-white font-semibold text-sm transition-transform active:scale-95"
              >

                <span>{t.exploreBtn}</span>

                <ArrowRight className="w-4 h-4" />

              </button>

            </div>

            {/* Original Active Role Context */}

            <div className="p-3.5 rounded-2xl bg-alabaster/90 border border-border flex items-center justify-between gap-3">

              <div className="text-xs">

                <span className="font-bold text-olive block">

                  Active Perspective: {currentRole.label}

                </span>

                <span className="text-muted">

                  {currentRole.focus}

                </span>

              </div>

              <button
                onClick={() =>
                  onNavigate(currentRole.defaultTab)
                }
                className="shrink-0 px-3 py-1.5 rounded-full bg-linen border border-border text-xs font-semibold text-charcoal hover:border-olive"
              >

                Open Workspace →

              </button>

            </div>

          </div>

          {/* ========================================= */}
          {/* ORIGINAL RIGHT SIDE JOURNEY CARDS         */}
          {/* ========================================= */}

          <div className="lg:col-span-6 relative">

            <div className="organic-blob bg-apricot/25 w-full h-full absolute -inset-3 -rotate-3 pointer-events-none" />

            <div className="relative space-y-3.5 animate-float">

              {/* Stage 1: Farm */}

              <div className="bg-alabaster border border-border rounded-3xl p-4 shadow-xs flex items-center justify-between gap-4">

                <div className="flex items-center gap-3.5">

                  <div className="w-12 h-12 rounded-2xl bg-sage-bg text-sage flex items-center justify-center shrink-0">

                    <Sprout className="w-6 h-6" />

                  </div>

                  <div>

                    <span className="font-mono text-[11px] font-bold text-olive">

                      STAGE 01 • ORIGIN &amp; FARM

                    </span>

                    <h3 className="font-editorial font-bold text-base text-charcoal">

                      GPS Harvest &amp; Mandi Traceability

                    </h3>

                    <p className="text-xs text-muted">

                      Anekal FPO Cluster • PIN 562109 • Soil Health Linked

                    </p>

                  </div>

                </div>

                <span className="px-2.5 py-1 rounded-full text-[11px] font-bold bg-sage-bg text-sage shrink-0">

                  Verified

                </span>

              </div>

              {/* Stage 2: Laboratory */}

              <div className="bg-alabaster border border-border rounded-3xl p-4 shadow-xs flex items-center justify-between gap-4 sm:ml-6">

                <div className="flex items-center gap-3.5">

                  <div className="w-12 h-12 rounded-2xl bg-amber-bg text-amber flex items-center justify-center shrink-0">

                    <FlaskConical className="w-6 h-6" />

                  </div>

                  <div>

                    <span className="font-mono text-[11px] font-bold text-olive">

                      STAGE 02 • BLIND NABL LAB

                    </span>

                    <h3 className="font-editorial font-bold text-base text-charcoal">

                      Chemical, Heavy-Metal &amp; Pathogen Audit

                    </h3>

                    <p className="text-xs text-muted">

                      Lab ID #NABL-TC-7890 • Lead: ND • Clinical GI: 44

                    </p>

                  </div>

                </div>

                <span className="px-2.5 py-1 rounded-full text-[11px] font-bold bg-sage-bg text-sage shrink-0">

                  Validated

                </span>

              </div>

              {/* Stage 3: Consumer & Surplus Loop */}

              <div className="bg-alabaster border border-border rounded-3xl p-4 shadow-xs flex items-center justify-between gap-4">

                <div className="flex items-center gap-3.5">

                  <div className="w-12 h-12 rounded-2xl bg-apricot-light text-apricot flex items-center justify-center shrink-0">

                    <ShieldCheck className="w-6 h-6" />

                  </div>

                  <div>

                    <span className="font-mono text-[11px] font-bold text-olive">

                      STAGE 03 • CONSUMER &amp; CIRCULAR LOOP

                    </span>

                    <h3 className="font-editorial font-bold text-base text-charcoal">

                      Instant Barcode Verification &amp; Surplus Rescue

                    </h3>

                    <p className="text-xs text-muted">

                      FSSAI 11223302001944 • Zero-Waste QR Custody

                    </p>

                  </div>

                </div>

                <span className="px-2.5 py-1 rounded-full text-[11px] font-bold bg-apricot-light text-charcoal shrink-0">

                  Active

                </span>

              </div>

            </div>

          </div>

        </div>

        {/* Original Wave Divider */}

        <svg
          className="w-full h-10 text-linen fill-current absolute bottom-0 left-0"
          viewBox="0 0 1440 60"
          preserveAspectRatio="none"
        >

          <path d="M0,25 C240,65 480,-5 720,30 C960,65 1200,5 1440,35 L1440,60 L0,60 Z" />

        </svg>

      </section>

      {/* ================================================= */}
      {/* 2. ORIGINAL ECOSYSTEM PILLARS                     */}
      {/* ================================================= */}

      <section
        id="ecosystem-section"
        className="max-w-7xl mx-auto px-4 space-y-6"
      >

        <div className="text-center max-w-2xl mx-auto space-y-2">

          <span className="px-3 py-1 rounded-full bg-apricot-light text-charcoal text-xs font-bold uppercase tracking-wider">

            Connected Ecosystem

          </span>

          <h2 className="font-editorial font-bold text-3xl text-olive">

            Six Pillars. One Unified Civic Platform.

          </h2>

          <p className="text-sm text-muted">

            Click any pillar below to open its interactive module and live workflow.

          </p>

        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">

          {ECOSYSTEM_PILLARS.map((pillar, idx) => (

            <button
              key={pillar.id}
              onClick={() => onNavigate(pillar.targetTab)}
              className="group text-left bg-alabaster border border-border hover:border-olive rounded-3xl p-5 shadow-xs transition-all hover:-translate-y-1 flex flex-col justify-between"
            >

              <div>

                <div className="flex items-center justify-between mb-3">

                  <span className="font-mono text-xs font-bold px-2.5 py-1 rounded-full bg-linen border border-border text-olive">

                    0{idx + 1}

                  </span>

                  <span className="text-xs font-semibold text-apricot group-hover:translate-x-1 transition-transform">

                    Open Module →

                  </span>

                </div>

                <h3 className="font-editorial font-bold text-xl text-charcoal">

                  {pillar.title}

                </h3>

                <p className="text-xs font-semibold text-olive mt-0.5">

                  {pillar.subtitle}

                </p>

                <p className="text-xs text-muted leading-relaxed mt-2.5">

                  {pillar.description}

                </p>

              </div>

            </button>

          ))}

        </div>

      </section>

      {/* ================================================= */}
      {/* 3. ORIGINAL IMPACT COUNTERS                       */}
      {/* ================================================= */}

      <section className="max-w-7xl mx-auto px-4">

        <div className="bg-sandstone border border-border rounded-3xl p-6 sm:p-8">

          <div className="flex flex-wrap items-center justify-between gap-2 mb-6">

            <div>

              <h2 className="font-editorial font-bold text-2xl text-olive">

                Ecosystem Demonstration Impact

              </h2>

              <p className="text-xs text-muted">

                Clearly labelled demonstration telemetry illustrating multi-module civic scale.

              </p>

            </div>

            <span className="font-mono text-[11px] font-bold px-3 py-1 rounded-full bg-alabaster border border-border text-charcoal">

              DEMO TELEMETRY • LIVE COUNTERS

            </span>

          </div>

          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">

            {IMPACT_METRICS.map((m) => (

              <div
                key={m.label}
                className="bg-alabaster border border-border rounded-2xl p-4 text-center"
              >

                <span className="font-editorial font-bold text-2xl text-olive block tabular-nums">

                  {Math.round(
                    m.value * counterProgress
                  ).toLocaleString()}

                  {m.suffix}

                </span>

                <span className="text-[11px] font-medium text-muted mt-1 block leading-snug">

                  {m.label}

                </span>

              </div>

            ))}

          </div>

        </div>

      </section>

      {/* ================================================= */}
      {/* 4. ORIGINAL DISCOVER FEED                         */}
      {/* ================================================= */}

      <section className="max-w-7xl mx-auto px-4 space-y-5">

        <div className="flex items-end justify-between gap-4">

          <div>

            <h2 className="font-editorial font-bold text-2xl text-olive">

              Discover Across NIRVIKAR

            </h2>

            <p className="text-xs text-muted">

              Live seasonal harvests, safety alerts, nearby surplus food &amp; welfare updates.

            </p>

          </div>

        </div>

        <div className="grid md:grid-cols-2 gap-4">

          {DISCOVER_PREVIEWS.map((item) => {

            const badgeStyle =
              item.badgeType === 'safe'
                ? 'bg-sage-bg text-sage'
                : item.badgeType === 'danger'
                ? 'bg-crimson-bg text-crimson'
                : 'bg-amber-bg text-amber';

            return (

              <div
                key={item.title}
                onClick={() => onNavigate(item.targetTab)}
                className="cursor-pointer bg-alabaster border border-border hover:border-apricot rounded-2xl p-4 flex items-start justify-between gap-4 transition-all"
              >

                <div className="space-y-1">

                  <span
                    className={`inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold ${badgeStyle}`}
                  >

                    {item.tag}

                  </span>

                  <h3 className="font-editorial font-bold text-base text-charcoal">

                    {item.title}

                  </h3>

                  <p className="text-xs text-muted leading-relaxed">

                    {item.detail}

                  </p>

                </div>

                {item.badgeType === 'danger' ? (

                  <AlertTriangle className="w-5 h-5 text-crimson shrink-0 mt-1" />

                ) : (

                  <CheckCircle2 className="w-5 h-5 text-sage shrink-0 mt-1" />

                )}

              </div>

            );

          })}

        </div>

      </section>

    </div>
  );
}
