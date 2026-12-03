"""Genera el cuadro de mando 2025 (M≥4) desde Supabase como página estática adaptable."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.db import connect as db_connect  # noqa: E402

OUT = ROOT / "frontend" / "public" / "dashboard" / "index.html"

SQL_2025 = """
SELECT
    event_id,
    event_time,
    mag,
    depth_km,
    longitude,
    latitude,
    country_id,
    pais_nombre,
    place
FROM bi.v_sismos_actuales
WHERE anio_utc = 2025
  AND fuente = 'usgs'
  AND mag >= 4
  AND NOT es_prueba
ORDER BY event_time
"""

TARGET_DAILY = 50.0
TARGET_STRONG = 150
MONTHS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def mag_band(mag: float) -> str:
    if mag < 5:
        return "4–5"
    if mag < 6:
        return "5–6"
    if mag < 7:
        return "6–7"
    return "≥ 7"


def depth_band(depth: float | None) -> str:
    if depth is None or pd.isna(depth):
        return "Sin dato"
    if depth < 70:
        return "< 70 km"
    if depth < 300:
        return "70–300 km"
    return "≥ 300 km"


def payload(df: pd.DataFrame) -> dict:
    """Empaqueta el catálogo 2025 en filas compactas para filtrado y renderizado cliente."""
    countries_list = sorted(df.loc[df["country_label"] != "En el mar", "country_label"].unique().tolist())
    short = {"Papúa Nueva Guinea": "P. N. Guinea"}
    labels = ["En el mar", *[short.get(c, c) for c in countries_list]]
    idx_map = {"En el mar": 0, **{c: i + 1 for i, c in enumerate(countries_list)}}
    top5 = (
        df.loc[df["country_label"] != "En el mar"]
        .groupby("country_label")
        .size()
        .nlargest(5)
        .index.tolist()
    )
    depth_idx_map = {"< 70 km": 0, "70–300 km": 1, "≥ 300 km": 2}
    # Cada fila: [mes(1-12), mag, depth|None, lon, lat, cIdx, dIdx, fechaUTC, place]
    rows = [
        [
            int(t.month),
            round(float(m), 1),
            None if pd.isna(d) else round(float(d)),
            round(float(lo), 2),
            round(float(la), 2),
            idx_map.get(str(cl), 0),
            depth_idx_map.get(str(db), -1),
            t.strftime("%Y-%m-%d"),
            str(p or "")[:48],
        ]
        for t, m, d, lo, la, cl, db, p in zip(
            df["event_time"],
            df["mag"],
            df["depth_km"],
            df["longitude"],
            df["latitude"],
            df["country_label"],
            df["depth_band"],
            df["place"],
        )
    ]
    return {
        "labels": labels,
        "topCountries": [short.get(c, c) for c in top5],
        "rows": rows,
    }


PAGE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Cuadro de mando 2025 · Observatorio sísmico</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  :root {
    --bg: #070b14;
    --card: #101826;
    --line: rgba(148, 163, 184, .16);
    --ink: #e8eef8;
    --muted: #8ea0b8;
    --teal: #2dd4bf;
    --blue: #38bdf8;
    --amber: #fbbf24;
    --coral: #fb7185;
    --gap: clamp(6px, 0.7vw, 10px);
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; overflow: hidden; background: var(--bg); color: var(--ink);
    font: 13px/1.3 "Segoe UI", system-ui, sans-serif; }
  .app {
    width: 100%;
    height: 100dvh;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto auto minmax(0, 1fr);
    gap: var(--gap);
    padding: var(--gap) clamp(8px, 1.1vw, 16px);
  }
  header {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 12px; min-width: 0;
  }
  header h1 { margin: 0; font-size: clamp(14px, 1.5vw, 18px); letter-spacing: .01em; font-weight: 650; }
  header .titles { min-width: 0; flex: 1 1 360px; }
  header p { margin: 3px 0 0; color: var(--muted); font-size: 12.5px; line-height: 1.3; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .header-actions { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 6px; min-width: 0; max-width: 100%; }
  .filters { display: flex; flex-wrap: wrap; align-items: center; gap: 5px; max-width: 100%; }
  .dd { position: relative; min-width: 0; }
  .dd-trigger {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    padding: 4px 13px 4px 11px; border-radius: 999px;
    border: 1px solid rgba(160, 205, 255, .20); background: var(--card);
    color: var(--ink); font: 600 11.5px/1.25 "Segoe UI", system-ui, sans-serif;
    cursor: pointer; -webkit-tap-highlight-color: transparent;
    transition: border-color .16s ease, background .16s ease, box-shadow .16s ease, color .16s ease;
  }
  .dd-trigger span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 190px; }
  .dd-trigger svg {
    flex-shrink: 0; width: 10px; height: 10px; fill: none; stroke: var(--muted);
    stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    margin-right: 1px; transition: rotate .2s ease, stroke .16s ease;
  }
  .dd-trigger:hover { border-color: rgba(56, 189, 248, .48); background: rgba(56, 189, 248, .14); color: #fff; }
  .dd-trigger:hover svg { stroke: #dbe7f5; }
  .dd-trigger[aria-expanded="true"] svg { rotate: 180deg; stroke: #7dd3fc; }
  .dd-trigger:focus-visible, .dd-trigger[aria-expanded="true"] {
    outline: none; border-color: rgba(56, 189, 248, .7);
    box-shadow: 0 0 0 3px rgba(56, 189, 248, .16);
  }
  .dd-menu {
    position: fixed; z-index: 2000; inset: auto; margin: 0; padding: 5px;
    display: none; flex-direction: column; gap: 5px; border-radius: 12px;
    border: 1px solid rgba(160, 205, 255, .24);
    background:
      linear-gradient(160deg, rgba(120, 180, 255, .12), transparent 45%),
      rgba(8, 18, 36, .88);
    backdrop-filter: blur(18px) saturate(1.5);
    -webkit-backdrop-filter: blur(18px) saturate(1.5);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, .16), 0 14px 34px rgba(0, 0, 0, .55);
    color: var(--ink); font: inherit; overflow: hidden;
    touch-action: pan-y; overscroll-behavior: contain;
  }
  .dd-menu.open { display: flex; animation: menu-in .16s ease-out; }
  @keyframes menu-in { from { opacity: 0; translate: 0 -4px; } to { opacity: 1; translate: 0 0; } }
  .dd-menu input {
    flex-shrink: 0; height: 28px; padding: 0 8px; border-radius: 8px;
    border: 1px solid rgba(160, 205, 255, .18);
    background: rgba(3, 10, 24, .55); color: var(--ink);
    font: inherit; font-size: 11.5px;
  }
  .dd-menu input::placeholder { color: var(--muted); }
  .dd-menu input:focus { outline: none; border-color: rgba(56, 189, 248, .7); }
  .dd-menu ul {
    min-height: 0; margin: 0; padding: 3px 0; list-style: none;
    overflow-y: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch;
  }
  .dd-menu ul.scrollable {
    padding: 6px 0;
    -webkit-mask: linear-gradient(to bottom, transparent 0px, #000 12px, #000 calc(100% - 12px), transparent 100%);
    mask: linear-gradient(to bottom, transparent 0px, #000 12px, #000 calc(100% - 12px), transparent 100%);
  }
  .dd-menu ul::-webkit-scrollbar { width: 6px; }
  .dd-menu ul::-webkit-scrollbar-thumb { border-radius: 999px; background: rgba(56, 189, 248, .38); }
  .dd-menu li {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 6px 8px; border-radius: 8px; font-size: 11.5px;
    cursor: pointer; -webkit-tap-highlight-color: transparent;
  }
  .dd-menu li small { font-size: 10px; line-height: 1.3; color: var(--muted); font-variant-numeric: tabular-nums; flex-shrink: 0; }
  .dd-menu li.active, .dd-menu li:hover { background: rgba(56, 189, 248, .16); }
  .dd-menu li[aria-selected="true"] span { font-weight: 650; color: #7dd3fc; }
  .dd-menu li.none { justify-content: center; color: var(--muted); cursor: default; }
  nav { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 6px; max-width: 100%; }
  nav a {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 10px; border-radius: 999px;
    border: 1px solid var(--line); background: var(--card);
    color: var(--ink); text-decoration: none; font-weight: 600; font-size: 11.5px; line-height: 1.25;
    transition: border-color .16s ease, background .16s ease, color .16s ease;
  }
  nav a:hover, nav a:focus-visible { border-color: rgba(56, 189, 248, .48); background: rgba(56, 189, 248, .14); color: #fff; outline: none; }
  nav a:active { background: rgba(56, 189, 248, .24); }
  .kpis { min-width: 0; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--gap); }
  .kpi {
    background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    padding: 8px 12px 7px; min-width: 0;
  }
  .kpi span { display: block; color: var(--muted); font-size: 11px; letter-spacing: .04em; text-transform: uppercase; }
  .kpi strong { display: block; margin-top: 1px; font-size: clamp(22px, 2.4vw, 34px); font-weight: 650; font-variant-numeric: tabular-nums; letter-spacing: -.03em; }
  .kpi em { font-style: normal; color: var(--muted); font-size: 11px; }
  .kpi .up { color: var(--teal); }
  .kpi .down { color: var(--coral); }
  .kpi.amber strong { color: var(--amber); }
  .board {
    min-width: 0; min-height: 0;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr);
    grid-template-rows: .68fr 1.62fr .78fr;
    gap: var(--gap);
  }
  .card {
    min-width: 0; min-height: 0; overflow: hidden;
    background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    display: grid; grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr); padding: 8px 10px 6px;
  }
  .card h2 { margin: 0 0 2px; font-size: 15px; font-weight: 650; color: #dbe7f5; }
  .plot { min-width: 0; min-height: 0; width: 100%; height: 100%; overflow: hidden; }
  .board > .monthly { grid-column: 1 / 4; }
  .board > .mag { grid-column: 4; }
  .board > .map { grid-column: 1 / 4; }
  .board > .countries { grid-column: 4; }
  .board > .depth { grid-column: 1; }
  .board > .events { grid-column: 2 / 5; }
  .depth .plot { align-self: center; }
  table { width: 100%; border-collapse: collapse; height: 100%; table-layout: fixed; }
  .events th:nth-child(1), .events td:nth-child(1) { width: 22%; }
  .events th:nth-child(2), .events td:nth-child(2) { width: 10%; }
  .events th:nth-child(3), .events td:nth-child(3) { width: 8%; }
  .events th:nth-child(5), .events td:nth-child(5) { width: 18%; }
  th, td { text-align: left; padding: 0 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  th { color: var(--muted); font-weight: 600; font-size: 11px; border-bottom: 1px solid var(--line); }
  td { font-size: 12px; border-bottom: 1px solid rgba(148,163,184,.08); }
  td.mag { color: var(--amber); font-weight: 700; font-variant-numeric: tabular-nums; }
  tr:last-child td { border-bottom: 0; }
  .events .body { min-width: 0; min-height: 0; width: 100%; overflow: hidden; display: flex; }
  @media (max-width: 980px) {
    .board { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); grid-template-rows: .62fr 1.45fr .62fr .62fr; }
    .board > .monthly { grid-column: 1; grid-row: 1; }
    .board > .mag { grid-column: 2; grid-row: 1; }
    .board > .map { grid-column: 1 / -1; grid-row: 2; }
    .board > .countries { grid-column: 1; grid-row: 3; }
    .board > .depth { grid-column: 2; grid-row: 3; }
    .board > .events { grid-column: 1 / -1; grid-row: 4; }
    .depth .plot { max-height: none; }
    header { flex-wrap: wrap; gap: 6px 12px; }
    header .titles { flex: 1 1 100%; }
    header p { white-space: normal; font-size: 11px; }
    .header-actions { width: 100%; justify-content: flex-start; }
    nav { justify-content: flex-start; }
  }
  @media (max-width: 680px) {
    html, body { overflow-x: hidden; }
    .kpis { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .kpi { padding: 6px 7px; }
    .kpi span { font-size: 9px; letter-spacing: 0; }
    .kpi strong { font-size: clamp(14px, 4.4vw, 20px); }
    .kpi em { display: none; }
    .board { grid-template-rows: 1fr .95fr .9fr 1fr; }
    .card { padding: 5px 6px 4px; border-radius: 10px; }
    .card h2 { font-size: 12px; }
    th, td { font-size: 9px; padding: 0 3px; }
    .events th:nth-child(5), .events td:nth-child(5) { display: none; }
    .dd-trigger { font-size: 10px; padding: 3px 10px 3px 9px; gap: 5px; max-width: 100%; }
    nav { gap: 4px; }
    nav a { font-size: 10px; padding: 3px 7px; }
  }
  /* El distintivo de Netlify es un iframe fijo que tapa la tabla inferior derecha */
  #nl-badge-frame,
  iframe[title="Powered by Netlify"] {
    display: none !important;
  }
</style>
</head>
<body>
<div class="app">
  <header>
    <div class="titles">
      <h1>Observatorio sísmico · 2025</h1>
      <p id="sub"></p>
    </div>
    <div class="header-actions">
      <div class="filters" aria-label="Filtros del catálogo 2025">
        <div class="dd" id="dd-period"></div>
        <div class="dd" id="dd-mag"></div>
        <div class="dd" id="dd-scope"></div>
      </div>
      <nav aria-label="Recursos del observatorio">
        <a href="/">← Observatorio 3D</a>
        <a href="https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb" target="_blank" rel="noopener noreferrer">Cuaderno Colab</a>
        <a href="https://github.com/Almucero/Observatorio-Sismico/blob/main/docs/memoria.md" target="_blank" rel="noopener noreferrer">Memoria</a>
        <a href="https://github.com/Almucero/Observatorio-Sismico" target="_blank" rel="noopener noreferrer">GitHub</a>
        <a href="https://youtu.be/cgk_DfAwjEM" target="_blank" rel="noopener noreferrer">Vídeo</a>
      </nav>
    </div>
  </header>
  <section class="kpis" id="kpis"></section>
  <section class="board">
    <article class="card monthly"><h2>Evolución mensual</h2><div id="monthly" class="plot"></div></article>
    <article class="card mag"><h2>Por magnitud</h2><div id="mags" class="plot"></div></article>
    <article class="card map"><h2>Epicentros</h2><div id="map" class="plot"></div></article>
    <article class="card countries"><h2>Top países</h2><div id="countries" class="plot"></div></article>
    <article class="card depth"><h2>Profundidad</h2><div id="depth" class="plot"></div></article>
    <article class="card events"><h2>Mayores magnitudes</h2><div class="body" id="events"></div></article>
  </section>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
const RAW = JSON.parse(document.getElementById("data").textContent);
const MONTHS_ES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"];
const DEPTH_CATS = ["< 70 km", "70–300 km", "≥ 300 km"];
const MAG_CATS = ["4–5", "5–6", "6–7", "≥ 7"];
const BASE_TOTAL = RAW.rows.length;
const BASE_DAILY = BASE_TOTAL / 365;
const BASE_STRONG = RAW.rows.reduce((s, r) => s + (r[1] >= 6 ? 1 : 0), 0);

const ink = "#dbe7f5", muted = "#8ea0b8", grid = "rgba(148,163,184,.12)";
const BLUE = "#38bdf8", TEAL = "#2dd4bf", AMBER = "#fbbf24", CORAL = "#fb7185";
const base = { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  font: { family: "Segoe UI, system-ui, sans-serif", color: muted, size: 11 },
  margin: { t: 8, r: 8, b: 28, l: 36 }, showlegend: false };
const axis = { gridcolor: grid, zeroline: false, tickfont: { size: 10, color: muted }, fixedrange: true };
const cfg = { responsive: true, displayModeBar: false };

const miles = (n) => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
const esNum = (n, dec = 2) => n.toLocaleString("es-ES", { minimumFractionDigits: dec, maximumFractionDigits: dec });
const sign = (n) => (n > 0 ? "▲ " : n < 0 ? "▼ " : "") + Math.abs(n).toLocaleString("es-ES", { maximumFractionDigits: 1 });

const plainText = (t) => t.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
const ddInstances = [];

function createDropdown(host, cfgDd) {
  let value = cfgDd.value;
  let open = false;
  let query = "";
  let active = 0;
  let lastW = innerWidth;

  const trigger = document.createElement("button");
  trigger.type = "button";
  trigger.className = "dd-trigger";
  trigger.setAttribute("aria-haspopup", "listbox");
  trigger.setAttribute("aria-label", cfgDd.label);
  trigger.setAttribute("aria-expanded", "false");
  const trigLbl = document.createElement("span");
  trigger.append(trigLbl);
  trigger.insertAdjacentHTML("beforeend", '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3 4.5 6 7.5 9 4.5"/></svg>');

  const menu = document.createElement("div");
  menu.className = "dd-menu";
  let searchEl = null;
  if (cfgDd.searchable) {
    searchEl = document.createElement("input");
    searchEl.type = "text";
    searchEl.placeholder = "Buscar…";
    searchEl.autocomplete = "off";
    searchEl.setAttribute("aria-label", `Buscar: ${cfgDd.label}`);
    menu.append(searchEl);
  }
  const ul = document.createElement("ul");
  ul.setAttribute("role", "listbox");
  ul.setAttribute("aria-label", cfgDd.label);
  menu.append(ul);
  host.append(trigger);
  document.body.append(menu);

  const visibleOpts = () => {
    const q = plainText(query);
    return q ? cfgDd.options.filter(o => plainText(o.label + " " + (o.short || "")).includes(q)) : cfgDd.options;
  };
  const selectedOpt = () => cfgDd.options.find(o => o.value === value) || cfgDd.options[0];
  const syncTrigger = () => {
    const sel = selectedOpt();
    trigLbl.textContent = sel ? (sel.short || sel.label) : "—";
  };

  function renderList() {
    const opts = visibleOpts();
    ul.innerHTML = "";
    if (!opts.length) {
      const li = document.createElement("li");
      li.className = "none";
      li.textContent = "Sin resultados";
      ul.append(li);
      ul.classList.remove("scrollable");
      return;
    }
    if (active >= opts.length) active = 0;
    opts.forEach((opt, i) => {
      const li = document.createElement("li");
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", String(opt.value === value));
      if (i === active) li.className = "active";
      const sp = document.createElement("span");
      sp.textContent = opt.label;
      li.append(sp);
      if (opt.hint) {
        const sm = document.createElement("small");
        sm.textContent = opt.hint;
        li.append(sm);
      }
      li.addEventListener("mousemove", () => {
        if (active === i) return;
        ul.querySelector("li.active")?.classList.remove("active");
        active = i;
        li.classList.add("active");
      });
      li.addEventListener("click", (ev) => {
        ev.stopPropagation();
        pick(opt);
      });
      ul.append(li);
    });
    ul.classList.toggle("scrollable", opts.length > 7);
  }

  function updatePos() {
    const box = trigger.getBoundingClientRect();
    const maxW = innerWidth - 16;
    const width = Math.min(maxW, Math.max(box.width, cfgDd.searchable ? 220 : 185));
    menu.style.width = `${width}px`;
    const fitsRight = box.left + width <= innerWidth - 8;
    menu.style.left = `${Math.max(8, fitsRight ? box.left : box.right - width)}px`;
    const below = innerHeight - box.bottom - 18;
    const above = box.top - 18;
    if (below < 150 && above > below) {
      menu.style.top = "auto";
      menu.style.bottom = `${innerHeight - box.top + 6}px`;
      menu.style.maxHeight = `${Math.max(120, Math.min(340, above))}px`;
    } else {
      menu.style.bottom = "auto";
      menu.style.top = `${box.bottom + 6}px`;
      menu.style.maxHeight = `${Math.max(120, Math.min(340, below))}px`;
    }
  }

  function pick(opt) {
    value = opt.value;
    syncTrigger();
    closeMenu();
    trigger.focus();
    cfgDd.onChange(value);
  }

  function closeMenu() {
    if (!open) return;
    open = false;
    menu.classList.remove("open");
    trigger.setAttribute("aria-expanded", "false");
  }

  function openMenu() {
    if (open) return;
    ddInstances.forEach(fn => fn !== closeMenu && fn());
    open = true;
    query = "";
    if (searchEl) searchEl.value = "";
    active = Math.max(0, cfgDd.options.findIndex(o => o.value === value));
    renderList();
    updatePos();
    menu.classList.add("open");
    trigger.setAttribute("aria-expanded", "true");
    if (innerWidth > 600 && searchEl) searchEl.focus();
    requestAnimationFrame(() => ul.querySelector("li.active")?.scrollIntoView({ block: "nearest" }));
  }

  ddInstances.push(closeMenu);

  trigger.addEventListener("click", (ev) => {
    ev.preventDefault();
    ev.stopPropagation();
    open ? closeMenu() : openMenu();
  });

  document.addEventListener("pointerdown", (ev) => {
    if (open && !trigger.contains(ev.target) && !menu.contains(ev.target)) closeMenu();
  });

  if (searchEl) {
    searchEl.addEventListener("input", () => {
      query = searchEl.value;
      active = 0;
      renderList();
    });
  }

  const handleKey = (ev) => {
    if (!open) {
      if (ev.target === trigger && (ev.key === "ArrowDown" || ev.key === "Enter" || ev.key === " ")) {
        openMenu();
        ev.preventDefault();
      }
      return;
    }
    const opts = visibleOpts();
    const step = ev.key === "ArrowDown" ? 1 : ev.key === "ArrowUp" ? -1 : 0;
    if (step && opts.length) {
      active = Math.max(0, Math.min(opts.length - 1, active + step));
      renderList();
      requestAnimationFrame(() => ul.querySelector("li.active")?.scrollIntoView({ block: "nearest" }));
    } else if (ev.key === "Enter" && opts[active]) {
      pick(opts[active]);
    } else if (ev.key === "Escape") {
      closeMenu();
      trigger.focus();
    } else {
      return;
    }
    ev.preventDefault();
  };
  host.addEventListener("keydown", handleKey);
  menu.addEventListener("keydown", handleKey);

  addEventListener("resize", () => {
    if (innerWidth !== lastW) { lastW = innerWidth; closeMenu(); }
  });

  syncTrigger();
  return {
    getValue: () => value,
    getLabel: () => { const s = selectedOpt(); return s ? (s.short || s.label) : ""; },
    setValue: (v) => { value = v; syncTrigger(); },
  };
}

const qCounts = [0, 0, 0, 0];
const mCounts = [0, 0, 0];
const cTotals = new Map();
let landTotal = 0;
for (let i = 0; i < RAW.rows.length; i++) {
  const r = RAW.rows[i];
  qCounts[Math.floor((r[0] - 1) / 3)]++;
  if (r[1] < 5) mCounts[0]++;
  if (r[1] >= 5) mCounts[1]++;
  if (r[1] >= 6) mCounts[2]++;
  if (r[5] !== 0) {
    landTotal++;
    cTotals.set(r[5], (cTotals.get(r[5]) || 0) + 1);
  }
}
const allCountriesOpts = [...cTotals.entries()]
  .sort((a, b) => b[1] - a[1])
  .map(([idx, cnt]) => ({
    value: `c:${RAW.labels[idx]}`,
    label: RAW.labels[idx],
    short: `País: ${RAW.labels[idx]}`,
    hint: miles(cnt),
  }));

const ddPeriod = createDropdown(document.getElementById("dd-period"), {
  label: "Periodo",
  value: "all",
  options: [
    { value: "all", label: "Periodo: 2025", hint: miles(BASE_TOTAL) },
    { value: "q1", label: "T1 · Ene–Mar", hint: miles(qCounts[0]) },
    { value: "q2", label: "T2 · Abr–Jun", hint: miles(qCounts[1]) },
    { value: "q3", label: "T3 · Jul–Sep", hint: miles(qCounts[2]) },
    { value: "q4", label: "T4 · Oct–Dic", hint: miles(qCounts[3]) },
  ],
  onChange: () => draw(),
});

const ddMag = createDropdown(document.getElementById("dd-mag"), {
  label: "Magnitud",
  value: "all",
  options: [
    { value: "all", label: "Mag: Todas (≥4)", hint: miles(BASE_TOTAL) },
    { value: "4-5", label: "Mag: 4–5", hint: miles(mCounts[0]) },
    { value: "ge5", label: "Mag: ≥ 5", hint: miles(mCounts[1]) },
    { value: "ge6", label: "Mag: ≥ 6 (Fuertes)", hint: miles(mCounts[2]) },
  ],
  onChange: () => draw(),
});

const ddScope = createDropdown(document.getElementById("dd-scope"), {
  label: "Ámbito o país",
  searchable: true,
  value: "all",
  options: [
    { value: "all", label: "Ámbito: Global", hint: miles(BASE_TOTAL) },
    { value: "land", label: "En tierra", hint: miles(landTotal) },
    { value: "sea", label: "En el mar", hint: miles(BASE_TOTAL - landTotal) },
    ...allCountriesOpts,
  ],
  onChange: () => draw(),
});

let currentMonths = MONTHS_ES;
let currentYTop = 2700;
let mapZoomBound = false;

function computeAgg() {
  const pVal = ddPeriod.getValue();
  const mVal = ddMag.getValue();
  const sVal = ddScope.getValue();
  const monthBounds = pVal === "q1" ? [1, 3] : pVal === "q2" ? [4, 6] : pVal === "q3" ? [7, 9] : pVal === "q4" ? [10, 12] : [1, 12];
  const nMonths = monthBounds[1] - monthBounds[0] + 1;
  const cFilterIdx = sVal.startsWith("c:") ? RAW.labels.indexOf(sVal.slice(2)) : -1;

  const sub = [];
  const monthly = new Array(12).fill(0);
  const magBins = [0, 0, 0, 0];
  const depthBins = [0, 0, 0];
  const cCounts = new Map();
  let withCountry = 0, strong = 0, maxMag = 0, sumMag = 0;

  for (let i = 0; i < RAW.rows.length; i++) {
    const r = RAW.rows[i];
    if (r[0] < monthBounds[0] || r[0] > monthBounds[1]) continue;
    if (mVal === "4-5" && r[1] >= 5) continue;
    if (mVal === "ge5" && r[1] < 5) continue;
    if (mVal === "ge6" && r[1] < 6) continue;
    if (sVal === "land" && r[5] === 0) continue;
    if (sVal === "sea" && r[5] !== 0) continue;
    if (cFilterIdx >= 0 && r[5] !== cFilterIdx) continue;

    sub.push(r);
    monthly[r[0] - 1]++;
    if (r[1] < 5) magBins[0]++;
    else if (r[1] < 6) magBins[1]++;
    else if (r[1] < 7) magBins[2]++;
    else magBins[3]++;
    if (r[6] >= 0) depthBins[r[6]]++;
    if (r[5] !== 0) {
      withCountry++;
      cCounts.set(r[5], (cCounts.get(r[5]) || 0) + 1);
    }
    if (r[1] >= 6) strong++;
    if (r[1] > maxMag) maxMag = r[1];
    sumMag += r[1];
  }

  // Para país concreto se conserva la comparativa Top 8 de ese periodo/magnitud
  const rankCounts = new Map();
  if (cFilterIdx >= 0) {
    for (let i = 0; i < RAW.rows.length; i++) {
      const r = RAW.rows[i];
      if (r[0] < monthBounds[0] || r[0] > monthBounds[1]) continue;
      if (mVal === "4-5" && r[1] >= 5) continue;
      if (mVal === "ge5" && r[1] < 5) continue;
      if (mVal === "ge6" && r[1] < 6) continue;
      if (r[5] !== 0) rankCounts.set(r[5], (rankCounts.get(r[5]) || 0) + 1);
    }
  }

  const total = sub.length;
  const days = Math.max(Math.round(365 * nMonths / 12), 1);
  const daily = total / days;
  const inSea = total - withCountry;
  const coverage = total ? Math.round(1000 * withCountry / total) / 10 : 0;
  const meanMag = total ? sumMag / total : 0;
  const isGlobalRate = (mVal === "all" && sVal === "all");
  const refMonth = isGlobalRate ? Math.round(50 * 30.44) : Math.max(Math.round(total / Math.max(nMonths, 1)), 1);

  const monthSeries = monthly.map((v, i) => (i + 1 >= monthBounds[0] && i + 1 <= monthBounds[1] ? v : null));
  const useRank = cFilterIdx >= 0 ? rankCounts : cCounts;
  let countryArr = [...useRank.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8).reverse();
  let cNames = countryArr.map(([idx]) => RAW.labels[idx]);
  let cVals = countryArr.map(([, v]) => v);
  if (!cNames.length) {
    cNames = ["En el mar"];
    cVals = [inSea];
  }
  const highlightName = cFilterIdx >= 0 ? RAW.labels[cFilterIdx] : null;
  const cColors = cNames.map(nm => highlightName ? (nm === highlightName ? AMBER : "rgba(148,163,184,0.28)") : BLUE);

  // Muestra determinista hasta 2.200 eventos para el mapa
  const maxPts = 2200;
  let sample = sub;
  if (total > maxPts) {
    sample = [];
    const stride = total / maxPts;
    for (let k = 0; k < maxPts; k++) sample.push(sub[Math.floor(k * stride)]);
  }
  const topEvents = [...sub].sort((a, b) => b[1] - a[1]).slice(0, 6);

  const labelParts = [];
  if (pVal !== "all") labelParts.push(ddPeriod.getLabel());
  if (mVal !== "all") labelParts.push(ddMag.getLabel());
  if (sVal !== "all") labelParts.push(ddScope.getLabel());
  const viewTag = labelParts.length ? labelParts.join(" · ") : "Todo 2025 · M ≥ 4";

  return {
    total, nMonths, daily, withCountry, inSea, coverage, strong, maxMag, meanMag,
    refMonth, monthBounds, isGlobalRate, mVal, viewTag,
    monthSeries, magBins, depthBins, cNames, cVals, cColors, sample, topEvents,
  };
}

function fit(id) {
  const el = document.getElementById(id);
  const card = el.parentElement;
  const title = card.querySelector("h2").offsetHeight;
  el.style.height = Math.max(48, card.clientHeight - title - 14) + "px";
  return { w: Math.max(120, Math.floor(card.clientWidth - 16)), h: Math.max(48, card.clientHeight - title - 14) };
}

function monthTicks() {
  const w = document.getElementById("monthly").clientWidth;
  const step = w < 320 ? 3 : w < 560 ? 2 : 1;
  return currentMonths.filter((_, i) => i % step === 0);
}

function draw() {
const A = computeAgg();
const pctCat = Math.round(1000 * A.total / Math.max(BASE_TOTAL, 1)) / 10;
const avgM = Math.round(A.total / Math.max(A.nMonths, 1));
const k1Note = A.total === BASE_TOTAL
  ? `${esNum(A.coverage, 1)}% tierra · ~${miles(avgM)}/mes`
  : `${esNum(pctCat, 1)}% del anual · ~${miles(avgM)}/mes`;

let k2Note = "", k2Tone = "";
if (A.isGlobalRate) {
  const dpct = A.total ? Math.round((A.daily / 50 - 1) * 1000) / 10 : 0;
  k2Tone = dpct >= 0 ? "up" : "down";
  k2Note = `${sign(dpct)}% · objetivo 50/día`;
} else {
  const prate = Math.round(1000 * A.daily / Math.max(BASE_DAILY, 0.01)) / 10;
  k2Note = `${esNum(prate, 1)}% del ritmo (${esNum(BASE_DAILY)}/d)`;
}

const dmag = Math.round((A.maxMag - A.meanMag) * 10) / 10;
const k3Note = dmag > 0 ? `+${esNum(dmag, 1)} vs media (M ${esNum(A.meanMag, 1)})` : `media M ${esNum(A.meanMag, 1)}`;

let k4Note = "", k4Tone = "";
if (A.mVal === "4-5") {
  k4Note = "banda < M 6 · ref. 150/año";
} else if (A.isGlobalRate) {
  const refS = Math.max(Math.round(150 * A.nMonths / 12), 1);
  const sdel = A.strong - refS;
  k4Tone = sdel <= 0 ? "down" : "up";
  k4Note = `${sdel > 0 ? "+" : ""}${sdel} · referencia ${A.nMonths === 12 ? "150/año" : refS + "/trim."}`;
} else {
  const pstr = Math.round(1000 * A.strong / Math.max(BASE_STRONG, 1)) / 10;
  k4Note = `${esNum(pstr, 1)}% de ${BASE_STRONG} fuertes`;
}

document.getElementById("sub").textContent =
  `USGS 2025 · ${A.viewTag} · ${miles(A.total)} sismos · ${esNum(A.coverage, 1)}% tierra (${miles(A.withCountry)}) · ${esNum(100 - A.coverage, 1)}% mar (${miles(A.inSea)})`;

document.getElementById("kpis").innerHTML = [
  ["Terremotos", miles(A.total), k1Note, ""],
  ["Media diaria", esNum(A.daily), k2Note, k2Tone],
  ["Máxima mag.", esNum(A.maxMag, 1), k3Note, "amber"],
  ["Fuertes M≥6", miles(A.strong), k4Note, k4Tone],
].map(([label, value, note, tone]) => `
  <div class="kpi ${tone === "amber" ? "amber" : ""}">
    <span>${label}</span><strong>${value}</strong>
    <em class="${tone === "up" || tone === "down" ? tone : ""}">${note}</em>
  </div>`).join("");

const sz = Object.fromEntries(["monthly", "mags", "map", "countries", "depth"].map(id => [id, fit(id)]));
const yVals = A.monthSeries.filter(v => v !== null);
currentYTop = Math.max(...yVals, A.refMonth, 5);
const yStep = currentYTop > 1500 ? 1000 : currentYTop > 500 ? 500 : currentYTop > 150 ? 100 : currentYTop > 75 ? 50 : currentYTop > 30 ? 20 : currentYTop > 12 ? 10 : 5;
const yTicks = [0];
for (let v = yStep; v <= currentYTop; v += yStep) yTicks.push(v);

Plotly.react("monthly", [{
  x: MONTHS_ES, y: A.monthSeries, mode: "lines",
  line: { color: BLUE, width: 2.5, shape: "spline" },
  fill: "tozeroy", fillcolor: "rgba(56,189,248,.16)",
  hovertemplate: "%{x} 2025: %{y:,} sismos<extra></extra>"
}, {
  x: [MONTHS_ES[0], MONTHS_ES.at(-1)], y: [A.refMonth, A.refMonth],
  mode: "lines", line: { color: muted, width: 1, dash: "dot" },
  hovertemplate: "Referencia mensual: %{y:,} sismos/mes<extra></extra>"
}], { ...base, width: sz.monthly.w, height: sz.monthly.h, margin: { t: 8, r: 12, b: 28, l: 44 },
  xaxis: { ...axis, tickangle: 0, tickmode: "array", tickvals: monthTicks(), ticklabelstandoff: 4 },
  yaxis: { ...axis, automargin: true, ticklabelstandoff: 8, rangemode: "tozero", range: [0, currentYTop * 1.15], tickmode: "array",
    tickvals: yTicks, ticktext: yTicks.map(v => v === 0 ? "0" : v >= 1000 && v % 1000 === 0 ? `${v / 1000}k` : String(v)) } }, cfg);

const magMax = Math.max(...A.magBins, 1);
Plotly.react("mags", [{
  x: MAG_CATS, y: A.magBins, type: "bar",
  marker: { color: [BLUE, TEAL, AMBER, CORAL] },
  text: A.magBins.map(miles), textposition: "outside",
  textfont: { color: ink, size: 10 }, cliponaxis: false,
  hovertemplate: "Banda M %{x}<br>Sismos: %{y:,}<extra></extra>"
}], { ...base, width: sz.mags.w, height: sz.mags.h, margin: { t: 18, r: 8, b: 28, l: 8 },
  xaxis: { ...axis, type: "category", tickfont: { size: 10, color: ink } },
  yaxis: { ...axis, showticklabels: false, showgrid: false, rangemode: "tozero", range: [0, magMax * 1.24] } }, cfg);

const mapGd = document.getElementById("map");
const mapFloor = 1;
const mCustom = A.sample.map(r => [r[7], r[1].toFixed(1), r[2] === null ? "—" : String(r[2]), RAW.labels[r[5]]]);
Plotly.react(mapGd, [{
  type: "scattergeo",
  lon: A.sample.map(r => r[3]), lat: A.sample.map(r => r[4]),
  text: A.sample.map(r => r[8]),
  customdata: mCustom, mode: "markers",
  marker: {
    size: A.sample.map(r => Math.max(innerWidth < 700 ? 3.5 : 4.5, (r[1] - 3.6) * (innerWidth < 700 ? 1.7 : 2.4))),
    color: A.sample.map(r => r[1]),
    colorscale: [[0, "#134e4a"], [.45, TEAL], [1, AMBER]], cmin: 4, cmax: 8,
    opacity: .8, line: { width: 0 }
  },
  hovertemplate: "<b>%{text}</b><br>Fecha: %{customdata[0]} UTC<br>Magnitud: M %{customdata[1]} · Profundidad: %{customdata[2]} km<br>Ámbito: %{customdata[3]}<extra></extra>"
}], { ...base, width: sz.map.w, height: sz.map.h, margin: { t: 0, r: 0, b: 0, l: 0 },
  geo: {
    projection: { type: "equirectangular", scale: mapFloor },
    domain: { x: [0, 1], y: [0, 1] },
    lataxis: { range: [-58, 78], showgrid: false },
    lonaxis: { range: [-180, 180], showgrid: false },
    showland: true, landcolor: "#0c1422",
    showocean: true, oceancolor: "#070b14",
    showcountries: true, countrycolor: "#334155",
    showcoastlines: true, coastlinewidth: .6, coastlinecolor: "#475569",
    showframe: true, framecolor: "#334155", framewidth: 1,
    bgcolor: "rgba(0,0,0,0)"
  } }, { ...cfg, scrollZoom: true }).then(() => {
  if (mapZoomBound) return;
  mapZoomBound = true;
  const geo = mapGd._fullLayout.geo;
  const baseView = {
    "geo.projection.scale": mapFloor,
    "geo.center.lon": geo.center.lon,
    "geo.center.lat": geo.center.lat,
    "geo.projection.rotation.lon": geo.projection.rotation.lon || 0,
    "geo.projection.rotation.lat": geo.projection.rotation.lat || 0
  };
  let locking = false;
  const mapScale = () => {
    const sub = mapGd._fullLayout?.geo?._subplot;
    if (!sub?.projection?.scale || !sub.fitScale) return mapFloor;
    return sub.projection.scale() / sub.fitScale;
  };
  const restoreMap = () => {
    if (locking) return;
    locking = true;
    Plotly.relayout(mapGd, baseView).then(() => { locking = false; });
  };
  addEventListener("wheel", (ev) => {
    if (locking || !mapGd.contains(ev.target)) return;
    const delta = -ev.deltaY * (ev.deltaMode ? 120 : 1);
    const next = mapScale() * Math.pow(2, delta * 0.002);
    if (next < mapFloor - 1e-3) {
      ev.preventDefault();
      ev.stopPropagation();
      if (mapScale() > mapFloor + 0.015) restoreMap();
    }
  }, { capture: true, passive: false });
  mapGd.on("plotly_relayout", (ev) => {
    const scale = ev["geo.projection.scale"];
    if (typeof scale === "number" && scale < mapFloor - 1e-3) restoreMap();
  });
});

const countryMax = Math.max(...A.cVals, 1);
const narrow = innerWidth < 700;
Plotly.react("countries", [{
  type: "bar", orientation: "h", y: A.cNames, x: A.cVals,
  marker: { color: A.cColors, line: { width: 0 } },
  text: A.cVals.map(miles),
  textposition: "outside",
  textfont: { color: ink, size: narrow ? 11 : 13 },
  cliponaxis: false,
  hovertemplate: "%{y}: %{x:,} sismos<extra></extra>"
}], { ...base, width: sz.countries.w, height: sz.countries.h, bargap: 0.36,
  margin: { t: 8, r: narrow ? 4 : 8, b: 8, l: narrow ? 2 : 8 },
  xaxis: { ...axis, autorange: false, range: [0, countryMax * (narrow ? 1.58 : 1.32)], showticklabels: false, showgrid: false, zeroline: false },
  yaxis: { ...axis, type: "category", categoryorder: "array", categoryarray: A.cNames, automargin: true, ticklabelstandoff: 14, tickfont: { size: narrow ? 10 : 12, color: ink } } }, cfg);

const dMax = Math.max(...A.depthBins, 1);
const dPcts = A.depthBins.map(v => A.total ? Math.round(100 * v / A.total) : 0);
const dHover = A.depthBins.map(v => `${miles(v)} (${esNum(A.total ? 100 * v / A.total : 0, 1)}%)`);
const dCats = narrow ? ["<70", "70–300", "≥300"] : DEPTH_CATS;
Plotly.react("depth", [{
  type: "bar", x: dCats, y: A.depthBins,
  marker: { color: [BLUE, TEAL, AMBER] },
  text: A.depthBins.map((v, i) => `<b>${dPcts[i]}%</b><br>${miles(v)}`),
  textposition: "outside",
  textfont: { size: narrow ? 9 : 10.5, color: ink },
  cliponaxis: false,
  customdata: dHover,
  hovertemplate: "Profundidad %{x}<br>Sismos: %{customdata}<extra></extra>"
}], { ...base, width: sz.depth.w, height: sz.depth.h, bargap: 0.36, margin: { t: 22, r: 6, b: 24, l: 6 },
  xaxis: { ...axis, type: "category", tickfont: { size: narrow ? 9 : 10.5, color: ink } },
  yaxis: { ...axis, showticklabels: false, showgrid: false, zeroline: false, rangemode: "tozero", range: [0, dMax * 1.38] } }, cfg);

document.getElementById("events").innerHTML = `<table>
  <thead><tr><th>Fecha</th><th>Mag</th><th>km</th><th>Lugar</th><th>País / Ámbito</th></tr></thead>
  <tbody>${A.topEvents.map(r => `<tr><td>${r[7]}</td><td class="mag">${r[1].toFixed(1)}</td><td>${r[2] === null ? "—" : r[2]}</td><td>${r[8]}</td><td>${RAW.labels[r[5]]}</td></tr>`).join("")}</tbody>
</table>`;
}

if (document.querySelector(".board").clientHeight < 80) {
  requestAnimationFrame(() => requestAnimationFrame(draw));
} else {
  draw();
}

addEventListener("resize", () => {
  for (const id of ["monthly", "mags", "map", "countries", "depth"]) {
    const s = fit(id);
    Plotly.relayout(id, { width: s.w, height: s.h });
  }
  Plotly.relayout("monthly", { "xaxis.tickvals": monthTicks() });
});
</script>
</body>
</html>
"""


def _connect():
    load_dotenv(ROOT / ".env")
    if os.getenv("DATABASE_URL", "").strip():
        return db_connect()
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    return db_connect(host_override="127.0.0.1" if host == "postgres" else None)


def load() -> pd.DataFrame:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(SQL_2025)
        cols = [col.name for col in (cur.description or [])]
        df = pd.DataFrame(cur.fetchall(), columns=cols)
    df["event_time"] = pd.to_datetime(df["event_time"], utc=True)
    df["mag"] = pd.to_numeric(df["mag"], errors="coerce")
    df["depth_km"] = pd.to_numeric(df["depth_km"], errors="coerce")
    df["mag_band"] = df["mag"].map(mag_band)
    df["depth_band"] = df["depth_km"].map(depth_band)
    df["country_label"] = df["pais_nombre"].where(df["country_id"] != "SIN_PAIS", "En el mar")
    return df


def main() -> None:
    df = load()
    data = json.dumps(payload(df), ensure_ascii=False, separators=(",", ":"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(PAGE.replace("__DATA__", data), encoding="utf-8")
    print(f"OK {OUT} filas={len(df)} bytes={OUT.stat().st_size}")


if __name__ == "__main__":
    main()
