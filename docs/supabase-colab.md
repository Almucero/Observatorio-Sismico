# Base de Datos en Supabase y Cuaderno Plotly (Google Colab / JupyterLab)

Documentación técnica de la persistencia remota en **Supabase** y del cuaderno analítico **Plotly** ([`notebooks/observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb)).

---

## 1. Arquitectura de acceso remoto y entornos de ejecución

El proyecto permite desacoplar la base de datos PostgreSQL del equipo local utilizando **Supabase** como instancia gestionada en la nube, accesible de forma continua sin depender de mantener encendido el stack Docker completo.

| Entorno del cuaderno | Dónde se ejecuta | Base de datos objetivo | Propósito |
|---|---|---|---|
| **Google Colab** | Nube de Google | **Supabase** (*Session Pooler*, puerto `5432`, SSL `require`) | Análisis interactivo en cualquier momento sin infraestructura local activa. |
| **JupyterLab (`--profile jupyter`)** | Contenedor Docker local | PostgreSQL local (`postgres:5432`) o **Supabase** (según `.env`) | Ejecución reproducible en contenedor dentro de [`compose.yaml`](../compose.yaml). |

Ambos entornos utilizan exactamente el mismo cuaderno: [`notebooks/observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb).

---

## 2. Conexión desde Python y Docker (`common/db.py`)

El módulo compartido [`common/db.py`](../common/db.py) admite dos modos de configuración sin modificar el código de productor, consumidor, API ni scripts:

1. **Docker local por defecto:** utiliza `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` y `POSTGRES_PASSWORD`.
2. **PostgreSQL remoto / Supabase:** utiliza `DATABASE_URL` junto con `POSTGRES_SSL=require` (aplicado también automáticamente cuando el host pertenece a `*.supabase.co` o `*.pooler.supabase.com`).

> Se emplea el **Session Pooler (Supavisor en puerto `5432`)** en lugar de la conexión directa (`db.<PROJECT_REF>.supabase.co`) porque ofrece compatibilidad IPv4 y mantiene el estado de sesión y los *prepared statements* de `psycopg` y SQLAlchemy. Si se utilizase el *Transaction Pooler* (`:6543`), `common/db.py` desactiva `prepare_threshold` automáticamente.

Formato de referencia de la cadena de conexión en `.env` o en los secretos de Colab:

```text
postgresql://postgres.<PROJECT_REF>:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
```

### Seguridad en Supabase

- El esquema `public` opera con **Row Level Security (RLS)** habilitado y permisos revocados a los roles `anon` y `authenticated` en `public`, `replay` y `bi` para impedir exposición pública a través de la API REST de Supabase.
- Las vistas del esquema `bi` se definen con `security_invoker = true`.
- El pipeline backend y el cuaderno conectan directamente por PostgreSQL utilizando credenciales de acceso restringido fuera de Git (`.env` en local o `google.colab.userdata` en Colab).

---

## 3. Cuaderno analítico Plotly (`notebooks/observatorio_plotly_colab.ipynb`)

El cuaderno reproduce en Python con **Plotly** el cuadro de mando KPI descrito en [`docs/dashboard-kpis.md`](dashboard-kpis.md), pero consultando en vivo la vista [`bi.v_sismos_actuales`](../sql/05_metabase.sql) en lugar de un CSV estático:

- **Filtros configurables:** ventana (`2025_M4`, `ULTIMAS_24H`, `ULTIMOS_30D`, `TODO`), agencia (`usgs`, `todas`, `emsc`, `geonet`, `nrcan`, `usp`, `kagsr`, `isc`) y magnitud mínima (`MAG_MIN`).
- **Indicadores KPI (`go.Indicator`):** total filtrado, media diaria frente al objetivo de `50/día`, máxima magnitud, eventos fuertes `M ≥ 6` frente a la referencia `150/año` y cobertura porcentual de país.
- **Visualizaciones integradas (`make_subplots`):** serie temporal (mensual con ritmo objetivo o por hora UTC), distribución por magnitud, mapa global de epicentros (`go.Scattergeo`), ranking Top 8 países, distribución por profundidad (donut) y tabla Top 10 de mayores magnitudes.
- **Auditoría operativa:** lectura en vivo de `bi.v_salud_fuentes`, `bi.v_calidad_cuarentena` y `bi.v_duplicados_fuentes`, junto con el resumen cuantitativo automático de conclusiones.

---

## 4. Arranque en Google Colab y en Docker (`--profile jupyter`)

### En Google Colab
1. Abrir [`notebooks/observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb) en Colab (directamente o desde el repositorio en GitHub).
2. Definir el secreto `DATABASE_URL` en el gestor de secretos de Colab con la URI del *Session Pooler* de Supabase.
3. Ejecutar todas las celdas en orden.

### En local con Docker Compose (opcional)
El servicio `jupyter` se define en [`compose.yaml`](../compose.yaml) con [`Dockerfile.jupyter`](../Dockerfile.jupyter) bajo el perfil opcional `jupyter`, manteniendo intactos los 5 servicios obligatorios en el arranque estándar:

```bash
docker compose --profile jupyter up --build -d
```

- Acceso local en **[http://127.0.0.1:8888](http://127.0.0.1:8888)** (token configurado mediante `JUPYTER_TOKEN` en `.env`, por defecto `observatorio`).
- Este puerto permanece ligado exclusivamente a `127.0.0.1` y no debe publicarse mediante ngrok.
