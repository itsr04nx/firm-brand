#!/usr/bin/env python3
"""Firm Brand Asset Builder — converts raw Nano Banana squircle app icons on #FFFFFF
into clean, zero-halo transparent multi-format assets (PNG, WEBP, multi-size ICO)
while preserving pure-white inner glyphs via edge flood-fill alpha matting.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from collections import deque
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
ASSETS_DIR = BASE_DIR / "assets"
PUBLIC_URL_BASE = "https://ui.rohan.run.place/brand"

# Canonical catalog of all 25 standardized firm services
SERVICES: List[Dict[str, str]] = [
    {"slug": "myai",          "name": "MyAI (Copilot)",            "domain": "myai.rohan.run.place",          "category": "Core Webapps",        "colors": "#1D4ED8 → #0EA5E9"},
    {"slug": "repo",          "name": "Repo Explorer",             "domain": "repo.rohan.run.place",          "category": "Core Webapps",        "colors": "#4338CA → #6366F1"},
    {"slug": "docs",          "name": "a1-brain / Firm Docs",      "domain": "internal.rohan.run.place/docs", "category": "Core Webapps",        "colors": "#0E7490 → #06B6D4"},
    {"slug": "db",            "name": "Firm DB Explorer",          "domain": "db.rohan.run.place",            "category": "Core Webapps",        "colors": "#1E40AF → #3B82F6"},
    {"slug": "incidents",     "name": "Incident Viewer",           "domain": "incidents.rohan.run.place",     "category": "Core Webapps",        "colors": "#B91C1C → #EF4444"},
    {"slug": "jobs",          "name": "Jobs & Scheduler",          "domain": "jobs.rohan.run.place",          "category": "Core Webapps",        "colors": "#047857 → #10B981"},
    {"slug": "ui",            "name": "RunUI Design System",       "domain": "ui.rohan.run.place",            "category": "Core Webapps",        "colors": "#2563EB → #7C3AED"},
    {"slug": "internal",      "name": "Internal Homelab Hub",      "domain": "internal.rohan.run.place",      "category": "Core Webapps",        "colors": "#1D4ED8 → #4F46E5"},
    {"slug": "ai-gateway",    "name": "Firm AI Gateway",           "domain": "ai.rohan.run.place",            "category": "AI & Agents",         "colors": "#4338CA → #06B6D4"},
    {"slug": "paperclip",     "name": "Paperclip Agents",          "domain": "paperclip.rohan.run.place",     "category": "AI & Agents",         "colors": "#C2410C → #F59E0B"},
    {"slug": "opencode",      "name": "OpenCode Web IDE",          "domain": "opencode.rohan.run.place",      "category": "AI & Agents",         "colors": "#18181B → #3B82F6"},
    {"slug": "opencode-host", "name": "OpenCode Host (A1)",        "domain": "opencode-host.rohan.run.place", "category": "AI & Agents",         "colors": "#18181B → #10B981"},
    {"slug": "openhands",     "name": "OpenHands",                 "domain": "openhands.rohan.run.place",     "category": "AI & Agents",         "colors": "#EA580C → #FBBF24"},
    {"slug": "auth",          "name": "Authelia SSO",              "domain": "auth.rohan.run.place",          "category": "Identity & Access",   "colors": "#312E81 → #3B82F6"},
    {"slug": "user",          "name": "LLDAP Directory",           "domain": "user.rohan.run.place",          "category": "Identity & Access",   "colors": "#0F766E → #2DD4BF"},
    {"slug": "goto",          "name": "DNS & Gotos",               "domain": "goto.rohan.run.place",          "category": "Identity & Access",   "colors": "#0369A1 → #38BDF8"},
    {"slug": "firewall",      "name": "AdGuard / Firewall",        "domain": "firewall.rohan.run.place",      "category": "Identity & Access",   "colors": "#15803D → #4ADE80"},
    {"slug": "myapps",        "name": "MyApps Workspaces",         "domain": "myapps.rohan.run.place",        "category": "Workspace & Mail",    "colors": "#1D4ED8 → #8B5CF6"},
    {"slug": "browser",       "name": "Cloud Browser",             "domain": "browser.rohan.run.place",       "category": "Workspace & Mail",    "colors": "#0284C7 → #4F46E5"},
    {"slug": "mail",          "name": "SnappyMail Webmail",        "domain": "mail.rohan.run.place",          "category": "Workspace & Mail",    "colors": "#1D4ED8 → #6366F1"},
    {"slug": "mailpit",       "name": "Mailpit Testing",           "domain": "mailpit.rohan.run.place",       "category": "Workspace & Mail",    "colors": "#B45309 → #FBBF24"},
    {"slug": "koel",          "name": "Koel Music",                "domain": "koel.rohan.run.place",          "category": "Workspace & Mail",    "colors": "#BE123C → #9333EA"},
    {"slug": "status",        "name": "Uptime Kuma / Status",      "domain": "status.rohan.run.place",        "category": "Infra & Monitoring",  "colors": "#15803D → #22C55E"},
    {"slug": "metrics",       "name": "Cluster Metrics (Netdata)", "domain": "metrics.rohan.run.place",       "category": "Infra & Monitoring",  "colors": "#0891B2 → #10B981"},
    {"slug": "cockpit",       "name": "Cockpit Linux Admin",       "domain": "cockpit.rohan.run.place",       "category": "Infra & Monitoring",  "colors": "#1E293B → #3B82F6"},
]


def _dist_from_white(r: int, g: int, b: int) -> float:
    return math.sqrt((255 - r) ** 2 + (255 - g) ** 2 + (255 - b) ** 2)


def cutout_outer_white(img: Image.Image, solid_thresh: float = 34.0, feather_thresh: float = 82.0) -> Image.Image:
    """Flood-fill background removal strictly from image borders so pure-white inner glyphs stay 100% opaque."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    visited = bytearray(w * h)
    bg = bytearray(w * h)
    q: deque[Tuple[int, int]] = deque()

    def push(x: int, y: int) -> None:
        i = y * w + x
        if visited[i]:
            return
        r, g, b, _ = px[x, y]
        if _dist_from_white(r, g, b) <= solid_thresh:
            visited[i] = 1
            bg[i] = 1
            q.append((x, y))

    for x in range(w):
        push(x, 0)
        push(x, h - 1)
    for y in range(h):
        push(0, y)
        push(w - 1, y)

    while q:
        x, y = q.popleft()
        if x > 0:
            push(x - 1, y)
        if x + 1 < w:
            push(x + 1, y)
        if y > 0:
            push(x, y - 1)
        if y + 1 < h:
            push(x, y + 1)

    # Smooth 2px anti-aliased transition band around the outer border of the squircle (decontaminate white fringe)
    fringe = set()
    for y in range(h):
        row_off = y * w
        for x in range(w):
            if bg[row_off + x]:
                px[x, y] = (0, 0, 0, 0)
                continue
            # Check 4-neighbors for background contact
            if (
                (x > 0 and bg[row_off + x - 1])
                or (x + 1 < w and bg[row_off + x + 1])
                or (y > 0 and bg[row_off - w + x])
                or (y + 1 < h and bg[row_off + w + x])
            ):
                fringe.add((x, y))

    # Propagate 1 extra pixel inward for clean JPEG-artifact-free edges
    fringe2 = set(fringe)
    for x, y in fringe:
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny * w + nx]:
                fringe2.add((nx, ny))

    for x, y in fringe2:
        r, g, b, _ = px[x, y]
        d = _dist_from_white(r, g, b)
        if d <= solid_thresh:
            px[x, y] = (0, 0, 0, 0)
        elif d < feather_thresh:
            alpha = (d - solid_thresh) / (feather_thresh - solid_thresh)
            # Color unmixing against white background to prevent light edge halos
            nr = max(0, min(255, int(round((r - 255 * (1.0 - alpha)) / max(alpha, 0.08)))))
            ng = max(0, min(255, int(round((g - 255 * (1.0 - alpha)) / max(alpha, 0.08)))))
            nb = max(0, min(255, int(round((b - 255 * (1.0 - alpha)) / max(alpha, 0.08)))))
            px[x, y] = (nr, ng, nb, int(round(alpha * 255)))

    return rgba


