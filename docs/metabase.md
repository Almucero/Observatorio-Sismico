# Metabase BI · Exploración Analítica sobre PostgreSQL

Documentación técnica de la integración opcional de **Metabase** dentro del Observatorio de Actividad Sísmica.

---

## 1. Propósito dentro de la arquitectura

**Metabase** proporciona una capa interna de *Business Intelligence* (BI) sobre **PostgreSQL**, complementando las otras dos interfaces del proyecto:

| Herramienta | Acceso | Fuente de datos | Función |
| --- | --- | --- | --- |
| **Globo 3D (Angular + Three.js)** | [`/`](https://observatorio-sismico-alvaro.netlify.app/) (Netlify o `:4200`) | API FastAPI (`/api/eventos`, `/api/estadisticas`) | Visualización 3D pública en tiempo real y modo resiliencia. |
| **Cuadro de mando KPI 2025** | [`/dashboard/`](https://observatorio-sismico-alvaro.netlify.app/dashboard/) ([docs](dashboard-kpis.md)) | Supabase (`bi.v_sismos_actuales` → HTML estático) | Informe estático anual 2025 (`M ≥ 4` USGS) con Plotly. |
| **Cuaderno Analítico (Colab / Jupyter)** | [Google Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb) ([docs](supabase-colab.md)) | Supabase (`bi.*`) | Auditoría en vivo y cuadro de mando 2025 con Plotly Python (mismos filtros que `/dashboard/`). |
| **Metabase BI** | `http://127.0.0.1:3000` (solo local) | PostgreSQL directo (esquemas `bi`, `public` y `replay`) | Exploración SQL/visual ad-hoc, auditoría de calidad y dashboards internos. |

---

## 2. Integración en Docker Compose (`--profile bi`)

Para preservar los **5 servicios obligatorios** al ejecutar `docker compose up --build -d` (`kafka`, `postgres`, `producer`, `consumer`, `api`), Metabase se define en [`compose.yaml`](../compose.yaml) bajo el **perfil opcional `bi`**:

- **`metabase-init`** (`postgres:16-alpine`, `profiles: ["bi"]`, `restart: "no"`):
  - Espera a que `postgres` alcance estado saludable (`service_healthy`).
  - Crea la base de datos interna `metabase` (si no existe) dentro del servidor PostgreSQL para almacenar usuarios, preguntas y dashboards de Metabase.
  - Crea o actualiza el rol de solo lectura `metabase_ro` (`METABASE_RO_USER` / `METABASE_RO_PASSWORD`).
  - Aplica de forma idempotente [`sql/05_metabase.sql`](../sql/05_metabase.sql) sobre `observatorio`, asegurando la disponibilidad del esquema `bi` tanto en arranques limpios como sobre volúmenes `pgdata` ya existentes.
  - Concede permisos `SELECT` de solo lectura a `metabase_ro` sobre `public`, `replay` y `bi`.
- **`metabase`** (`metabase/metabase:v0.64.9`, `profiles: ["bi"]`):
  - Expone la interfaz web únicamente en `127.0.0.1:3000`.
  - Persiste su metadata interna en PostgreSQL (`MB_DB_TYPE=postgres`, base `metabase`) y mantiene el volumen `metabase_data:/metabase-data`.
  - Se configura en español (`MB_SITE_LOCALE=es`), UTC (`JAVA_TIMEZONE=UTC`) y memoria acotada (`-Xms256m -Xmx1024m`).

---

## 3. Arranque y parámetros de conexión

```bash
# Levantar los 5 servicios base junto con el perfil opcional BI
docker compose --profile bi up -d

# Verificar estado (la inicialización inicial de la JVM tarda ~45-90 s)
docker compose --profile bi ps
```

Acceso web local: **[http://127.0.0.1:3000](http://127.0.0.1:3000)** (si se define `COMPOSE_PROFILES=bi` en `.env`, se incluye automáticamente en `docker compose up -d`).

Parámetros de conexión a PostgreSQL dentro de la red interna Docker:

| Parámetro | Valor | Notas |
| --- | --- | --- |
| **Host** | `postgres` | Nombre del servicio en Docker Compose. |
| **Puerto** | `5432` | Puerto interno de PostgreSQL. |
| **Base de datos** | `observatorio` | Base de datos sísmica (distinta de la BD interna `metabase`). |
| **Usuario** | `metabase_ro` | Rol de solo lectura (`METABASE_RO_USER`). |
| **Contraseña** | Valor de `METABASE_RO_PASSWORD` | Configurado en `.env`. |
| **SSL** | Desactivado (red Docker local) | Activar (`require`) si se conecta contra la instancia externa en Supabase. |

---

## 4. Vistas analíticas del esquema `bi` ([`sql/05_metabase.sql`](../sql/05_metabase.sql))

| Vista | Descripción |
| --- | --- |
| `bi.v_sismos_actuales` | Eventos vigentes (`evento_actual`) enriquecidos con país resuelto (`pais_nombre`, `continente`, `subregion`), bandas (`banda_magnitud`, `banda_profundidad`), `fuente`, `n_fuentes_extra`, `otras_fuentes`, `retraso_ingesta_min` y flag `es_prueba`. |
| `bi.v_actividad_horaria` | Agregado horario UTC por fuente, país y banda de magnitud (excluye registros `test-%`). |
| `bi.v_resumen_paises` | Totales por país (incluyendo `SIN_PAIS` / `Sin país asignado`), ventana de 24h, año 2025, `M ≥ 6` y magnitud máxima. |
| `bi.v_calidad_cuarentena` | Registros rechazados en `cuarentena` con `motivo`, `fuente` y `mode` extraídos del `payload_json`. |
| `bi.v_duplicados_fuentes` | Correlaciones de `evento_duplicado` cruzadas con su evento principal (`distancia_km`, `diferencia_s`, `pais_nombre`). |
| `bi.v_salud_fuentes` | Estado y retraso de `estado_ingesta` cruzado con el registro de descargas históricas `consulta_fdsn`. |
| `bi.v_sismos_replay` | Vista aislada sobre `replay.evento_actual` con país y bandas, sin mezcla con datos `live`. |

---

## 5. Seguridad y evolución

- El puerto `:3000` permanece enlazado únicamente a `127.0.0.1` y no se expone por el túnel ngrok de producción.
- Ante cambios futuros en el esquema SQL de `public` o `replay`, basta con actualizar [`sql/05_metabase.sql`](../sql/05_metabase.sql) y volver a ejecutar `metabase-init`.
- Si se conecta contra PostgreSQL gestionado en Supabase (ver [`docs/supabase-colab.md`](supabase-colab.md)), la conexión se realiza mediante el *Session Pooler* (`:5432`) con SSL habilitado.
