# Cuadro de mando KPI · Catálogo 2025 (M≥4)

Panel Plotly estático del **Observatorio sísmico**, independiente del globo 3D.

## Acceso

| Entorno | URL |
| --- | --- |
| Producción (Netlify) | [`/dashboard/`](https://observatorio-sismico-alvaro.netlify.app/dashboard/) |
| Observatorio 3D (por defecto) | [observatorio-sismico-alvaro.netlify.app](https://observatorio-sismico-alvaro.netlify.app/) |
| Cuaderno Colab (mismos filtros, Plotly Python) | [Abrir en Google Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb) |

En producción no requiere API, Docker ni túnel: el HTML estático resultante ya incluye los datos compilados desde Supabase y se sirve directamente desde Netlify.

## Datos

- **Origen único:** Vista analítica [`bi.v_sismos_actuales`](../sql/05_metabase.sql) en **Supabase / PostgreSQL** (`anio_utc = 2025`, `fuente = 'usgs'`, `mag >= 4`, `NOT es_prueba`), exactamente el mismo origen y filtro que utiliza el cuaderno de Google Colab.
- **Compilación a HTML estático:** [`scripts/build_dashboard_kpis.py`](../scripts/build_dashboard_kpis.py) consulta directamente Supabase mediante [`common/db.py`](../common/db.py) (sin archivos CSV intermedios) y genera [`frontend/public/dashboard/index.html`](../frontend/public/dashboard/index.html).
- **Regenerar el dashboard** (con `.venv` y `DATABASE_URL` o Postgres local):

```bash
python scripts/build_dashboard_kpis.py
```

## Objetivo del panel (OKR → KPI)

Siguiendo la distinción [OKR vs KPI](https://www.whatmatters.com/resources/difference-between-okr-kpi) y la definición de [KPI](https://www.klipfolio.com/resources/articles/what-is-a-key-performance-indicator):

| Nivel | Definición en este proyecto |
| --- | --- |
| **Objetivo (O)** | Entender la sismicidad global 2025 (M≥4 USGS) y la calidad del enriquecimiento geográfico del observatorio. |
| **KR / KPI** | Métricas cuantificables con referencia (objetivo o umbral) visibles en la primera fila del dashboard. |

### KPIs mostrados

| KPI | Qué mide | Contexto / referencia | Tipo |
| --- | --- | --- | --- |
| Terremotos 2025 | Volumen del catálogo filtrado | Año completo USGS M≥4 | Lagging / estratégico |
| Media diaria | Ritmo de sismicidad | Objetivo **50**/día (≈18302/365) | Operacional |
| Máxima magnitud | Evento extremo del año | Valor absoluto | Lagging |
| Fuertes M≥6 | Eventos de alto impacto | Referencia operativa **150**/año | Operacional |
| Cobertura país % | Enriquecimiento PIP | % con `country_id` distinto de vacío/`SIN_PAIS` (nota: el mar cuenta como «sin país») | Calidad / funcional |

## Diseño

- Layout tipo sesión 10 (Big Data): fila de indicadores + gráficos + detalle/tabla ([sesión 10](https://juanarrow.github.io/BigData/_sources/sesiones/sesion-10.md)).
- Estética oscura inspirada en dashboards tipo Tableau (KPIs arriba, mapa y rankings, tipografía clara, poco ruido visual).
- Generación: Plotly `make_subplots` → HTML estático con Plotly.js por CDN.

## Relación con el panel 3D y resto de recursos

El globo Angular sigue siendo la vista por defecto ([`/`](https://observatorio-sismico-alvaro.netlify.app/)). Este cuadro de mando es **análisis histórico batch** del extracto 2025; no sustituye el streaming ni los filtros live de la API.

El cuaderno [`observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb) consulta el **mismo origen y filtros** en vivo contra Supabase, pero pinta el panel con **Plotly Python** (`plotly.graph_objects` + `fig.show()`), no con el HTML/Plotly.js estático de esta ruta. Detalle en [`docs/supabase-colab.md`](supabase-colab.md) ([abrir en Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb); Metabase en [`docs/metabase.md`](metabase.md)).
