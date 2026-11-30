# Despliegue en producción (ngrok, Netlify y Dashboard 2025)

En este documento recojo la configuración de despliegue que utilizo para exponer la API local de forma segura con **ngrok**, publicar el panel web en **Netlify** y generar el cuadro de mando estático `/dashboard/` desde **Supabase**.

## A) Túnel HTTPS hacia la API local (ngrok)

El backend en Docker Compose corre en local sobre el puerto `8000`. Para conectarlo con la SPA pública en Netlify sin abrir puertos del router ni pagar servidor en la nube, expongo exclusivamente el puerto `:8000` mediante **ngrok** con un dominio estático reservado:

- El `NGROK_AUTHTOKEN` se guarda únicamente en `.env` local (ignorado en `.gitignore`, nunca subido a Git).
- Cliente utilizado en Windows: `ngrok.exe` instalado vía `winget` (`winget install ngrok.ngrok`).
- Arranque del túnel con el backend en marcha:

```powershell
ngrok http 8000 --url https://jasmine-unpainted-oat.ngrok-free.dev
```

La URL permanente es <https://jasmine-unpainted-oat.ngrok-free.dev> y no cambia entre reinicios.

> **Nota de seguridad:** El túnel apunta exclusivamente a la API FastAPI (`:8000`). Los servicios internos (`kafka`, `postgres`, `metabase` en `127.0.0.1:3000` y `jupyter` en `127.0.0.1:8888`) permanecen restringidos a local y no se exponen a Internet.

---

## B) Panel Angular público (Netlify)

El frontend en Angular 20 se despliega desde el repositorio `Almucero/Observatorio-Sismico` en Netlify (`frontend/netlify.toml`):

- **Base directory:** `frontend`
- **Build command:** `npm run build`
- **Publish directory:** `dist/observatorio/browser`
- **URL pública:** <https://observatorio-sismico-alvaro.netlify.app>

Resumen de la configuración aplicada:

1. **Authtoken de ngrok:** Guardado únicamente en `.env` local.
2. **URL HTTPS del túnel:** Dominio estático permanente `https://jasmine-unpainted-oat.ngrok-free.dev` apuntando al puerto `:8000`.
3. **Configuración del cliente (`frontend/public/config.json`):** `apiUrl` apunta al túnel público y `localApiUrl` (`http://127.0.0.1:8000`) se usa automáticamente al abrir el panel en `localhost`.
4. **CORS:** Configurado en FastAPI para admitir exactamente el origen de Netlify y los orígenes locales de desarrollo (`http://localhost:4200` y `http://127.0.0.1:4200`).
5. **Resiliencia offline (`frontend/netlify/functions/ultima-lectura.mjs`):** Si la API o el túnel no responden, el panel mantiene visibles los últimos datos guardados en Netlify Blobs.

---

## C) Cuadro de mando KPI (`/dashboard/`)

Ruta estática publicada junto al mismo build de Netlify en <https://observatorio-sismico-alvaro.netlify.app/dashboard/>, compilada directamente desde **Supabase (`bi.v_sismos_actuales`)** con Plotly, sin depender de CSV intermedios ni de API en ejecución.

- Documentación de KPIs y cuadro de mando: [`dashboard-kpis.md`](dashboard-kpis.md)
- Persistencia en Supabase y cuaderno interactivo: [`supabase-colab.md`](supabase-colab.md) · [Abrir en Google Colab](https://colab.research.google.com/github/Almucero/Observatorio-Sismico/blob/main/notebooks/observatorio_plotly_colab.ipynb)
- Regeneración del HTML estático desde Supabase / PostgreSQL:

```powershell
python scripts/build_dashboard_kpis.py
```
