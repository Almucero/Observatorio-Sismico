# Base de Datos en Supabase y Cuaderno Plotly

Documentación técnica de la persistencia remota en **Supabase** y del cuaderno analítico **Plotly** ([`notebooks/observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb)).

---

## 1. Arquitectura remota y entornos de ejecución

El proyecto desacopla PostgreSQL hacia **Supabase** como base de datos principal en la nube (`eu-central-1`, PostgreSQL 17), manteniendo el histórico y el análisis disponibles sin depender de tener el equipo encendido las 24 horas y conservando el contenedor `postgres` local de Docker como respaldo.

| Entorno del cuaderno | Dónde se ejecuta | Base de datos objetivo | Propósito |
| --- | --- | --- | --- |
| **Google Colab** | Nube de Google | **Supabase** (*Session Pooler*, puerto `5432`, SSL `require`) | Análisis interactivo y consulta de vistas `bi.*` sin infraestructura local activa. |
| **JupyterLab (`--profile jupyter`)** | Contenedor Docker local | **Supabase** (o PostgreSQL local según `.env`) | Ejecución reproducible dentro de [`compose.yaml`](../compose.yaml). |
| **Local (`.venv` / IDE)** | Equipo anfitrión con `ipykernel` | **Supabase** (o `127.0.0.1:5432` según `.env`) | Ejecución directa desde editor sin levantar el contenedor `jupyter`. |

Todos los entornos emplean el cuaderno principal [`notebooks/observatorio_plotly_colab.ipynb`](../notebooks/observatorio_plotly_colab.ipynb); adicionalmente, [`notebooks/observatorio_sismico.ipynb`](../notebooks/observatorio_sismico.ipynb) sirve como cuaderno ligero de verificación en local.

---

## 2. Conexión desde Python y Docker (`common/db.py`)

El módulo compartido [`common/db.py`](../common/db.py) soporta ambos modos sin cambiar el código de productor, consumidor, API ni scripts:

1. **PostgreSQL remoto / Supabase:** Utiliza `DATABASE_URL` junto con `POSTGRES_SSL=require` (aplicado automáticamente cuando el host pertenece a `*.supabase.co` o `*.pooler.supabase.com`).
2. **Docker local:** Si `DATABASE_URL` no está definida, conecta usando `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` y `POSTGRES_PASSWORD`.

> Se utiliza el **Session Pooler (Supavisor en puerto `5432`)** en lugar de la conexión directa (`db.<PROJECT_REF>.supabase.co`) porque ofrece compatibilidad IPv4 y mantiene el estado de sesión y los *prepared statements* de `psycopg` y SQLAlchemy. Si se utilizase el *Transaction Pooler* (`:6543`), `common/db.py` desactiva `prepare_threshold` automáticamente.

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

El cuaderno está estructurado en cuatro bloques tras la cabecera (que define **objetivo** y **audiencia**). Comparte origen/filtros con el dashboard web estático; el pintado del cuadro de mando es **Plotly Python** (no el HTML de `/dashboard/`):

- **Sección 1 (Extracción SQL y auditoría en vivo):** Conecta con `SQLAlchemy` mediante SSL, audita `bi.v_salud_fuentes`, `bi.v_calidad_cuarentena` y `bi.v_duplicados_fuentes`, extrae las 9 columnas del catálogo 2025 aplicando `LEFT JOIN public.pais` (equivalente directo de `bi.v_sismos_actuales`) y libera las conexiones con `engine.dispose()`.
- **Sección 2 (Calidad previa, limpieza y preparación):** Analiza tipos, nulos, rangos y duplicados sobre `df_raw`, agrupa los eventos marítimos bajo `"En el mar"`, genera variables derivadas y construye tablas agregadas por visualización (`preparar_agregados`).
- **Sección 3 (Cuadro de mando interactivo KPI · Catálogo 2025):** Dibuja el panel `go.Figure` con **Plotly Python** (`4` KPIs comparativos, barras de profundidad y magnitud desde cero, mapa 2D con tooltips completos y `3` filtros por periodo, magnitud y ámbito/país) ([documentación de KPIs](dashboard-kpis.md); Metabase BI en [`docs/metabase.md`](metabase.md)).
- **Sección 4 (Conclusiones):** Resume los hallazgos cuantitativos principales del catálogo 2025 para protección civil y divulgación.

---

## 4. Arranque en Google Colab y en local (`--profile jupyter` / `.venv`)

### En Google Colab

1. Abrir [`notebooks/observatorio_plotly_colab.ipynb`](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb).
2. **Salidas preguardadas:** el cuaderno en GitHub incluye resultados ya generados (auditoría + cuadro de mando), por lo que cualquier visitante puede ver KPI, tablas y gráficas sin ejecutar celdas ni disponer de credenciales. No hace falta «Guardar en GitHub» para conservar esas vistas.
3. **Secretos de Colab y usuarios terceros:** los secretos (`google.colab.userdata`) son privados por cuenta de Google y no viajan con el enlace compartido ni con el archivo `.ipynb`. Quien ejecute el cuaderno desde otra cuenta sin `DATABASE_URL` en sus secretos recibe un aviso interactivo (`getpass`) para introducir manualmente la URI de conexión; solo si configura `DATABASE_URL` en sus propios secretos de Colab se omite esa petición.

### En local con Docker Compose (`--profile jupyter`)

El servicio `jupyter` se define en [`compose.yaml`](../compose.yaml) con [`Dockerfile.jupyter`](../Dockerfile.jupyter) bajo el perfil opcional `jupyter`, manteniendo los 5 servicios obligatorios en el arranque estándar (o incluido automáticamente si se define `COMPOSE_PROFILES=bi,jupyter` en `.env`):

```bash
docker compose --profile jupyter up --build -d
```

- Acceso directo al cuaderno: **[http://127.0.0.1:8888/lab/tree/observatorio_plotly_colab.ipynb?token=observatorio](http://127.0.0.1:8888/lab/tree/observatorio_plotly_colab.ipynb?token=observatorio)** (raíz de JupyterLab en **[http://127.0.0.1:8888](http://127.0.0.1:8888)** con el valor de `JUPYTER_TOKEN`, por defecto `observatorio`).
- Puerto configurable mediante `JUPYTER_PORT` en `.env`, restringido a `127.0.0.1` y sin exposición por ngrok.
- El contenedor monta `./notebooks`, `./common` y `./frontend/public/datos` desde el repositorio para operar sobre los archivos locales sin reconstruir la imagen en cada cambio.
- **Uso dentro del stack:** ni el pipeline Kafka (`producer`/`consumer`), ni la API FastAPI, ni la SPA en Netlify ni `/dashboard/` dependen del servicio `jupyter`; este contenedor aporta únicamente un entorno reproducible para ejecutar los cuadernos sin configurar Python localmente.

### En local directo con `.venv` e IDE

Como alternativa al contenedor `jupyter`, el cuaderno se ejecuta directamente sobre el entorno virtual del proyecto en VS Code, Cursor o Antigravity:

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt pandas plotly sqlalchemy nbformat ipykernel
```

Después de instalar los paquetes, basta con seleccionar el intérprete `.venv` como kernel del cuaderno en el IDE.

### Diferencias al ejecutar en local (`IN_COLAB = False`)

| Aspecto | En Google Colab (`IN_COLAB = True`) | En local (`--profile jupyter` o `.venv`) |
| --- | --- | --- |
| **Resolución de credenciales** | Lee el secreto privado `DATABASE_URL` en `userdata` y recurre a `getpass` si no existe. | Carga `.env` mediante `python-dotenv` y prioriza `DATABASE_URL`, con respaldo en `POSTGRES_*`. |
| **Host PostgreSQL local** | Requiere URI remota accesible desde Internet (Supabase). | Dentro de Docker usa `POSTGRES_HOST=postgres`; en `.venv` sin `DATABASE_URL` requiere `127.0.0.1`. |
| **Muestreo del mapa** | Limita los puntos geográficos a `900` en la vista base (y `600` por filtro). | Amplía el muestreo base hasta `2.200` eventos (`600` por filtro). |
| **Renderizador y tamaño al guardar** | Renderer `colab` interactivo. | Renderer `notebook_connected` (Plotly.js vía CDN, ~2,3 MB guardado con vistas precalculadas). |

Además, [`pyrefly.toml`](../pyrefly.toml) desactiva avisos de importación para dependencias opcionales de cuadernos/Docker y `.gitignore` excluye `.ipynb_checkpoints/` para evitar archivos temporales en el repositorio.
