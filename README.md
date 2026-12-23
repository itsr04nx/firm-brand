# firm-brand — Centralized Firm Logos, Favicons & Raw Icon API

Canonical source-of-truth repository for standardized **bold gradient squircle + crisp white glyph** icons across all firm services.

## Live Raw API & CDN Endpoints (Zero Auth, CORS `*`)

- **Gallery UI:** `https://ui.rohan.run.place/brand/`
- **Raw JSON Catalog:** `https://ui.rohan.run.place/brand/manifest.json`
- **Per-service transparent assets:**
  - `https://ui.rohan.run.place/brand/assets/<slug>/icon.png` (`512×512` transparent PNG)
  - `https://ui.rohan.run.place/brand/assets/<slug>/icon.webp` (`512×512` transparent WEBP)
  - `https://ui.rohan.run.place/brand/assets/<slug>/icon-256.png`
  - `https://ui.rohan.run.place/brand/assets/<slug>/icon-192.png` (PWA)
  - `https://ui.rohan.run.place/brand/assets/<slug>/apple-touch-icon.png` (`180×180`)
  - `https://ui.rohan.run.place/brand/assets/<slug>/icon-128.png`
  - `https://ui.rohan.run.place/brand/assets/<slug>/favicon-64.png`
  - `https://ui.rohan.run.place/brand/assets/<slug>/favicon-32.png`
  - `https://ui.rohan.run.place/brand/assets/<slug>/favicon-16.png`
  - `https://ui.rohan.run.place/brand/assets/<slug>/favicon.ico` (multi-size `16/32/48`)
- **Untouched source renders:** `https://ui.rohan.run.place/brand/raw/<slug>.jpg`

## Adding New / Remaining Service Icons

1. Drop `<slug>.jpg` / `<slug>.png` / `<slug>.webp` (solid `#FFFFFF` outer background) into `raw/`.
2. Run:
   ```bash
   python3 scripts/build_brand.py
   ```
   This runs border flood-fill alpha cutout (preserving white inner glyphs), removes white fringes, trims & centers onto a square transparent canvas, exports all formats, regenerates `manifest.json` & `index.html`, and syncs to `https://ui.rohan.run.place/brand/`.
3. Commit your changes to `firm-brand`.

## Completed Services (25 / 25)

All 25 standardized services built and live:

- **Core Webapps:** `myai`, `repo`, `docs`, `db`, `incidents`, `jobs`, `ui`, `internal`
- **AI & Agents:** `ai-gateway`, `paperclip`, `opencode`, `opencode-host`, `openhands`
- **Identity & Access:** `auth`, `user`, `goto`, `firewall`
- **Workspace & Mail:** `myapps`, `browser`, `mail`, `mailpit`, `koel`
- **Infra & Monitoring:** `status`, `metrics`, `cockpit`
