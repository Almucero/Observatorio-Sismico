# Documentación del repositorio

| Carpeta / fichero | Qué es |
| --- | --- |
| [**Observatorio 3D (Netlify)**](https://observatorio-sismico-alvaro.netlify.app/) | Panel web público con globo 3D en vivo, filtros y resiliencia offline |
| [**Cuadro de mando 2025 (`/dashboard/`)**](https://observatorio-sismico-alvaro.netlify.app/dashboard/) | Dashboard web estático Plotly compilado desde Supabase |
| [**Cuaderno analítico (Google Colab)**](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb) | Cuaderno Plotly Python en vivo a Supabase (auditoría + cuadro de mando 2025) |
| [**Vídeo de defensa (YouTube)**](https://youtu.be/cgk_DfAwjEM) | **Grabación audiovisual oficial** (14:42, 1.35x) con timestamps y defensa completa |
| [`README.md` principal](../README.md) | Guía general, arquitectura y puesta en marcha |
| [`requisitos/`](requisitos/README.md) | **Norma del trabajo** (enunciado, contrato, FAQ, entregables…) |
| [`memoria.md`](memoria.md) | **Memoria técnica** completa con análisis, modelo, calidad y costes |
| [`dashboard-kpis.md`](dashboard-kpis.md) | **Cuadro de mando Plotly** 2025 (KPIs/OKR generado desde Supabase, ruta `/dashboard/`) |
| [`supabase-colab.md`](supabase-colab.md) | **Supabase + Google Colab / Jupyter**: BD en la nube, cuaderno Plotly en vivo y sincronización |
| [`metabase.md`](metabase.md) | **Metabase BI** opcional (`--profile bi`, esquema `bi` de solo lectura y conexión PostgreSQL) |
| [`contrato-mensaje-kafka.md`](contrato-mensaje-kafka.md) | Esquema JSON de mensajes Kafka (`terremotos.live` y `terremotos.replay`) y mapeo de fuentes |
| [`DESPLIEGUE.md`](DESPLIEGUE.md) | Instrucciones de despliegue Netlify y túnel ngrok permanente |
| [`entregables-checklist.md`](entregables-checklist.md) | Verificación de entrega frente a rúbrica y criterios de evaluación |
| [`evidencias/`](evidencias/README.md) | Artefactos, logs y pruebas de validación automatizada |
| [`USO-SPECKIT.md`](USO-SPECKIT.md) | Cómo usar Spec Kit / reglas Cursor en este proyecto |

Orden práctico: consultar [`README.md`](../README.md) y [`requisitos/README.md`](requisitos/README.md) → desplegar con [`DESPLIEGUE.md`](DESPLIEGUE.md) → revisar [`memoria.md`](memoria.md) y [`evidencias/`](evidencias/README.md).
