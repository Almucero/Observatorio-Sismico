# Observatorio de Actividad Sísmica

> **Sistemas de Big Data · Consolidación de las sesiones 1–8 · RA1**  
> Pipeline distribuido de ingesta en streaming, enriquecimiento geoespacial, persistencia transaccional y visualización 3D interactiva de terremotos.

[![Netlify Status](https://img.shields.io/badge/Netlify-Desplegado-00C7B7?logo=netlify)](<https://observatorio-sismico-alvaro.netlify.app>)
[![Dashboard 2025](https://img.shields.io/badge/Dashboard%202025-Plotly%20Web-38BDF8?logo=plotly)](<https://observatorio-sismico-alvaro.netlify.app/dashboard/>)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](<https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb>)
[![YouTube Video](https://img.shields.io/badge/YouTube-V%C3%ADdeo%20de%20Defensa%20(14:42)-FF0000?logo=youtube)](<https://youtu.be/cgk_DfAwjEM>)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL%2017-3ECF8E?logo=supabase)](docs/supabase-colab.md)
[![Docker Compose](https://img.shields.io/badge/Docker%20Compose-5%20Servicios-2496ED?logo=docker)](compose.yaml)
[![Angular](https://img.shields.io/badge/Angular-20%20%2B%20Three.js-DD0031?logo=angular)](<https://observatorio-sismico-alvaro.netlify.app>)

---

## 1. Presentación y Propósito del Proyecto

El **Observatorio de Actividad Sísmica** es una solución integral orientada a responder a la pregunta fundamental del proyecto:

> **¿Dónde se está registrando actividad sísmica en tiempo real y cómo se compara con un periodo histórico equivalente?**

Para dar respuesta rigurosa a esta cuestión, el sistema combina cinco piezas:

1. **Extracción continua:** Sondeo automatizado cada 60 segundos del feed de eventos recientes de USGS (ventana móvil de 24 horas).
2. **Histórico de referencia:** Catálogo completo de 2025 con magnitud $\ge 4$ obtenido de FDSN-WS (18.302 terremotos de USGS y más de 27.000 unificando agencias regionales).
3. **Enriquecimiento geográfico espacial:** Determinación del país y subregión mediante operaciones de *Point-in-Polygon* (STRtree de Shapely) con las fronteras vectoriales de Natural Earth, preservando la categoría *«Sin país asignado»* para eventos marítimos.
4. **Calidad y consistencia transaccional:** Tratamiento explícito de valores nulos, magnitudes y profundidades anómalas, aislamiento en cuarentena de geometrías inválidas y tolerancia total a reintentos de Kafka mediante *escritura idempotente* en PostgreSQL.
5. **Visualización y análisis:** Panel interactivo desplegado en Netlify con globo terráqueo 3D en Angular 20, filtros sincronizados, series temporales por ventanas de 1 hora UTC y comparación frente a 2025; complementado con un cuadro de mando estático en `/dashboard/`, análisis en **Google Colab / JupyterLab** sobre **Supabase** y exploración **Metabase BI**.

---

## 2. Accesos Rápidos

| Recurso | Destino / Acceso | Descripción |
| --- | --- | --- |
| **Observatorio 3D** | [observatorio-sismico-alvaro.netlify.app](https://observatorio-sismico-alvaro.netlify.app) | Panel público en Netlify con globo 3D interactivo, filtros, métricas y respaldo offline mediante Blobs. |
| **Cuadro de Mando 2025** | [observatorio-sismico-alvaro.netlify.app/dashboard/](https://observatorio-sismico-alvaro.netlify.app/dashboard/) | Dashboard web estático en Plotly.js generado desde Supabase sobre el catálogo USGS M ≥ 4, con filtros interactivos por periodo, magnitud y ámbito/país. |
| **Cuaderno Analítico** | [Abrir en Google Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb) | Cuaderno Python con Plotly (`graph_objects`) conectado en vivo a Supabase: auditoría operativa, diagnóstico de calidad, cuadro de mando 2025 interactivo y conclusiones. |
| **Memoria Técnica** | [`docs/memoria.md`](docs/memoria.md) | Documento completo con análisis de calidad, modelado relacional, conclusiones, complejidad y costes. |

---

## 3. Vídeo de Defensa y Demostración en Vivo

[![Vídeo de Defensa del Observatorio de Actividad Sísmica](docs/evidencias/capturas/miniatura-video.jpg)](<https://youtu.be/cgk_DfAwjEM>)

> 📺 **Enlace directo a YouTube:** [https://youtu.be/cgk_DfAwjEM](https://youtu.be/cgk_DfAwjEM)  
> ⏱️ **Duración:** 14:42.

### Marcas de tiempo (Índice de contenido)

| Minuto | Bloque temático | Contenido cubierto |
| :---: | --- | --- |
| [**`00:00`**](https://youtu.be/cgk_DfAwjEM?t=0) | **Introducción y Metodología** | Presentación, estructura del repositorio, portal documental y flujo de trabajo con Spec Kit. |
| [**`02:54`**](https://youtu.be/cgk_DfAwjEM?t=174) | **Arquitectura y Pipeline de Datos** | Composición de Docker (5 servicios aislados con Kafka), Productor (feed live y FDSN 2025) y Consumidor (validación, cuarentena, deduplicación y enriquecimiento espacial con Natural Earth). |
| [**`06:27`**](https://youtu.be/cgk_DfAwjEM?t=387) | **Persistencia, API y Frontend** | Esquemas SQL en PostgreSQL (separación de histórico y `replay`), API FastAPI, túnel ngrok y frontend en Angular 19 con tolerancia a fallos mediante Netlify Blobs. |
| [**`09:56`**](https://youtu.be/cgk_DfAwjEM?t=596) | **Demostración en Vivo (Panel Web)** | Interacción 3D con Three.js, filtrado espacial/temporal, comparativa multi-fuente (sismos en España) y prueba real de resiliencia apagando el stack backend en vivo. |
| [**`12:58`**](https://youtu.be/cgk_DfAwjEM?t=778) | **Demostración del Modo Replay** | Activación y ejecución acelerada de simulación histórica en canal y esquema aislados (`replay.*`). |
| [**`13:21`**](https://youtu.be/cgk_DfAwjEM?t=801) | **Rúbrica de Evaluación y Cierre** | Justificación detallada de los 5 criterios de la rúbrica oficial (Extracción, Calidad, Modelado, Análisis, Reflexión y Costes) para optar al Sobresaliente. |

---

## 4. Mapa de Navegación Documental

El repositorio cuenta con una documentación estructurada y enlazada para facilitar la revisión del código y de cada criterio:

```text
Observatorio-Sismico/
├── README.md                          <-- Guía general del proyecto
├── notebooks/
│   ├── observatorio_plotly_colab.ipynb <-- Cuaderno Colab / Jupyter (Supabase + Plotly)
│   └── observatorio_sismico.ipynb     <-- Cuaderno ligero de comprobación en local
├── scripts/
│   └── build_dashboard_kpis.py        <-- Genera frontend/public/dashboard/index.html desde Supabase
├── frontend/public/dashboard/
│   └── index.html                     <-- Cuadro de mando KPI 2025 (ruta Netlify /dashboard/)
└── docs/
    ├── README.md                      <-- Índice general de documentación
    ├── memoria.md                     <-- Memoria técnica completa (10 apartados de rúbrica)
    ├── dashboard-kpis.md              <-- KPIs, OKR y uso del panel Plotly 2025
    ├── supabase-colab.md              <-- Conexión a Supabase, Colab Plotly y seguridad RLS
    ├── metabase.md                    <-- Guía de uso, conexión y vistas SQL para Metabase BI
    ├── DESPLIEGUE.md                  <-- Guía paso a paso de Netlify y túnel ngrok
    ├── entregables-checklist.md       <-- Lista de comprobación canónica frente a rúbrica
    ├── USO-SPECKIT.md                 <-- Metodología y trazabilidad con Spec Kit
    ├── requisitos/                    <-- Normativa oficial del proyecto
    │   ├── README.md                  <-- Índice de requisitos oficiales
    │   ├── ENUNCIADO.md               <-- Enunciado formal y rúbrica oficial (apartado 13)
    │   ├── CONTRATO-API.md            <-- Especificación de endpoints GeoJSON y estadísticas
    │   ├── GUIA-ENTREGABLES.md        <-- Estructura de entrega y criterios de evaluación
    │   ├── FAQ-ALUMNADO.md            <-- Preguntas frecuentes y aclaraciones de diseño
    │   ├── FUENTES-Y-LICENCIAS.md     <-- Licencias de datos (USGS, Natural Earth)
    │   └── VALIDACION.md              <-- Verificación y límites del material base
    └── evidencias/                    <-- Evidencias empíricas y capturas
        ├── README.md                  <-- Índice de artefactos y pruebas de aceptación
        ├── calidad.json               <-- Métricas de las 6 dimensiones de calidad
        ├── idempotencia.json          <-- Verificación de upsert e idempotencia
        ├── duplicados-fuentes.json    <-- Resultados de deduplicación multi-fuente
        ├── tunel-down-up.md           <-- Prueba de corte y reconexión del túnel
        └── capturas/                  <-- Capturas del panel en producción (1080p)
```

### ¿Qué documento consultar según la necesidad?

- **Para entender la norma, rúbrica y contrato:** Consultar [`docs/requisitos/README.md`](docs/requisitos/README.md) y [`docs/requisitos/ENUNCIADO.md`](docs/requisitos/ENUNCIADO.md).
- **Para evaluar los 5 criterios de la rúbrica (Nivel Sobresaliente):** Leer [`docs/memoria.md`](docs/memoria.md) (extracción en apartado 1, diccionario en 2, calidad en 3, modelado en 4, análisis e insights en 5, complejidad y costes en 6).
- **Para verificar la lista final de comprobación:** Revisar [`docs/entregables-checklist.md`](docs/entregables-checklist.md).
- **Para reproducir el despliegue en Netlify y ngrok:** Seguir [`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md).
- **Para comprobar las pruebas de aceptación y fallos controlados:** Explorar [`docs/evidencias/README.md`](docs/evidencias/README.md).
- **Para el cuadro de mando Plotly (KPIs 2025):** Ver [`docs/dashboard-kpis.md`](docs/dashboard-kpis.md) y la ruta pública [`/dashboard/`](https://observatorio-sismico-alvaro.netlify.app/dashboard/).
- **Para conectar Google Colab / Jupyter con Supabase y Plotly:** Consultar [`docs/supabase-colab.md`](docs/supabase-colab.md) o [abrir en Google Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb).
- **Para exploración BI sobre PostgreSQL (Metabase opcional):** Consultar [`docs/metabase.md`](docs/metabase.md).

---

## 5. Arquitectura y Flujo de Datos

El sistema respeta la arquitectura obligatoria de **cinco servicios aislados en Docker Compose** comunicados mediante una red interna, añadiendo soporte opcional para persistencia gestionada en **Supabase (PostgreSQL 17)**, análisis en **Google Colab / JupyterLab** y **Metabase BI**:

```mermaid
flowchart LR
    USGS["7 Redes Sísmicas\n(USGS, EMSC, ISC...)"] -->|HTTP Polling| P["Productor Python\n(aiokafka)"]
    P -->|Topic: terremotos.live\nKey: event_id, acks=all| K[("Apache Kafka 4.1\n(KRaft Broker)")]
    K -->|Batch polling\nManual commit| C["Consumidor Python\n(Shapely STRtree)"]
    NAT["Natural Earth\n(177 polígonos)"] -.->|Point-in-Polygon| C
    C -->|Transacción atómica\nON CONFLICT upsert| DB[("Supabase PostgreSQL 17\n(+ respaldo pgdata)")]
    DB -->|SQL optimizado\nÍndices B-Tree| API["API FastAPI\n(Uvicorn :8000)"]
    DB -->|Vistas bi.*\nSSL Pooler| COLAB["Google Colab / Jupyter\n& Metabase BI"]
    API -->|HTTP local| T["Túnel ngrok\n(HTTPS seguro)"]
    T -->|CORS + GeoJSON| NET["Panel Angular 20\n(Netlify SPA 3D)"]
```

### Componentes y Responsabilidades

| Servicio / Capa | Tecnología | Rol y Responsabilidad | Ubicación / Puerto |
| --- | --- | --- | --- |
| **Productor** | Python 3.12 + `aiokafka` | Sondeo periódico de USGS y 6 redes adicionales (`EXTRA_SOURCES`), filtrado y publicación en Kafka. | Contenedor `producer` |
| **Broker** | Apache Kafka 4.1 (KRaft) | Transporte persistente, particionado por clave y retención temporal de mensajes. | Contenedor `kafka` (`:9092`) |
| **Consumidor** | Python 3.12 + `shapely` | Validación, cuarentena, deduplicación multi-fuente, asignación espacial de país y persistencia transaccional. | Contenedor `consumer` |
| **Base de Datos (Nube)** | Supabase (PostgreSQL 17) | Persistencia principal en la nube (`DATABASE_URL` con SSL *Session Pooler*), seguridad RLS y vistas analíticas `bi.*`. | Nube (`eu-central-1:5432`) |
| **Base de Datos (Local)** | PostgreSQL 16 (Alpine) | Instancia local de respaldo (`pgdata`) y base interna de configuración para Metabase. | Contenedor `postgres` (`:5432`) |
| **API** | Python 3.12 + `FastAPI` | Exposición de `/api/salud`, `/api/eventos` y `/api/estadisticas` con reutilización de conexión por petición. | Contenedor `api` (`127.0.0.1:8000`) |
| **Túnel** | ngrok Agent | Publicación HTTPS fija (`https://jasmine-unpainted-oat.ngrok-free.dev`) hacia la API local. | Host anfitrión |
| **Frontend & Dashboard** | Angular 20 + Three.js + Plotly | Globo 3D interactivo (`/`), fallback offline con Netlify Blobs y dashboard estático 2025 (`/dashboard/`) compilado desde Supabase. | Netlify (SPA pública) |
| **Metabase** *(opcional)* | `metabase/metabase` + perfil `bi` | Exploración analítica y dashboards visuales sobre `bi.*` (`metabase_ro` o Supabase). | Local (`127.0.0.1:${METABASE_PORT:-3000}`) |
| **JupyterLab** *(opcional)* | Python 3.12 + `Plotly` (perfil `jupyter`) | Ejecución local en contenedor de [`observatorio_plotly_colab.ipynb`](notebooks/observatorio_plotly_colab.ipynb) y [`observatorio_sismico.ipynb`](notebooks/observatorio_sismico.ipynb). | Local (`127.0.0.1:${JUPYTER_PORT:-8888}`) |

---

## 6. Estructura del Repositorio de Código

```text
Observatorio-Sismico/
├── api/                         # Código del servicio FastAPI
│   └── main.py                  # Endpoints REST, CORS, conexión compartida y control de errores
├── common/                      # Código compartido entre servicios Python y scripts
│   ├── db.py                    # Conector psycopg v3 (soporte local Docker y Supabase SSL)
│   ├── message.py               # Serialización del contrato de mensajes Kafka
│   └── sources.py               # Adaptadores y prioridades de las 7 fuentes sísmicas
├── consumer/                    # Código del servicio Consumidor
│   ├── main.py                  # Bucle de consumo aiokafka, commit manual y coordinación
│   ├── validate.py              # Reglas de calidad y desvío a cuarentena
│   ├── geo.py                   # Enriquecimiento espacial Point-in-Polygon con STRtree
│   ├── duplicates.py            # Correlación espaciotemporal de duplicados entre fuentes
│   └── persist.py               # Escritura idempotente en evento_actual y evento_version
├── producer/                    # Código del servicio Productor
│   ├── main.py                  # Extracción continua de feeds y publicación en Kafka
│   ├── feeds.py                 # Definición de URLs, ventanas y parseo FDSN/GeoJSON
│   ├── history.py               # Descarga masiva del histórico FDSN 2025 M≥4
│   └── replay.py                # Reproductor acelerado de eventos históricos
├── frontend/                    # Aplicación Angular 20 + dashboard estático
│   ├── src/app/                 # Componentes: Globo 3D, filtros, tabla y métricas
│   ├── public/config.json       # Configuración de endpoint ngrok / local
│   ├── public/dashboard/        # Dashboard estático 2025 compilado desde Supabase
│   └── netlify/                 # Funciones serverless (Netlify Blobs para modo offline)
├── sql/                         # Scripts de inicialización y esquemas de base de datos
│   ├── 01_schema.sql            # Esquema principal (evento_actual, evento_version, cuarentena)
│   ├── 02_replay_schema.sql     # Esquema aislado para reproducción histórica
│   ├── 03_consulta_fdsn.sql     # Control de ingesta histórica
│   ├── 04_fuentes.sql           # Soporte de deduplicación multi-fuente
│   └── 05_metabase.sql          # Vistas analíticas de solo lectura (esquema bi)
├── notebooks/                   # Cuadernos Colab/Jupyter (observatorio_plotly_colab.ipynb y observatorio_sismico.ipynb)
├── scripts/                     # Generador del dashboard KPI 2025 y scripts de verificación
├── compose.yaml                 # Definición de los 5 servicios base + perfiles opcionales bi/jupyter
├── Dockerfile                   # Imagen reproducible para producer, consumer y api
├── Dockerfile.jupyter           # Imagen opcional de JupyterLab para ejecutar notebooks en local
├── pyrefly.toml                 # Configuración de comprobación de tipos (omite imports opcionales de Colab/Docker)
├── .markdownlint-cli2.jsonc     # Reglas de validación Markdown (junto con .markdownlint.json)
└── .env.example                 # Plantilla de variables de entorno sin credenciales
```

---

## 7. Puesta en Marcha (Instrucciones Reproducibles)

### Requisitos Previos

- **Docker Desktop** (con backend WSL2 habilitado en Windows).
- **Git** (cliente de línea de comandos).
- **Python 3.12+** (opcional para entorno virtual local `.venv` y ejecución de scripts en host).
- **Node.js** (v20+ o v22 LTS) y `npm` (solo para desarrollo frontend local).
- **ngrok** (cliente CLI instalado mediante `winget install ngrok.ngrok` o desde [ngrok.com](https://ngrok.com/download)).

---

### A. Puesta en marcha desde cero (PC nuevo)

#### 1. Clonar el repositorio

```bash
git clone https://github.com/Almucero/Observatorio-Sismico.git
cd Observatorio-Sismico
```

#### 2. Configurar variables de entorno (`.env`)

Copiar la plantilla de ejemplo:

```bash
cp .env.example .env
```

- Por defecto `.env.example` apunta al contenedor `postgres` local.
- Para conectar todo el pipeline con **Supabase**, se configuran `POSTGRES_SSL=require` y `DATABASE_URL` con la URI *Session Pooler* (`:5432`), junto con el token en `NGROK_AUTHTOKEN` para el túnel.
- Si el panel público de Netlify consulta la API mediante ngrok, añadir `https://observatorio-sismico-alvaro.netlify.app` a `CORS_ORIGINS` (la plantilla solo incluye orígenes locales por defecto).
- Variables opcionales útiles: `COMPOSE_PROFILES=bi,jupyter` para levantar Metabase y JupyterLab automáticamente con `docker compose up -d`, y `METABASE_PORT` / `JUPYTER_PORT` si `:3000` o `:8888` están ocupados en el equipo.

#### 3. Construir y arrancar los 5 servicios Docker Compose

Con Docker Desktop en marcha, construir y levantar el stack:

```bash
docker compose up --build -d
```

- **Verificar que todos los servicios están saludables:**

  ```bash
  docker compose ps
  ```

  *(Los 5 contenedores `kafka`, `postgres`, `producer`, `consumer` y `api` deben figurar en estado `Up` y `healthy`).*
- **Comprobar la API localmente:**
  Abrir en el navegador [http://127.0.0.1:8000/api/salud](http://127.0.0.1:8000/api/salud).

#### 4. Levantar el túnel HTTPS con ngrok

En una terminal independiente (si `winget` instaló una versión inferior a `3.30.0`, ejecutar antes `ngrok update` para evitar `ERR_NGROK_121`; registrar el token en el cliente una vez con `ngrok config add-authtoken <NGROK_AUTHTOKEN>` y en Windows apuntar a `127.0.0.1`):

```powershell
ngrok http 127.0.0.1:8000 --url https://jasmine-unpainted-oat.ngrok-free.dev
```

*(Al utilizar el dominio dev estático asignado, la URL `https://jasmine-unpainted-oat.ngrok-free.dev` se mantiene fija sin necesidad de reconfigurar el frontend).*

#### 5. Abrir el panel frontend y regenerar el dashboard 2025

- **En producción (Netlify):** [observatorio-sismico-alvaro.netlify.app](https://observatorio-sismico-alvaro.netlify.app) y [observatorio-sismico-alvaro.netlify.app/dashboard/](https://observatorio-sismico-alvaro.netlify.app/dashboard/).
- **En local (opcional):**

  ```bash
  cd frontend
  npm ci
  npm start
  ```

  Disponible en [http://localhost:4200](http://localhost:4200).
- **Regenerar el dashboard estático `/dashboard/` desde Supabase (y preparar `.venv` para ejecutar cuadernos en local):**

  ```bash
  python -m venv .venv
  .venv/Scripts/python -m pip install -r requirements.txt pandas plotly sqlalchemy nbformat ipykernel
  .venv/Scripts/python scripts/build_dashboard_kpis.py
  ```

---

### B. Operación diaria

Una vez configurado inicialmente, el sistema se reanuda en tres pasos (si `COMPOSE_PROFILES=bi,jupyter` está definido en `.env`, `docker compose up -d` levanta también Metabase y JupyterLab):

```bash
# 1. Levantar contenedores en segundo plano
docker compose up -d

# 2. Iniciar el túnel HTTPS (en otra terminal)
ngrok http 127.0.0.1:8000 --url https://jasmine-unpainted-oat.ngrok-free.dev

# 3. Abrir el panel en el navegador
# https://observatorio-sismico-alvaro.netlify.app
```

Para detener el stack:

```bash
docker compose down
```

*(Los datos persisten en Supabase y, como respaldo local, en el volumen Docker `pgdata`).*

### C. Inteligencia de Negocio opcional con Metabase (`--profile bi`)

Para levantar **Metabase** sin alterar el arranque estándar de los 5 servicios obligatorios (o incluirlo automáticamente fijando `COMPOSE_PROFILES=bi,jupyter` en `.env`):

```bash
docker compose --profile bi up -d
```

- Acceso local en **[http://127.0.0.1:3000](http://127.0.0.1:3000)** (configurable con `METABASE_PORT` en `.env`, p. ej. `3001`; restringido a local sin exposición por ngrok).
- El servicio auxiliar `metabase-init` crea automáticamente la base interna `metabase`, el rol de solo lectura `metabase_ro` y las vistas del esquema `bi` ([`sql/05_metabase.sql`](sql/05_metabase.sql)). En el asistente web puede conectarse tanto **Supabase** (*Session Pooler*, SSL `require`) como el PostgreSQL local de Docker (`postgres`).
- La configuración inicial y los cuadros guardados en Metabase persisten localmente en el volumen `pgdata` (y `metabase_data`), por lo que al desplegar en un equipo distinto se repite el asistente de bienvenida.
- Documentación técnica de vistas, conexión y persistencia: [`docs/metabase.md`](docs/metabase.md).

### D. PostgreSQL en la nube (Supabase) y Cuaderno Plotly (Colab / `--profile jupyter` / `.venv`)

- [`common/db.py`](common/db.py) admite conexión remota con SSL (`DATABASE_URL` y `POSTGRES_SSL=require`) para operar con **Supabase** (*Session Pooler* en puerto `5432`) manteniendo la compatibilidad total con el PostgreSQL local de Docker.
- El cuaderno [`notebooks/observatorio_plotly_colab.ipynb`](notebooks/observatorio_plotly_colab.ipynb) ([abrir en Google Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb)) incluye salidas preguardadas visibles sin ejecutar nada y puede actualizarse desde **Google Colab** (con el secreto privado `DATABASE_URL` del propietario o entrada interactiva vía `getpass`), en local directo con `.venv` e `ipykernel`, o mediante el servicio opcional de JupyterLab (**[http://127.0.0.1:8888/lab/tree/observatorio_plotly_colab.ipynb?token=observatorio](http://127.0.0.1:8888/lab/tree/observatorio_plotly_colab.ipynb?token=observatorio)**):

```bash
docker compose --profile jupyter up --build -d
```

- El servicio `jupyter` es opcional y no interviene en el pipeline ni en la web pública; sirve únicamente como entorno reproducible para ejecutar cuadernos. Las diferencias en local (`IN_COLAB = False`, `.env`, `2.200` puntos base en mapa y renderizador `notebook_connected` por CDN) se detallan en [`docs/supabase-colab.md`](docs/supabase-colab.md).

---

## 8. Ingesta Histórica y Reproducción Acelerada (Replay)

### Carga del histórico de referencia (Año 2025, M $\ge$ 4)

Para cargar o regenerar los sismos históricos de 2025 de USGS:

```bash
docker compose run --rm --no-deps producer python -m producer.history --source usgs --year 2025 --min-mag 4
```

### Simulación con Replay Acelerado

Para reproducir actividad histórica en tiempo real mediante simulación controlada:

```bash
docker compose run --rm --no-deps producer python -m producer.replay --limit 50 --speed 60
```

- **Aislamiento garantizado:** Se publica en el topic `terremotos.replay` y se almacena en el esquema aislado `replay.*`, etiquetado visiblemente como `REPRODUCCIÓN` en el panel, sin mezclar datos en vivo.

---

## 9. Mapeo de Evidencias de Evaluación (Rúbrica oficial)

A continuación se resume la correspondencia entre los cinco criterios de la rúbrica oficial (nivel **Sobresaliente, 9–10**) y sus evidencias comprobables en el repositorio:

| Criterio | Requisito de Rúbrica | Evidencia en el Repositorio | Ubicación Detallada |
| --- | --- | --- | --- |
| **1. Extracción** | Carga continua y masiva, tipado estricto, unidades y gestión de cuotas. | Ingesta de USGS (`all_day.geojson`), FDSN 2025 (18.302 sismos) y 6 fuentes adicionales con backoff exponencial. | [`docs/memoria.md` (apartado 1)](docs/memoria.md#1-extracción-y-procedencia) · [`sql/03_consulta_fdsn.sql`](sql/03_consulta_fdsn.sql) |
| **2. Calidad** | Análisis completo en 6 dimensiones con acciones de limpieza y cuarentena. | Validación de completitud, unicidad, validez, consistencia, actualidad y exactitud. Aislamiento de anomalías sin descarte ciego. | [`docs/memoria.md` (apartado 3)](docs/memoria.md#3-calidad-6-dimensiones--acciones) · [`docs/evidencias/calidad.json`](docs/evidencias/calidad.json) |
| **3. Modelado** | Modelo relacional optimizado, claves, integración geográfica e idempotencia. | Esquema con separación de hechos y versiones (`evento_actual`, `evento_version`). Índices B-Tree compuestos y Point-in-Polygon espacial. | [`docs/memoria.md` (apartado 4)](docs/memoria.md#4-modelo-conceptual--lógico--físico) · [`sql/01_schema.sql`](sql/01_schema.sql) |
| **4. Análisis** | Agregaciones temporales, distribuciones, comparación histórica y $\ge 3$ conclusiones. | Ventanas fijas de 1h UTC, distribución de magnitud/profundidad, comparación de 24h vs. media 2025 y 3 conclusiones fundamentadas. | [`docs/memoria.md` (apartado 5)](docs/memoria.md#5-análisis-3-conclusiones) · [`docs/evidencias/capturas/`](docs/evidencias/capturas/) |
| **5. Reflexión** | Complejidad algorítmica ($O$), mediciones en 3 tamaños, escalado a $10^8$ y costes. | Coste formal de 3 operaciones clave, benchmarks empíricos en 3 volúmenes, proyección a 100M filas, desglose de costes y 3 mejoras. | [`docs/memoria.md` (apartado 6)](docs/memoria.md#6-complejidad-mediciones-costes-mejoras) · [`docs/entregables-checklist.md`](docs/entregables-checklist.md) |

---

## 10. Licencias y Fuentes de Datos

### 10.1 Catálogos y Redes Sismológicas Integradas

Para garantizar una cobertura global equilibrada y corregir el sesgo geográfico de detección hacia Norteamérica, el observatorio integra múltiples fuentes y agencias oficiales:

| Red / Agencia | Entidad y Ámbito | Cobertura | Formato / Protocolo | Muestreo | Licencia de los Datos |
| --- | --- | --- | --- | :---: | --- |
| **USGS** | *United States Geological Survey* (EE. UU.) | Mundial ($M \ge 4.0$) y exhaustiva en Norteamérica ($M \ge 0$) | GeoJSON Feed (`all_day.geojson`) y FDSN-WS Event | 60 s | Dominio público ([U.S. Government Work](https://earthquake.usgs.gov/)) |
| **EMSC** | *European-Mediterranean Seismological Centre* (Europa) | Europa, Mediterráneo y mundial en tiempo real vía redes asociadas (IGN, INGV) | GeoJSON API / REST (`geofon.gfz-potsdam.de`) | 120 s | Creative Commons Attribution 4.0 ([CC BY 4.0](https://www.emsc-csem.org/)) |
| **ISC** | *International Seismological Centre* (Reino Unido) | Catálogo definitivo consolidado de observatorios nacionales | FDSN-WS Event (texto delimitado) | 1800 s | Acceso abierto para investigación científica ([ISC](http://www.isc.ac.uk/)) |
| **GeoNet** | *GNS Science & Toka Tū Ake EQC* (Nueva Zelanda) | Nueva Zelanda y región suroeste del Pacífico | FDSN-WS Event | 300 s | Creative Commons Attribution 3.0 NZ ([CC BY 3.0 NZ](https://www.geonet.org.nz/)) |
| **NRCan** | *Natural Resources Canada* (Canadá) | Red sismográfica nacional de Canadá y zonas árticas | FDSN-WS Event | 600 s | [Open Government Licence - Canada](https://earthquakescanada.nrcan.gc.ca/) |
| **USP** | *Universidade de São Paulo* (Brasil) | Brasil y plataforma continental sudamericana (Rede Sismográfica Brasileira) | FDSN-WS Event | 900 s | Acceso abierto científico ([USP Moho](http://moho.iag.usp.br/)) |
| **KAGSR** | *Kamchatka Geophysical Survey* (Rusia) | Península de Kamchatka, Mar de Bering e Islas Kuriles | REST API / JSON | 600 s | Datos abiertos de monitorización sísmica regional |

> **Deduplicación multi-fuente:** Todos los eventos se normalizan a un esquema unificado en UTC. Cuando varias agencias notifican el mismo seísmo con identificadores diferentes, el pipeline aplica una deduplicación espaciotemporal en PostgreSQL ($|\Delta t| \le 16\text{ s}$, $\text{distancia} \le 200\text{ km}$), priorizando agencias primarias sobre agregadores y registrando la correlación en `evento_duplicado` sin pérdida de versiones.

---

### 10.2 Cartografía y Georreferenciación

- **Natural Earth Vector (Admin 0 – Countries):** Fronteras y geometrías vectoriales de 177 países (escala 1:110M) empleadas para el enriquecimiento espacial mediante *Point-in-Polygon* (STRtree de Shapely) y renderizado en el globo 3D. Distribuido bajo [Dominio Público](https://www.naturalearthdata.com/about/terms-of-use/).
- **OpenStreetMap:** Referencias geográficas y coordenadas de validación. Distribuido bajo licencia abierta [ODbL](https://www.openstreetmap.org/copyright).

---

### 10.3 Componentes y Dependencias de Código Abierto

- **Broker y Transporte Distribuido:** [Apache Kafka](https://kafka.apache.org/) (Apache License 2.0).
- **Almacenamiento Relacional (Local y Nube):** [PostgreSQL](https://www.postgresql.org/) (PostgreSQL License) y [Supabase](https://supabase.com/) (PostgreSQL 17 gestionado con SSL y Row Level Security).
- **Ecosistema Backend (Python 3.12):** `FastAPI` (MIT), `Uvicorn` (BSD-3-Clause), `aiokafka` (Apache 2.0), `psycopg` (LGPL-3.0), `Shapely` (BSD-3-Clause), `httpx` (BSD-3-Clause) y `python-dotenv` (BSD-3-Clause).
- **Analítica, BI y Notebooks:** `Pandas` (BSD-3-Clause), `Plotly` (MIT), `SQLAlchemy` (MIT), `JupyterLab` (BSD-3-Clause) y `Metabase` (AGPL / Open Source BI).
- **Frontend SPA y 3D (TypeScript):** `Angular 20` (MIT), `Three.js` (MIT) y `three-globe` (MIT).
- **Servicios de Red y Despliegue:** `ngrok` (túnel TLS seguro) y `Netlify` (alojamiento Jamstack con persistencia en Blobs).

---

### 10.4 Licencia del Proyecto

El código fuente, los esquemas SQL y la documentación técnica del **Observatorio de Actividad Sísmica** han sido desarrollados para el Curso de Especialización en Inteligencia Artificial y Big Data (IABD), bajo los términos de la **[Licencia MIT](https://opensource.org/licenses/MIT)**.
