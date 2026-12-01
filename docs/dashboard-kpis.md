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
- **Regenerar el dashboard** (requiere `requirements.txt` y `pandas` en `.venv`, más `DATABASE_URL` o `POSTGRES_*` en `.env`; si `POSTGRES_HOST=postgres`, el script lo redirige automáticamente a `127.0.0.1` en local):

```bash
.venv/Scripts/python scripts/build_dashboard_kpis.py
```

Tras regenerar [`frontend/public/dashboard/index.html`](../frontend/public/dashboard/index.html), es necesario confirmar y subir el cambio (`git commit` y `git push`) para que Netlify publique la versión actualizada en `/dashboard/`.

## Objetivo del panel (OKR → KPI)

Siguiendo la distinción [OKR vs KPI](https://www.whatmatters.com/resources/difference-between-okr-kpi) y la definición de [KPI](https://www.klipfolio.com/resources/articles/what-is-a-key-performance-indicator):

| Nivel | Definición en este proyecto |
| --- | --- |
| **Objetivo (O)** | Entender la sismicidad global 2025 (M≥4 USGS) y la calidad del enriquecimiento geográfico del observatorio. |
| **KR / KPI** | Métricas cuantificables con referencia (objetivo o umbral) visibles en la cabecera y primera fila del dashboard. |

### Indicadores mostrados

La fila superior presenta **4 tarjetas KPI** principales y el subtítulo de cabecera resume el total del catálogo junto con la **cobertura geográfica por país**:

| Indicador | Qué mide | Contexto / referencia | Tipo |
| --- | --- | --- | --- |
| **Terremotos** | Volumen del catálogo filtrado | Año completo USGS M≥4 (tarjeta KPI) | Lagging / estratégico |
| **Media diaria** | Ritmo de sismicidad | Objetivo **50**/día (≈18302/365, tarjeta KPI) | Operacional |
| **Máxima mag.** | Evento extremo del año | Valor absoluto (tarjeta KPI) | Lagging |
| **Fuertes M≥6** | Eventos de alto impacto | Referencia operativa **150**/año (tarjeta KPI) | Operacional |
| **Cobertura país %** | Enriquecimiento PIP | % con `country_id` distinto de vacío/`SIN_PAIS` en el subtítulo (el mar cuenta como «sin país») | Calidad / funcional |

## Diseño

- Layout tipo sesión 10 (Big Data): barra de navegación (`← Observatorio 3D`, Colab, Memoria, GitHub, Vídeo), fila de 4 KPIs, cuadrícula de 5 gráficas + tabla de top 6 eventos ([sesión 10](https://juanarrow.github.io/BigData/_sources/sesiones/sesion-10.md)).
- Estética oscura adaptable (`@media` para escritorio, tablet y móvil) inspirada en dashboards tipo Tableau, sin solapamientos ni ruido visual; incluye ocultación CSS del distintivo flotante de Netlify (`#nl-badge-frame`, `iframe[title="Powered by Netlify"]`) para dejar libre la tabla inferior derecha (`Mayores magnitudes`).
- Generación: [`scripts/build_dashboard_kpis.py`](../scripts/build_dashboard_kpis.py) incrusta el payload JSON preagregado (incluyendo muestra geográfica de hasta 2.200 epicentros) y el cliente dibuja 5 paneles independientes con **Plotly.js `2.35.2` por CDN (`Plotly.newPlot`)**.

## Relación con el panel 3D y resto de recursos

El globo Angular sigue siendo la vista por defecto ([`/`](https://observatorio-sismico-alvaro.netlify.app/)). Este cuadro de mando es **análisis histórico batch** del extracto 2025; no sustituye el streaming ni los filtros live de la API.

El cuaderno [`observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb) consulta el **mismo origen y filtros** en vivo contra Supabase, pero pinta el panel con **Plotly Python** (`plotly.graph_objects` + `fig.show()`), no con el HTML/Plotly.js estático de esta ruta. Detalle en [`docs/supabase-colab.md`](supabase-colab.md) ([abrir en Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb); Metabase en [`docs/metabase.md`](metabase.md)).
