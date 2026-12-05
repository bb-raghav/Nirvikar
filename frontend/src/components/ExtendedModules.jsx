import React, { useState } from 'react';
import {
  Truck,
  Recycle,
  Leaf,
  FlaskConical,
  HeartPulse,
  Sparkles,
  Award,
  CheckCircle2,
} from 'lucide-react';
import {
  COLD_CHAIN_SHIPMENTS,
  PACKAGING_PASSPORTS,
  LAB_SAMPLES,
  KIDS_QUIZZES,
} from '../data/nirvikarData';

/* ========================================================================= */
/* MODULE 6: FOOD SUPPLIER & COLD-CHAIN MANAGEMENT                           */
/* ========================================================================= */
export function ColdChainModule({ showToast }) {
  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-sandstone text-charcoal text-xs font-bold">
          MODULE 06 • SUPPLIER &amp; COLD-CHAIN
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Food Supplier &amp; Cold-Chain Management
        </h1>
        <p className="text-sm text-muted mt-1">
          Tracks supplier compliance, batch inventory &amp; shipment thermal timelines—explicitly distinguishing sensor telemetry from estimated transit conditions.
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-5">
        {COLD_CHAIN_SHIPMENTS.map((shp) => (
          <div
            key={shp.id}
            className="bg-alabaster border border-border rounded-3xl p-5 space-y-3"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-xs font-bold text-olive">
                {shp.id} • {shp.batch}
              </span>
              <span
                className={`px-2.5 py-0.5 rounded-full text-[11px] font-mono font-bold ${
                  shp.dataType === 'SENSOR VERIFIED'
                    ? 'bg-sage-bg text-sage'
                    : 'bg-amber-bg text-amber'
                }`}
              >
                {shp.dataType}
              </span>
            </div>

            <h3 className="font-editorial font-bold text-lg text-charcoal">
              {shp.supplier}
            </h3>
            <p className="text-xs text-muted">{shp.route}</p>

            <div className="grid grid-cols-2 gap-2 text-xs bg-linen p-3 rounded-2xl border border-border">
              <div>
                <span className="text-muted block">Temperature Log</span>
                <strong className="font-mono text-charcoal">{shp.tempRange}</strong>
              </div>
              <div>
                <span className="text-muted block">Humidity Record</span>
                <strong className="font-mono text-charcoal">{shp.humidity}</strong>
              </div>
            </div>

            <div className="space-y-1 text-xs">
              <strong className="text-olive block">Shipment Timeline:</strong>
              {shp.timeline.map((step) => (
                <p key={step} className="font-mono text-[11px] text-charcoal">
                  ▸ {step}
                </p>
              ))}
            </div>

            <p className="text-xs font-semibold text-charcoal bg-sandstone/70 p-2.5 rounded-xl">
              {shp.alert}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 7: CIRCULAR ECONOMY & PACKAGING MANAGEMENT                         */
/* ========================================================================= */
export function CircularPackagingModule({ showToast }) {
  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-sage-bg text-sage text-xs font-bold">
          MODULE 07 • CIRCULAR PACKAGING
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Circular Economy &amp; Digital Packaging Passports
        </h1>
        <p className="text-sm text-muted mt-1">
          Identifies packaging polymers, tracks reusable crate return cycles, and connects users to local collection &amp; recycling centers.
        </p>
      </div>

      {/* Lifecycle Visual Strip */}
      <div className="bg-sandstone border border-border rounded-3xl p-5 grid grid-cols-2 md:grid-cols-4 gap-3 text-center text-xs">
        {[
          '01. Material Passport ID',
          '02. Sanitized Crate Reuse',
          '03. Ward Collection Hub',
          '04. Polymer Recycling / Compost',
        ].map((stage) => (
          <div key={stage} className="bg-alabaster border border-border rounded-2xl p-3 font-bold text-olive">
            {stage}
          </div>
        ))}
      </div>

      <div className="grid md:grid-cols-2 gap-5">
        {PACKAGING_PASSPORTS.map((pkg) => (
          <div
            key={pkg.id}
            className="bg-alabaster border border-border rounded-3xl p-5 space-y-2.5 text-xs"
          >
            <span className="font-mono font-bold text-olive">{pkg.id}</span>
            <h3 className="font-editorial font-bold text-lg text-charcoal">
              {pkg.product}
            </h3>
            <p>
              <strong>Material:</strong> {pkg.material}
            </p>
            <p>
              <strong>Recyclability:</strong> {pkg.recyclability}
            </p>
            <p>
              <strong>Lifecycle Status:</strong> {pkg.reuseCycles}
            </p>
            <p className="text-sage font-semibold">
              Nearest Facility: {pkg.nearestCenter}
            </p>
            <button
              onClick={() => showToast(`Scheduled collection pickup for ${pkg.id}`)}
              className="px-4 py-2 rounded-full bg-olive text-white font-semibold"
            >
              Schedule Waste / Crate Pickup
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 8: CARBON & SUSTAINABILITY INTELLIGENCE                            */
/* ========================================================================= */
export function CarbonIntelligenceModule({ onNavigate }) {
  const [distanceKm, setDistanceKm] = useState(24);
  const estKgCo2 = (0.28 + distanceKm * 0.0026).toFixed(2);

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-sage-bg text-sage text-xs font-bold">
          MODULE 08 • SUSTAINABILITY INTELLIGENCE
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Carbon &amp; Sustainability Intelligence
        </h1>
        <p className="text-sm text-muted mt-1">
          Compares local vs. long-haul supply footprints with transparent calculation assumptions and low-carbon swaps.
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 bg-alabaster border border-border rounded-3xl p-5 space-y-4">
          <h2 className="font-editorial font-bold text-xl text-olive">
            Local vs. Long-Haul Footprint Estimator
          </h2>
          <label className="text-xs font-bold block">
            Supply Chain Transport Distance: <span className="font-mono text-apricot">{distanceKm} km</span>
          </label>
          <input
            type="range"
            min="10"
            max="2000"
            value={distanceKm}
            onChange={(e) => setDistanceKm(Number(e.target.value))}
            className="w-full accent-[#666931]"
          />

          <div className="bg-linen border border-border rounded-2xl p-4 space-y-2">
            <span className="text-xs text-muted block">Estimated Lifecycle Footprint (per kg food)</span>
            <span className="font-editorial font-bold text-3xl text-olive">
              {estKgCo2} kg CO2e <span className="text-xs font-mono text-muted">(Estimated)</span>
            </span>
            <p className="text-[11px] text-muted">
              <strong>Model Assumptions:</strong> Includes farm-gate cultivation baseline (0.28 kg CO2e), diesel freight emission factor, packaging weight, and cold-storage energy overhead.
            </p>
          </div>
        </div>

        <div className="lg:col-span-6 bg-alabaster border border-border rounded-3xl p-5 space-y-4">
          <h2 className="font-editorial font-bold text-xl text-olive">
            Supplier Sustainability Comparison
          </h2>
          <div className="space-y-3 text-xs">
            <div className="p-3.5 rounded-2xl bg-sage-bg border border-sage/30">
              <strong className="text-sage block">Anekal Local Millet FPO (24 km)</strong>
              <span>Est. 0.34 kg CO2e/kg • Mono-material recyclable pouch • Zero cold-chain energy</span>
            </div>
            <div className="p-3.5 rounded-2xl bg-amber-bg border border-amber/30">
              <strong className="text-amber block">Long-Haul Interstate Supply (984 km)</strong>
              <span>Est. 2.84 kg CO2e/kg • Multi-layer laminate • High transit spoilage risk</span>
            </div>
            <button
              onClick={() => onNavigate('trust')}
              className="px-4 py-2 rounded-full bg-olive text-white font-semibold"
            >
              Explore Verified Local Food Swaps →
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 9: LABORATORY & TESTING CENTRE INTEGRATION                         */
/* ========================================================================= */
export function LabPortalModule({ showToast }) {
  const [samples, setSamples] = useState(LAB_SAMPLES);
  const [prodName, setProdName] = useState('');
  const [summary, setSummary] = useState('');

  const submitReport = (e) => {
    e.preventDefault();
    if (!prodName.trim()) return;
    const newSample = {
      sampleId: `LAB-2026-${Math.floor(5600 + Math.random() * 399)}`,
      product: prodName,
      lab: 'NABL-TC-7890 (Registered Testing Node)',
      domains: 'Chemical • Biological • Physical',
      status: 'SUBMITTED (PENDING PEER AUDIT)',
      summary: summary || 'Submitted by accredited lab; awaiting independent validation.',
    };
    setSamples([newSample, ...samples]);
    setProdName('');
    setSummary('');
    showToast(`Submitted ${newSample.sampleId} — Clearly marked Pending Validation.`);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-apricot-light text-charcoal text-xs font-bold">
          MODULE 09 • LABORATORY PORTAL
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Accredited Laboratory &amp; Testing Centre Integration
        </h1>
        <p className="text-sm text-muted mt-1">
          Sample registration, audit trails &amp; clear separation between newly submitted lab reports and independently validated reports.
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 bg-alabaster border border-border rounded-3xl p-5 space-y-3">
          <h2 className="font-editorial font-bold text-lg text-olive">
            Submit Batch Test Result
          </h2>
          <form onSubmit={submitReport} className="space-y-3 text-xs">
            <input
              type="text"
              required
              value={prodName}
              onChange={(e) => setProdName(e.target.value)}
              placeholder="Product & Batch ID"
              className="w-full bg-linen border border-border rounded-xl px-3 py-2"
            />
            <textarea
              rows={3}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              placeholder="Chemical, biological & physical test summary..."
              className="w-full bg-linen border border-border rounded-xl px-3 py-2"
            />
            <button
              type="submit"
              className="w-full py-2.5 rounded-full bg-olive text-white font-bold"
            >
              Submit Report to Audit Queue
            </button>
          </form>
        </div>

        <div className="lg:col-span-8 space-y-3">
          {samples.map((s) => (
            <div
              key={s.sampleId}
              className="bg-alabaster border border-border rounded-3xl p-5 space-y-2 text-xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono font-bold text-olive">{s.sampleId}</span>
                <span
                  className={`px-2.5 py-0.5 rounded-full font-mono text-[10px] font-bold ${
                    s.status.includes('VALIDATED')
                      ? 'bg-sage-bg text-sage'
                      : 'bg-amber-bg text-amber'
                  }`}
                >
                  {s.status}
                </span>
              </div>
              <h3 className="font-editorial font-bold text-base text-charcoal">
                {s.product}
              </h3>
              <p className="text-muted">
                {s.lab} • {s.domains}
              </p>
              <p className="text-charcoal bg-linen p-2.5 rounded-xl border border-border">
                {s.summary}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 10: NUTRITION, HEALTH & PUBLIC AWARENESS                           */
/* ========================================================================= */
export function NutritionAwarenessModule() {
  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="border-b border-border pb-4">
        <span className="px-3 py-1 rounded-full bg-sage-bg text-sage text-xs font-bold">
          MODULE 10 • NUTRITION &amp; PUBLIC HEALTH
        </span>
        <h1 className="font-editorial font-bold text-3xl text-olive mt-2">
          Nutrition Literacy &amp; Safe Food Hygiene
        </h1>
        <p className="text-sm text-muted mt-1">
          Educational guidance on decoding labels, allergens, safe storage &amp; cooking hygiene (informational only—not a medical diagnosis).
        </p>
      </div>

      <div className="grid md:grid-cols-3 gap-5 text-xs">
        <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2">
          <HeartPulse className="w-6 h-6 text-apricot" />
          <h3 className="font-editorial font-bold text-lg text-olive">
            Decoding Food Labels
          </h3>
          <p className="text-muted leading-relaxed">
            Spot hidden sugars (maltodextrin, corn syrup), check sodium per 100g (&lt;140mg for low-sodium diets), and inspect ingredient order by weight.
          </p>
        </div>

        <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2">
          <CheckCircle2 className="w-6 h-6 text-sage" />
          <h3 className="font-editorial font-bold text-lg text-olive">
            Safe Storage &amp; Cooking
          </h3>
          <p className="text-muted leading-relaxed">
            Keep perishable dairy &amp; cooked leftovers below 4°C, reheat thoroughly above 74°C, and separate raw produce from cooked meals.
          </p>
        </div>

        <div className="bg-alabaster border border-border rounded-3xl p-5 space-y-2">
          <Sparkles className="w-6 h-6 text-olive" />
          <h3 className="font-editorial font-bold text-lg text-olive">
            Healthy Staple Comparisons
          </h3>
          <p className="text-muted leading-relaxed">
            Whole finger millet (Ragi) offers 3x higher calcium and 4x higher fiber than refined white flour while maintaining a low glycemic response.
          </p>
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* MODULE 11: CHILD-FRIENDLY LEARNING ZONE (LITTLE FOOD DETECTIVES)          */
/* ========================================================================= */
export function KidsZoneModule({ showToast }) {
  const [answers, setAnswers] = useState({});
  const badgesEarned = Object.entries(answers).filter(
    ([qid, ansIdx]) => KIDS_QUIZZES.find((q) => q.id === qid)?.answerIndex === ansIdx
  );

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6 animate-reveal">
      <div className="bg-apricot-light border border-apricot/40 rounded-3xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="px-3 py-1 rounded-full bg-olive text-white text-xs font-bold">
            MODULE 11 • LITTLE FOOD DETECTIVES
          </span>
          <h1 className="font-editorial font-bold text-3xl text-charcoal mt-2">
            Play, Scan &amp; Learn Food Safety!
          </h1>
          <p className="text-xs text-charcoal/85 mt-1">
            Kid-friendly quizzes on expiry dates, 20-second handwashing &amp; composting. Privacy-safe: zero child personal data collected.
          </p>
        </div>

        <div className="bg-alabaster border border-border rounded-2xl p-3.5 text-xs">
          <div className="flex items-center gap-1.5 font-bold text-olive">
            <Award className="w-4 h-4 text-apricot" />
            <span>
              Badges Unlocked: {badgesEarned.length} / {KIDS_QUIZZES.length}
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5 mt-2">
            {badgesEarned.length === 0 ? (
              <span className="text-muted">Answer a quiz below to earn a badge!</span>
            ) : (
              badgesEarned.map(([qid]) => {
                const q = KIDS_QUIZZES.find((item) => item.id === qid);
                return (
                  <span
                    key={qid}
                    className="px-2.5 py-0.5 rounded-full bg-sage-bg text-sage font-bold"
                  >
                    ★ {q.badge}
                  </span>
                );
              })
            )}
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-5">
        {KIDS_QUIZZES.map((q, idx) => {
          const picked = answers[q.id];
          const isCorrect = picked === q.answerIndex;
          return (
            <div
              key={q.id}
              className="bg-alabaster border border-border rounded-3xl p-5 flex flex-col justify-between space-y-3 text-xs"
            >
              <div className="space-y-3">
                <span className="font-mono font-bold text-apricot">
                  CHALLENGE 0{idx + 1}
                </span>
                <h3 className="font-editorial font-bold text-base text-charcoal leading-snug">
                  {q.question}
                </h3>
                <div className="space-y-2">
                  {q.options.map((opt, oIdx) => (
                    <button
                      key={opt}
                      onClick={() => {
                        setAnswers({ ...answers, [q.id]: oIdx });
                        if (oIdx === q.answerIndex) {
                          showToast(`Unlocked badge: ${q.badge}!`);
                        }
                      }}
                      className={`w-full text-left p-2.5 rounded-xl border font-medium transition-all ${
                        picked === oIdx
                          ? oIdx === q.answerIndex
                            ? 'bg-sage-bg border-sage text-sage font-bold'
                            : 'bg-crimson-bg border-crimson text-crimson'
                          : 'bg-linen border-border hover:border-olive'
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              </div>

              {picked !== undefined && (
                <p className="p-2.5 rounded-xl bg-sandstone text-charcoal leading-relaxed">
                  {isCorrect ? q.explanation : 'Try again! Look closely at the safest food choice.'}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
