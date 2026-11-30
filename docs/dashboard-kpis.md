# Cuadro de mando KPI · Catálogo 2025 (M≥4)

Panel Plotly estático del **Observatorio sísmico**, independiente del globo 3D.

## Acceso

| Entorno | URL |
|---------|-----|
| Producción (Netlify) | `/dashboard/` (p. ej. `https://observatorio-sismico-alvaro.netlify.app/dashboard/`) |
| Observatorio 3D (por defecto) | `/` |

No hace falta API, Docker ni túnel: el HTML y el CSV viajan con el despliegue estático.

## Datos

- **Origen:** PostgreSQL `evento_actual` (+ `pais`), mismo criterio que la referencia histórica de la API (`source` USGS / `usgs-fdsn`, año 2025, `mag ≥ 4`).
- **Extracto en el repo:** [`frontend/public/data/sismos-2025-m4.csv`](../frontend/public/data/sismos-2025-m4.csv) (~18 302 filas).
- **Regenerar desde la BBDD** (con Postgres del Compose en marcha):

```bash
python scripts/export_sismos_2025.py
python scripts/build_dashboard_kpis.py
```

## Objetivo del panel (OKR → KPI)

Siguiendo la distinción [OKR vs KPI](https://www.whatmatters.com/resources/difference-between-okr-kpi) y la definición de [KPI](https://www.klipfolio.com/resources/articles/what-is-a-key-performance-indicator):

| Nivel | Definición en este proyecto |
|-------|-----------------------------|
| **Objetivo (O)** | Entender la sismicidad global 2025 (M≥4 USGS) y la calidad del enriquecimiento geográfico del observatorio. |
| **KR / KPI** | Métricas cuantificables con referencia (objetivo o umbral) visibles en la primera fila del dashboard. |

### KPIs mostrados

| KPI | Qué mide | Contexto / referencia | Tipo |
|-----|----------|----------------------|------|
| Terremotos 2025 | Volumen del catálogo filtrado | Año completo USGS M≥4 | Lagging / estratégico |
| Media diaria | Ritmo de sismicidad | Objetivo **50**/día (≈18302/365) | Operacional |
| Máxima magnitud | Evento extremo del año | Valor absoluto | Lagging |
| Fuertes M≥6 | Eventos de alto impacto | Referencia operativa **150**/año | Operacional |
| Cobertura país % | Enriquecimiento PIP | % con `country_id` distinto de vacío/`SIN_PAIS` (nota: el mar cuenta como «sin país») | Calidad / funcional |

## Diseño

- Layout tipo sesión 10 (Big Data): fila de indicadores + gráficos + detalle/tabla ([sesión 10](https://juanarrow.github.io/BigData/_sources/sesiones/sesion-10.md)).
- Estética oscura inspirada en dashboards tipo Tableau (KPIs arriba, mapa y rankings, tipografía clara, poco ruido visual).
- Generación: Plotly `make_subplots` → HTML estático con Plotly.js por CDN.

## Relación con el panel 3D

El globo Angular sigue siendo la vista por defecto (`/`). Este cuadro de mando es **análisis histórico batch** del extracto 2025; no sustituye el streaming ni los filtros live de la API. Para ejecutar este mismo panel Plotly conectado **en vivo a PostgreSQL/Supabase** desde Google Colab o JupyterLab, consulta [`docs/supabase-colab.md`](supabase-colab.md) (y para exploración BI visual sin código, [`docs/metabase.md`](metabase.md)).
