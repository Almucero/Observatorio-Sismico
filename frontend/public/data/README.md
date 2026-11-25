# Extractos de datos estáticos

| Archivo | Contenido |
|---------|-----------|
| `sismos-2025-m4.csv` | Catálogo USGS 2025, magnitud ≥ 4 (~18 302 filas), exportado desde PostgreSQL |

Regeneración: `python scripts/export_sismos_2025.py` (Compose/Postgres activo).
Usado por el [cuadro de mando KPI](../dashboard/) y documentado en [`docs/dashboard-kpis.md`](../../../docs/dashboard-kpis.md).