def trim_and_pad(img: Image.Image, target_size: int = 512, pad_ratio: float = 0.04) -> Image.Image:
    """Trim transparent borders and center cleanly inside a square canvas."""
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    w, h = img.size
    inner = int(round(target_size * (1.0 - 2.0 * pad_ratio)))
    scale = min(inner / max(w, 1), inner / max(h, 1))
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    canvas.paste(resized, ((target_size - nw) // 2, (target_size - nh) // 2), resized)
    return canvas


def find_raw(slug: str) -> Path | None:
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = RAW_DIR / f"{slug}{ext}"
        if p.is_file():
            return p
    return None


def build_one(svc: Dict[str, str]) -> Dict[str, object] | None:
    slug = svc["slug"]
    raw_path = find_raw(slug)
    if not raw_path:
        print(f"SKIP {slug}: missing raw file")
        return None
    out_dir = ASSETS_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    src = Image.open(raw_path)
    cut = cutout_outer_white(src)
    master = trim_and_pad(cut, target_size=512, pad_ratio=0.04)

    master.save(out_dir / "icon.png", format="PNG", optimize=True)
    master.save(out_dir / "icon.webp", format="WEBP", quality=92, method=6)

    for sz, fn in (
        (256, "icon-256.png"),
        (192, "icon-192.png"),
        (180, "apple-touch-icon.png"),
        (128, "icon-128.png"),
        (64, "favicon-64.png"),
        (32, "favicon-32.png"),
        (16, "favicon-16.png"),
    ):
        im = master.resize((sz, sz), Image.Resampling.LANCZOS)
        im.save(out_dir / fn, format="PNG", optimize=True)

    # Multi-size favicon.ico (16, 32, 48)
    master.save(out_dir / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])

    # Also copy raw untouched source into assets/<slug>/raw.<ext> for raw API convenience? Keep raw in /raw/ and expose manifest URL
    raw_url = f"{PUBLIC_URL_BASE}/raw/{raw_path.name}"
    base = f"{PUBLIC_URL_BASE}/assets/{slug}"
    print(f"OK   {slug:14s} <- {raw_path.name}")
    return {
        **svc,
        "formats": {
            "png_512": f"{base}/icon.png",
            "webp_512": f"{base}/icon.webp",
            "png_256": f"{base}/icon-256.png",
            "icon_192": f"{base}/icon-192.png",
            "apple_touch_icon": f"{base}/apple-touch-icon.png",
            "png_128": f"{base}/icon-128.png",
            "favicon_64": f"{base}/favicon-64.png",
            "favicon_32": f"{base}/favicon-32.png",
            "favicon_16": f"{base}/favicon-16.png",
            "favicon_ico": f"{base}/favicon.ico",
            "raw": raw_url,
        },
        "html_snippet": (
            f'<link rel="icon" type="image/png" sizes="32x32" href="{base}/favicon-32.png">\n'
            f'<link rel="icon" type="image/x-icon" href="{base}/favicon.ico">\n'
            f'<link rel="apple-touch-icon" sizes="180x180" href="{base}/apple-touch-icon.png">'
        ),
    }


def write_gallery(entries: List[Dict[str, object]]) -> None:
    cards = []
    for e in entries:
        f = e["formats"]
        slug = e["slug"]
        cards.append(f"""
        <div class="card" data-search="{slug} {e['name'].lower()} {e['domain'].lower()} {e['category'].lower()}">
          <div class="card-top">
            <img class="main-ico" src="assets/{slug}/icon-128.png" width="56" height="56" alt="{e['name']}">
            <div class="sizes">
              <div class="sz"><img src="assets/{slug}/favicon-32.png" width="32" height="32" alt=""><span>32</span></div>
              <div class="sz"><img src="assets/{slug}/favicon-16.png" width="16" height="16" alt=""><span>16</span></div>
            </div>
          </div>
          <div class="card-title">{e['name']}</div>
          <div class="card-meta mono">{slug} · {e['domain']}</div>
          <div class="card-cat">{e['category']} · <span class="mono">{e['colors']}</span></div>
          <div class="card-actions">
            <a class="chip" href="assets/{slug}/icon.png" target="_blank">PNG</a>
            <a class="chip" href="assets/{slug}/icon.webp" target="_blank">WEBP</a>
            <a class="chip" href="assets/{slug}/favicon.ico" target="_blank">ICO</a>
            <button class="chip copy" data-copy="{f['png_512']}">Copy URL</button>
            <button class="chip copy" data-copy='{e["html_snippet"].replace(chr(10), " ")}'>&lt;link&gt;</button>
          </div>
        </div>""")

    html_doc = f"""<!doctype html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Firm Brand Assets &amp; Raw Icon API — rohan.run.place</title>
  <link rel="icon" type="image/png" sizes="32x32" href="assets/ui/favicon-32.png">
  <link rel="stylesheet" href="https://ui.rohan.run.place/run-ui.css?v=20261221_global">
  <script>(function(){{try{{var c=document.cookie,s=c.indexOf("rui_theme=dark")!==-1?"dark":c.indexOf("rui_theme=light")!==-1?"light":localStorage.getItem("rui-theme"),t=(s==="dark"||s==="light")?s:"dark";document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
  <style>
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:var(--rui-bg,#050507); color:var(--rui-text,#f4f4f6); }}
    .wrap {{ max-width:1360px; margin:0 auto; padding:24px; }}
    .top {{ display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; margin-bottom:18px; padding-bottom:14px; border-bottom:1px solid var(--rui-border,#22222c); }}
    h1 {{ margin:0; font-size:22px; }}
    .sub {{ font-size:13px; color:var(--rui-text-muted,#8a8a98); margin-top:4px; }}
    .bar {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-bottom:16px; }}
    .search {{ height:36px; min-width:260px; padding:0 12px; border-radius:8px; border:1px solid var(--rui-border,#22222c); background:var(--rui-surface,#0c0c10); color:var(--rui-text,#f4f4f6); font-size:13px; outline:none; }}
    .btn {{ height:34px; padding:0 12px; border-radius:7px; border:1px solid var(--rui-border,#22222c); background:var(--rui-surface-subtle,#141419); color:var(--rui-text,#f4f4f6); font-size:12.5px; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; gap:6px; }}
    .btn:hover {{ background:var(--rui-surface-hover,#1b1b22); }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:12px; }}
    .card {{ background:var(--rui-surface,#0c0c10); border:1px solid var(--rui-border,#22222c); border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:7px; }}
    .card-top {{ display:flex; align-items:center; justify-content:space-between; }}
    .main-ico {{ border-radius:12px; }}
    .sizes {{ display:flex; align-items:flex-end; gap:10px; }}
    .sz {{ display:flex; flex-direction:column; align-items:center; gap:3px; font-size:10px; color:var(--rui-text-muted,#8a8a98); }}
    .card-title {{ font-size:14px; font-weight:600; }}
    .card-meta {{ font-size:11.5px; color:var(--rui-text-muted,#8a8a98); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
    .card-cat {{ font-size:11px; color:var(--rui-text-subtle,#6e7781); }}
    .card-actions {{ display:flex; flex-wrap:wrap; gap:5px; margin-top:4px; }}
    .chip {{ font-size:11px; padding:3px 7px; border-radius:6px; border:1px solid var(--rui-border,#22222c); background:var(--rui-surface-subtle,#141419); color:var(--rui-text,#f4f4f6); text-decoration:none; cursor:pointer; }}
    .chip:hover {{ border-color:var(--rui-primary,#3b82f6); color:var(--rui-primary,#3b82f6); }}
    .mono {{ font-family:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace; }}
    .toast {{ position:fixed; bottom:18px; right:18px; padding:8px 14px; border-radius:8px; background:#10b981; color:#050507; font-size:12.5px; font-weight:600; display:none; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <h1>Firm Brand Assets &amp; Icon CDN</h1>
        <div class="sub">{len(entries)} standardized squircle icons · transparent PNG/WEBP + multi-size favicon.ico + raw JSON API</div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a class="btn" href="manifest.json" target="_blank">manifest.json</a>
        <a class="btn" href="https://repo.rohan.run.place/repo/firm-brand" target="_blank">Git Repo ↗</a>
        <button class="btn" id="themeBtn">Toggle Theme</button>
      </div>
    </div>
    <div class="bar">
      <input class="search" id="q" type="search" placeholder="Filter by slug, service, domain, category...">
      <span class="sub mono">Raw base: {PUBLIC_URL_BASE}/assets/&lt;slug&gt;/icon.png | icon.webp | favicon.ico | favicon-32.png</span>
    </div>
    <div class="grid">{''.join(cards)}</div>
  </div>
  <div class="toast" id="toast">Copied!</div>
  <script>
    const q = document.getElementById("q");
    q.addEventListener("input", () => {{
      const v = q.value.trim().toLowerCase();
      document.querySelectorAll(".card").forEach(c => {{
        c.style.display = !v || c.dataset.search.includes(v) ? "" : "none";
      }});
    }});
    document.getElementById("themeBtn").addEventListener("click", () => {{
      const cur = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", cur);
      localStorage.setItem("rui-theme", cur);
      document.cookie = "rui_theme=" + cur + "; Path=/; Max-Age=31536000; SameSite=Lax; Domain=.rohan.run.place";
    }});
    const toast = document.getElementById("toast");
    document.addEventListener("click", async (e) => {{
      const b = e.target.closest(".copy");
      if (!b) return;
      try {{ await navigator.clipboard.writeText(b.dataset.copy); }} catch (_) {{}}
      toast.style.display = "block";
      setTimeout(() => toast.style.display = "none", 1200);
    }});
  </script>
</body>
</html>"""
    (BASE_DIR / "index.html").write_text(html_doc, encoding="utf-8")


def main() -> int:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    entries = []
    for svc in SERVICES:
        res = build_one(svc)
        if res:
            entries.append(res)
    manifest = {
        "schema": "firm-brand/v1",
        "base_url": PUBLIC_URL_BASE,
        "count": len(entries),
        "services": {e["slug"]: e for e in entries},
        "items": entries,
    }
    (BASE_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    write_gallery(entries)
    print(f"\nBUILT {len(entries)} / {len(SERVICES)} services -> {ASSETS_DIR}")

    # Sync built assets + manifest + gallery + raw into RunUI static root for zero-downtime CDN serving
    pub = Path("/home/ubuntu/Workspace/run-ui/brand")
    if pub.parent.is_dir():
        pub.mkdir(parents=True, exist_ok=True)
        for name in ("index.html", "manifest.json"):
            shutil.copy2(BASE_DIR / name, pub / name)
        for sub in ("assets", "raw"):
            dst = pub / sub
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(BASE_DIR / sub, dst)
        print(f"PUBLISHED -> {pub} (https://ui.rohan.run.place/brand/)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
