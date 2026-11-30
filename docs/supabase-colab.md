# Base de Datos en Supabase y Cuaderno Plotly

En este documento detallo la arquitectura remota que implementé sobre **Supabase** y el funcionamiento del cuaderno analítico **Plotly** ([`notebooks/observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb)).

---

## 1. Arquitectura remota y entornos de ejecución

Para que el análisis de datos y el histórico de terremotos no dependan de mantener mi equipo encendido las 24 horas, desacoplé PostgreSQL hacia **Supabase** como base de datos principal en la nube (`eu-central-1`, PostgreSQL 17), manteniendo el contenedor `postgres` local de Docker como respaldo.

| Entorno del cuaderno | Dónde se ejecuta | Base de datos objetivo | Propósito |
| --- | --- | --- | --- |
| **Google Colab** | Nube de Google | **Supabase** (*Session Pooler*, puerto `5432`, SSL `require`) | Análisis interactivo y consulta de vistas `bi.*` sin infraestructura local activa. |
| **JupyterLab (`--profile jupyter`)** | Contenedor Docker local | **Supabase** (o PostgreSQL local según `.env`) | Ejecución reproducible dentro de [`compose.yaml`](../compose.yaml). |

Ambos entornos utilizan el mismo cuaderno: [`notebooks/observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb).

---

## 2. Conexión desde Python y Docker (`common/db.py`)

El módulo compartido [`common/db.py`](../common/db.py) soporta ambos modos sin cambiar el código de productor, consumidor, API ni scripts:

1. **PostgreSQL remoto / Supabase:** Utiliza `DATABASE_URL` junto con `POSTGRES_SSL=require` (aplicado automáticamente cuando el host pertenece a `*.supabase.co` o `*.pooler.supabase.com`).
2. **Docker local:** Si `DATABASE_URL` no está definida, conecta usando `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` y `POSTGRES_PASSWORD`.

> Utilizo el **Session Pooler (Supavisor en puerto `5432`)** en lugar de la conexión directa (`db.<PROJECT_REF>.supabase.co`) porque ofrece compatibilidad IPv4 y mantiene el estado de sesión y los *prepared statements* de `psycopg` y SQLAlchemy. Si se utilizase el *Transaction Pooler* (`:6543`), `common/db.py` desactiva `prepare_threshold` automáticamente.

Formato de referencia de `DATABASE_URL`:

```text
postgresql://postgres.<PROJECT_REF>:<PASSWORD>@aws-1-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
```

### Seguridad en Supabase

- Los esquemas `public` y `replay` operan con **Row Level Security (RLS)** habilitado y permisos revocados a los roles `anon` y `authenticated` en `public`, `replay` y `bi`, evitando cualquier exposición pública mediante la API REST automática de Supabase.
- Las 7 vistas del esquema `bi` se definen con `security_invoker = true`.
- El pipeline Docker, el generador del dashboard estático y el cuaderno conectan directamente por PostgreSQL usando credenciales privadas fuera de Git (`.env` en local o Secretos de Google Colab).

---

## 3. Cuaderno analítico Plotly (`notebooks/observatorio_plotly_colab.ipynb`)

He estructurado el cuaderno de forma compacta en dos bloques para mantener consistencia total con el dashboard web estático:

- **Cabecera:** Enlaces directos al [panel 3D en vivo](https://observatorio-sismico-alvaro.netlify.app/), al [dashboard estático `/dashboard/`](https://observatorio-sismico-alvaro.netlify.app/dashboard/), al repositorio, a la [memoria técnica](memoria.md) y al [vídeo de defensa](https://youtu.be/cgk_DfAwjEM).
- **Sección 1 (Conexión y auditoría en vivo):** Conecta con Supabase mediante SSL y consulta las vistas operativas `bi.v_salud_fuentes`, `bi.v_calidad_cuarentena` y `bi.v_duplicados_fuentes`.
- **Sección 2 (Cuadro de mando KPI · Catálogo 2025):** En la última celda ejecuta la misma consulta sobre `bi.v_sismos_actuales` que [`scripts/build_dashboard_kpis.py`](../scripts/build_dashboard_kpis.py) (`anio_utc = 2025`, `fuente = 'usgs'`, `mag >= 4`, `NOT es_prueba`) y dibuja en una sola figura Plotly los 4 KPIs y los 6 paneles equivalentes a [`/dashboard/`](https://observatorio-sismico-alvaro.netlify.app/dashboard/) ([documentación de KPIs](dashboard-kpis.md); para análisis visual con Metabase BI, ver [`docs/metabase.md`](metabase.md) y [`README.md`](../README.md)).

---

## 4. Arranque en Google Colab y en Docker (`--profile jupyter`)

### En Google Colab

1. Abrir [`notebooks/observatorio_plotly_colab.ipynb`](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb).
2. Configurar el secreto `DATABASE_URL` en Colab con la URI *Session Pooler* de Supabase.
3. Ejecutar todas las celdas en orden.

### En local con Docker Compose

El servicio `jupyter` se define en [`compose.yaml`](../compose.yaml) con [`Dockerfile.jupyter`](../Dockerfile.jupyter) bajo el perfil opcional `jupyter`, manteniendo los 5 servicios obligatorios en el arranque estándar:

```bash
docker compose --profile jupyter up --build -d
```

- Acceso local en **[http://127.0.0.1:8888](http://127.0.0.1:8888)** (token configurado en `JUPYTER_TOKEN` dentro de `.env`, por defecto `observatorio`).
- Este puerto permanece restringido a `127.0.0.1` y no se publica por ngrok.
