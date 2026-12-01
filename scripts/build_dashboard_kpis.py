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
    total = int(len(df))
    daily = total / 365
    sin_pais = int(
        ((df["country_id"].isna()) | (df["country_id"] == "") | (df["country_id"] == "SIN_PAIS")).sum()
    )
    strong = int((df["mag"] >= 6).sum())
    monthly = df.groupby(df["event_time"].dt.month).size()
    mag_counts = df["mag_band"].value_counts().reindex(["4–5", "5–6", "6–7", "≥ 7"], fill_value=0)
    depth = df["depth_band"].value_counts().reindex(
        ["< 70 km", "70–300 km", "≥ 300 km", "Sin dato"], fill_value=0
    )
    short = {"Papúa Nueva Guinea": "P. N. Guinea"}
    countries = (
        df.loc[df["country_label"] != "Sin país"]
        .groupby("country_label")
        .size()
        .sort_values(ascending=False)
        .head(8)
        .rename(index=short)
    )
    top = df.nlargest(6, "mag")
    sample = df.sample(n=min(2200, len(df)), random_state=7)
    return {
        "total": total,
        "daily": round(daily, 2),
        "dailyPct": round((daily / TARGET_DAILY - 1) * 100, 1),
        "maxMag": round(float(df["mag"].max()), 1),
        "strong": strong,
        "strongDelta": strong - TARGET_STRONG,
        "coverage": round(100 * (total - sin_pais) / total, 1),
        "withCountry": total - sin_pais,
        "targetMonth": round(TARGET_DAILY * 30.44),
        "months": {"x": MONTHS, "y": [int(monthly.get(i, 0)) for i in range(1, 13)]},
        "mags": {"x": list(mag_counts.index), "y": [int(v) for v in mag_counts.values]},
        "depth": {
        "labels": [k for k, v in depth.items() if int(v) > 0],
        "values": [int(v) for v in depth.values if int(v) > 0],
    },
        "countries": {"y": list(countries.index[::-1]), "x": [int(v) for v in countries.values[::-1]]},
        "map": {
            "lon": [round(float(v), 2) for v in sample["longitude"]],
            "lat": [round(float(v), 2) for v in sample["latitude"]],
            "mag": [round(float(v), 1) for v in sample["mag"]],
            "text": sample["place"].fillna("").astype(str).str.slice(0, 48).tolist(),
        },
        "events": [
            {
                "fecha": t.strftime("%Y-%m-%d"),
                "mag": f"{m:.1f}",
                "depth": "—" if pd.isna(d) else f"{d:.0f}",
                "place": str(p)[:48],
                "country": "Sin país" if str(c).startswith("Sin país") else str(c),
            }
            for t, m, d, p, c in zip(
                top["event_time"], top["mag"], top["depth_km"], top["place"], top["country_label"]
            )
        ],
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
    height: 100dvh;
    display: grid;
    grid-template-rows: auto auto minmax(0, 1fr);
    gap: var(--gap);
    padding: var(--gap) clamp(8px, 1.1vw, 16px);
  }
  header {
    display: flex; align-items: center; justify-content: space-between; gap: 12px; min-width: 0;
  }
  header h1 { margin: 0; font-size: clamp(14px, 1.5vw, 18px); letter-spacing: .01em; font-weight: 650; }
  header .titles { min-width: 0; flex: 1; }
  header p { margin: 3px 0 0; color: var(--muted); font-size: 12.5px; line-height: 1.3; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  nav { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 6px; flex-shrink: 0; }
  nav a {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 10px; border-radius: 999px;
    border: 1px solid var(--line); background: var(--card);
    color: var(--ink); text-decoration: none; font-weight: 600; font-size: 11.5px; line-height: 1.25;
    transition: border-color .16s ease, background .16s ease, color .16s ease;
  }
  nav a:hover, nav a:focus-visible { border-color: rgba(56, 189, 248, .48); background: rgba(56, 189, 248, .14); color: #fff; outline: none; }
  nav a:active { background: rgba(56, 189, 248, .24); }
  .kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--gap); }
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
    min-height: 0;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    grid-template-rows: .72fr 1.7fr .7fr;
    gap: var(--gap);
  }
  .card {
    min-width: 0; min-height: 0;
    background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    display: grid; grid-template-rows: auto minmax(0, 1fr); padding: 8px 10px 6px;
  }
  .card h2 { margin: 0 0 2px; font-size: 15px; font-weight: 650; color: #dbe7f5; }
  .plot { min-height: 0; width: 100%; height: 100%; }
  .board > .monthly { grid-column: 1 / 4; }
  .board > .mag { grid-column: 4; }
  .board > .map { grid-column: 1 / 4; }
  .board > .countries { grid-column: 4; }
  .board > .depth { grid-column: 1; }
  .board > .events { grid-column: 2 / 5; }
  .depth .plot { max-height: 176px; align-self: center; }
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
  .events .body { min-height: 0; overflow: hidden; display: flex; }
  @media (max-width: 980px) {
    .board { grid-template-columns: 1fr 1fr; grid-template-rows: .62fr 1.45fr .62fr .62fr; }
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
    nav { justify-content: flex-start; }
  }
  @media (max-width: 680px) {
    .kpis { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .kpi { padding: 6px 7px; }
    .kpi span { font-size: 9px; letter-spacing: 0; }
    .kpi strong { font-size: clamp(16px, 5.2vw, 22px); }
    .kpi em { display: none; }
    .board { grid-template-rows: 1fr .95fr .9fr 1fr; }
    .card { padding: 5px 6px 4px; border-radius: 10px; }
    .card h2 { font-size: 12px; }
    th, td { font-size: 9px; padding: 0 3px; }
    .events th:nth-child(5), .events td:nth-child(5) { display: none; }
    nav { gap: 4px; }
    nav a { font-size: 10.5px; padding: 3px 8px; }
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
    <nav aria-label="Recursos del observatorio">
      <a href="/">← Observatorio 3D</a>
      <a href="https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb" target="_blank" rel="noopener noreferrer">Cuaderno Colab</a>
      <a href="https://github.com/Almucero/Observatorio-Sismico/blob/main/docs/memoria.md" target="_blank" rel="noopener noreferrer">Memoria</a>
      <a href="https://github.com/Almucero/Observatorio-Sismico" target="_blank" rel="noopener noreferrer">GitHub</a>
      <a href="https://youtu.be/cgk_DfAwjEM" target="_blank" rel="noopener noreferrer">Vídeo</a>
    </nav>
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
const D = JSON.parse(document.getElementById("data").textContent);
const ink = "#dbe7f5", muted = "#8ea0b8", grid = "rgba(148,163,184,.12)";
const base = { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  font: { family: "Segoe UI, system-ui, sans-serif", color: muted, size: 11 },
  margin: { t: 8, r: 8, b: 28, l: 36 }, showlegend: false };
const axis = { gridcolor: grid, zeroline: false, tickfont: { size: 10, color: muted }, fixedrange: true };
const cfg = { responsive: true, displayModeBar: false };

const miles = (n) => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
document.getElementById("sub").textContent =
  `Catálogo USGS 2025 · magnitud ≥ 4 · ${miles(D.total)} sismos · país en el ${String(D.coverage).replace(".", ",")}% (${miles(D.withCountry)}); el resto, mar o fuera de fronteras.`;

const sign = (n) => (n > 0 ? "▲ " : n < 0 ? "▼ " : "") + Math.abs(n);
document.getElementById("kpis").innerHTML = [
  ["Terremotos", D.total.toLocaleString("es-ES"), "catálogo completo", ""],
  ["Media diaria", D.daily.toLocaleString("es-ES"), `objetivo 50/día`, D.dailyPct >= 0 ? "up" : "down", sign(D.dailyPct) + "%"],
  ["Máxima mag.", D.maxMag.toLocaleString("es-ES"), "evento extremo", "amber"],
  ["Fuertes M≥6", D.strong.toLocaleString("es-ES"), "referencia 150/año", D.strongDelta <= 0 ? "down" : "up", (D.strongDelta > 0 ? "+" : "") + D.strongDelta],
].map(([label, value, note, tone, delta]) => `
  <div class="kpi ${tone === "amber" ? "amber" : ""}">
    <span>${label}</span><strong>${value}</strong>
    <em class="${tone === "up" || tone === "down" ? tone : ""}">${delta ? delta + " · " : ""}${note}</em>
  </div>`).join("");

function fit(id) {
  const el = document.getElementById(id);
  const card = el.parentElement;
  const title = card.querySelector("h2").offsetHeight;
  el.style.height = Math.max(48, card.clientHeight - title - 14) + "px";
}

function monthTicks() {
  const w = document.getElementById("monthly").clientWidth;
  const step = w < 320 ? 3 : w < 560 ? 2 : 1;
  return D.months.x.filter((_, i) => i % step === 0);
}

function draw() {
["monthly", "mags", "map", "countries", "depth"].forEach(fit);
const yTop = Math.max(...D.months.y, D.targetMonth);
const yStep = yTop > 1500 ? 1000 : 500;
const yTicks = [];
for (let v = yStep; v <= yTop; v += yStep) yTicks.push(v);
Plotly.newPlot("monthly", [{
  x: D.months.x, y: D.months.y, mode: "lines",
  line: { color: "#38bdf8", width: 2.5, shape: "spline" },
  fill: "tozeroy", fillcolor: "rgba(56,189,248,.16)",
  hovertemplate: "%{x}: %{y}<extra></extra>"
}, {
  x: [D.months.x[0], D.months.x.at(-1)], y: [D.targetMonth, D.targetMonth],
  mode: "lines", line: { color: "#8ea0b8", width: 1, dash: "dot" },
  hovertemplate: "ritmo objetivo<extra></extra>"
}], { ...base, margin: { t: 8, r: 12, b: 28, l: 44 },
  xaxis: { ...axis, tickangle: 0, tickmode: "array", tickvals: monthTicks() },
  yaxis: { ...axis, automargin: true, ticklabelstandoff: 16, rangemode: "tozero", tickmode: "array",
    tickvals: yTicks, ticktext: yTicks.map(v => v >= 1000 && v % 1000 === 0 ? `${v / 1000}k` : String(v)) } }, cfg);

Plotly.newPlot("mags", [{
  x: D.mags.x, y: D.mags.y, type: "bar",
  marker: { color: ["#38bdf8", "#2dd4bf", "#fbbf24", "#fb7185"] },
  text: D.mags.y.map(String), textposition: "outside",
  textfont: { color: ink, size: 10 }, cliponaxis: false,
  hovertemplate: "M %{x}: %{y}<extra></extra>"
}], { ...base, margin: { t: 18, r: 8, b: 28, l: 28 },
  xaxis: { ...axis, type: "category" },
  yaxis: { ...axis, showticklabels: false, showgrid: false, rangemode: "tozero" } }, cfg);

const mapGd = document.getElementById("map");
const mapFloor = 1;
Plotly.newPlot(mapGd, [{
  type: "scattergeo", lon: D.map.lon, lat: D.map.lat, text: D.map.text,
  customdata: D.map.mag, mode: "markers",
  marker: { size: D.map.mag.map(m => Math.max(innerWidth < 700 ? 3.5 : 4.5, (m - 3.6) * (innerWidth < 700 ? 1.7 : 2.4))), color: D.map.mag,
    colorscale: [[0, "#134e4a"], [.45, "#2dd4bf"], [1, "#fbbf24"]], cmin: 4, cmax: 8,
    opacity: .8, line: { width: 0 } },
  hovertemplate: "%{text}<br>M %{customdata}<extra></extra>"
}], { ...base, margin: { t: 0, r: 0, b: 0, l: 0 },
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

const countryMax = Math.max(...D.countries.x, 1);
const narrow = innerWidth < 700;
Plotly.newPlot("countries", [{
  type: "bar", orientation: "h", y: D.countries.y, x: D.countries.x,
  marker: { color: "#38bdf8" },
  text: D.countries.x.map(v => v.toLocaleString("es-ES")),
  textposition: "outside",
  textfont: { color: ink, size: narrow ? 11 : 13 },
  cliponaxis: false,
  hovertemplate: "%{y}: %{text}<extra></extra>"
}], { ...base, bargap: 0.36,
  margin: { t: 8, r: narrow ? 4 : 8, b: 8, l: narrow ? 2 : 8 },
  xaxis: { ...axis, autorange: false, range: [0, countryMax * (narrow ? 1.58 : 1.32)], showticklabels: false, showgrid: false, zeroline: false },
  yaxis: { ...axis, type: "category", automargin: true, ticklabelstandoff: 14, tickfont: { size: 12, color: ink } } }, cfg);

Plotly.newPlot("depth", [{
  type: "pie", labels: D.depth.labels, values: D.depth.values, hole: .62,
  domain: { x: [0.16, 0.84], y: [innerWidth < 700 ? 0.58 : 0.42, 0.98] },
  marker: { colors: ["#38bdf8", "#6366f1", "#c084fc", "#64748b"] },
  textinfo: "percent", textposition: "outside", texttemplate: "%{percent:.0%}",
  textfont: { size: innerWidth < 700 ? 11 : 13, color: ink },
  hovertemplate: "%{label}: %{value} (%{percent})<extra></extra>"
}], { ...base, margin: { t: 2, r: 2, b: 2, l: 2 }, showlegend: true,
  legend: { orientation: "h", y: 0, yanchor: "bottom", x: .5, xanchor: "center", font: { size: innerWidth < 700 ? 9 : 10, color: muted } } }, cfg);

document.getElementById("events").innerHTML = `<table>
  <thead><tr><th>Fecha</th><th>Mag</th><th>km</th><th>Lugar</th><th>País</th></tr></thead>
  <tbody>${D.events.map(e => `<tr><td>${e.fecha}</td><td class="mag">${e.mag}</td><td>${e.depth}</td><td>${e.place}</td><td>${e.country}</td></tr>`).join("")}</tbody>
</table>`;

}

if (document.querySelector(".board").clientHeight < 80) {
  requestAnimationFrame(() => requestAnimationFrame(draw));
} else {
  draw();
}

addEventListener("resize", () => {
  ["monthly", "mags", "map", "countries", "depth"].forEach(fit);
  for (const id of ["monthly", "mags", "map", "countries", "depth"]) Plotly.Plots.resize(id);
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
    df["country_label"] = df["pais_nombre"].where(df["country_id"] != "SIN_PAIS", "Sin país")
    return df


def main() -> None:
    df = load()
    data = json.dumps(payload(df), ensure_ascii=False, separators=(",", ":"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(PAGE.replace("__DATA__", data), encoding="utf-8")
    print(f"OK {OUT} filas={len(df)} bytes={OUT.stat().st_size}")


if __name__ == "__main__":
    main()
