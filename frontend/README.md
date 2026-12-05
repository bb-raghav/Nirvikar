# NIRVIKAR — React + Vite Frontend

**Pure Food. Trusted Health. Sustainable Living.**

A responsive, multilingual, offline-ready Progressive Web App (PWA) built with **React**, **Vite**, **Tailwind CSS v4**, and **Lucide React** implementing all 12 modules and 8 stakeholder perspectives of the NIRVIKAR Food Intelligence & Sustainability Platform.

## Quick Start

```bash
npm install
npm run dev
```

Open the local Vite URL printed in your terminal (typically `http://localhost:5173`).

## Production Build

```bash
npm run build
npm run preview
```

## Project Structure

- `index.html` — Entry HTML with Google Fonts (`Fraunces`, `Plus Jakarta Sans`, `JetBrains Mono`) and PWA manifest link
- `public/manifest.json` & `public/sw.js` — Installable PWA manifest and offline Service Worker
- `src/index.css` — Tailwind CSS v4 `@theme` design tokens (`#E9DFCC` sandstone, `#FAF3E8` linen, `#FFFDF9` alabaster, `#666931` olive, `#DE8550` apricot) and accessibility classes
- `src/data/nirvikarData.js` — Translations (`EN`, `ಕನ್ನಡ`, `हिन्दी`), 8 user roles, sample pantry batches, complaints, surplus listings, mandi prices, 12+ government schemes, cold-chain logs, packaging passports, lab samples, and kid quizzes
- `src/components/Navbar.jsx` — Sticky top bar, role switcher, language & accessibility toolbar, desktop `More` menu, and mobile drawer
- `src/components/HomePage.jsx` — Farm → Lab → Consumer hero, 6-pillar interactive ecosystem, animated impact counters, and Discover previews
- `src/components/PrimaryModules.jsx` — Modules 1–5 (`Food Trust`, `Safety Radar`, `Food Rescue`, `Agriculture`, `Public Services`)
- `src/components/ExtendedModules.jsx` — Modules 6–11 (`Cold-Chain`, `Circular Packaging`, `Carbon Intelligence`, `Lab Portal`, `Nutrition & Health`, `Little Food Detectives`)
- `src/App.jsx` — Root layout, state routing, mobile bottom dock, and offline saved vault
