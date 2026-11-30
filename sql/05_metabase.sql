-- Capa analítica de solo lectura para Metabase (esquema bi).
-- Se ejecuta al inicializar Postgres y de forma idempotente en metabase-init.

CREATE SCHEMA IF NOT EXISTS bi;

-- Vista principal de eventos vigentes enriquecida con país, bandas y fuentes duplicadas
CREATE OR REPLACE VIEW bi.v_sismos_actuales AS
WITH extra_sources AS (
    SELECT
        evento_principal_id,
        COUNT(*)::INTEGER AS n_fuentes_extra,
        string_agg(DISTINCT source, ', ' ORDER BY source) AS otras_fuentes
    FROM evento_duplicado
    GROUP BY evento_principal_id
)
SELECT
    e.event_id,
    e.event_time,
    (e.event_time AT TIME ZONE 'UTC')::DATE AS fecha_utc,
    date_trunc('hour', e.event_time AT TIME ZONE 'UTC') AS hora_utc,
    EXTRACT(YEAR FROM e.event_time AT TIME ZONE 'UTC')::INTEGER AS anio_utc,
    EXTRACT(MONTH FROM e.event_time AT TIME ZONE 'UTC')::INTEGER AS mes_utc,
    e.updated,
    e.ingested_at,
    ROUND((EXTRACT(EPOCH FROM (e.ingested_at - e.event_time)) / 60.0)::NUMERIC, 2) AS retraso_ingesta_min,
    e.mag,
    e.mag_type,
    CASE
        WHEN e.mag IS NULL THEN 'ND'
        WHEN e.mag < 2 THEN '<2'
        WHEN e.mag < 3 THEN '2-3'
        WHEN e.mag < 4 THEN '3-4'
        WHEN e.mag < 5 THEN '4-5'
        WHEN e.mag < 6 THEN '5-6'
        ELSE '>=6'
    END AS banda_magnitud,
    e.depth_km,
    CASE
        WHEN e.depth_km IS NULL THEN 'ND'
        WHEN e.depth_km < 70 THEN '0-70'
        WHEN e.depth_km < 300 THEN '70-300'
        ELSE '>=300'
    END AS banda_profundidad,
    e.latitude,
    e.longitude,
    e.place,
    COALESCE(e.country_id, 'SIN_PAIS') AS country_id,
    COALESCE(p.name_es, 'Sin país asignado') AS pais_nombre,
    COALESCE(p.continent, 'Océano / Sin asignar') AS continente,
    COALESCE(p.subregion, 'Océano / Sin asignar') AS subregion,
    e.source AS source_raw,
    CASE WHEN e.source = 'usgs-fdsn' THEN 'usgs' ELSE e.source END AS fuente,
    COALESCE(d.n_fuentes_extra, 0) AS n_fuentes_extra,
    d.otras_fuentes,
    (e.event_id LIKE 'test-%' OR e.source = 'test') AS es_prueba
FROM evento_actual e
LEFT JOIN pais p ON p.country_id = e.country_id
LEFT JOIN extra_sources d ON d.evento_principal_id = e.event_id;

-- Serie horaria UTC para gráficos temporales en Metabase (excluye casos sintéticos de prueba)
CREATE OR REPLACE VIEW bi.v_actividad_horaria AS
SELECT
    hora_utc,
    fecha_utc,
    fuente,
    pais_nombre,
    banda_magnitud,
    COUNT(*)::INTEGER AS total_eventos,
    COUNT(mag)::INTEGER AS con_magnitud,
    COUNT(*) FILTER (WHERE mag IS NULL)::INTEGER AS sin_magnitud,
    ROUND(AVG(mag)::NUMERIC, 2) AS mag_media,
    MAX(mag) AS mag_max,
    ROUND(AVG(depth_km)::NUMERIC, 2) AS profundidad_media_km
FROM bi.v_sismos_actuales
WHERE NOT es_prueba
GROUP BY hora_utc, fecha_utc, fuente, pais_nombre, banda_magnitud;

-- Resumen acumulado por país y categoría marítima/sin país
CREATE OR REPLACE VIEW bi.v_resumen_paises AS
SELECT
    country_id,
    pais_nombre,
    continente,
    subregion,
    COUNT(*)::INTEGER AS total_eventos,
    COUNT(*) FILTER (WHERE event_time >= NOW() - INTERVAL '24 hours')::INTEGER AS eventos_24h,
    COUNT(*) FILTER (
        WHERE event_time >= TIMESTAMPTZ '2025-01-01 00:00:00+00'
          AND event_time < TIMESTAMPTZ '2026-01-01 00:00:00+00'
    )::INTEGER AS eventos_2025,
    COUNT(*) FILTER (WHERE mag >= 6)::INTEGER AS fuertes_m6,
    MAX(mag) AS mag_max,
    MAX(event_time) AS ultimo_evento_utc
FROM bi.v_sismos_actuales
WHERE NOT es_prueba
GROUP BY country_id, pais_nombre, continente, subregion;

-- Auditoría de registros enviados a cuarentena (calidad de datos)
CREATE OR REPLACE VIEW bi.v_calidad_cuarentena AS
SELECT
    id,
    event_id,
    motivo,
    ingested_at,
    (ingested_at AT TIME ZONE 'UTC')::DATE AS fecha_utc,
    payload_json->>'source' AS fuente,
    payload_json->>'mode' AS mode,
    (event_id LIKE 'test-%' OR payload_json->>'source' = 'test') AS es_prueba
FROM cuarentena;

-- Correlaciones de duplicados entre fuentes sobre un mismo terremoto principal
CREATE OR REPLACE VIEW bi.v_duplicados_fuentes AS
SELECT
    d.event_id AS duplicado_id,
    d.source AS fuente_duplicada,
    d.evento_principal_id,
    CASE WHEN e.source = 'usgs-fdsn' THEN 'usgs' ELSE e.source END AS fuente_principal,
    d.distancia_km,
    d.diferencia_s,
    d.detectado_en,
    e.event_time AS event_time_principal,
    e.mag AS mag_principal,
    COALESCE(p.name_es, 'Sin país asignado') AS pais_nombre
FROM evento_duplicado d
JOIN evento_actual e ON e.event_id = d.evento_principal_id
LEFT JOIN pais p ON p.country_id = e.country_id;

-- Estado de ingesta por fuente y frescura respecto al reloj actual
CREATE OR REPLACE VIEW bi.v_salud_fuentes AS
WITH historico AS (
    SELECT
        source,
        COUNT(*)::INTEGER AS consultas_fdsn,
        SUM(n_registros)::INTEGER AS registros_fdsn,
        MAX(extraido_en) AS ultima_extraccion_historica
    FROM consulta_fdsn
    GROUP BY source
),
fuente_estado AS (
    SELECT
        clave,
        CASE
            WHEN clave = 'last_ingestion' THEN 'usgs'
            WHEN starts_with(clave, 'last_ingestion_') THEN substr(clave, 16)
            ELSE clave
        END AS fuente,
        valor_ts,
        actualizado_en
    FROM estado_ingesta
)
SELECT
    ei.clave,
    ei.fuente,
    ei.valor_ts AS ultima_ingesta_utc,
    ROUND((EXTRACT(EPOCH FROM (NOW() - ei.valor_ts)) / 60.0)::NUMERIC, 1) AS minutos_desde_ingesta,
    ei.actualizado_en,
    COALESCE(h.consultas_fdsn, 0) AS consultas_fdsn,
    COALESCE(h.registros_fdsn, 0) AS registros_fdsn,
    h.ultima_extraccion_historica
FROM fuente_estado ei
LEFT JOIN historico h ON h.source = ei.fuente;

-- Vista aislada para inspeccionar eventos del modo replay sin mezclar con live
CREATE OR REPLACE VIEW bi.v_sismos_replay AS
SELECT
    r.event_id,
    r.event_time,
    r.replayed_at,
    r.updated,
    r.ingested_at,
    r.mag,
    r.mag_type,
    CASE
        WHEN r.mag IS NULL THEN 'ND'
        WHEN r.mag < 2 THEN '<2'
        WHEN r.mag < 3 THEN '2-3'
        WHEN r.mag < 4 THEN '3-4'
        WHEN r.mag < 5 THEN '4-5'
        WHEN r.mag < 6 THEN '5-6'
        ELSE '>=6'
    END AS banda_magnitud,
    r.depth_km,
    CASE
        WHEN r.depth_km IS NULL THEN 'ND'
        WHEN r.depth_km < 70 THEN '0-70'
        WHEN r.depth_km < 300 THEN '70-300'
        ELSE '>=300'
    END AS banda_profundidad,
    r.latitude,
    r.longitude,
    r.place,
    COALESCE(r.country_id, 'SIN_PAIS') AS country_id,
    COALESCE(p.name_es, 'Sin país asignado') AS pais_nombre,
    r.source
FROM replay.evento_actual r
LEFT JOIN pais p ON p.country_id = r.country_id;
