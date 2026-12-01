# Evidencias de pruebas

Artefactos generados al verificar el pipeline frente a la rúbrica oficial y las pruebas de aceptación.

| Prueba | Cómo reproducir | Resultado |
| --- | --- | --- |
| Evento real USGS → API | `docker compose up -d` + `GET /api/eventos` | [`evento-nuevo.md`](evento-nuevo.md) |
| Idempotencia / revisiones | `docker compose exec api python scripts/evidencia_idempotencia.py` | [`idempotencia.json`](idempotencia.json) |
| Calidad (tipo, coords, mag null, mar) | `docker compose exec api python scripts/evidencia_calidad.py` | [`calidad.json`](calidad.json) |
| Reinicio del consumidor | `docker compose restart consumer` | [`restart-consumidor.md`](restart-consumidor.md) |
| Replay histórico aislado | `docker compose run --rm --no-deps producer python -m producer.replay --limit 8 --speed 2000` | [`replay.md`](replay.md) |
| Duplicados entre fuentes (ampliación) | `docker compose exec consumer python scripts/evidencia_duplicados.py` | [`duplicados-fuentes.json`](duplicados-fuentes.json), [`fuentes-adicionales.md`](fuentes-adicionales.md) |
| Túnel HTTPS ngrok | `ngrok http 127.0.0.1:8000 --url https://jasmine-unpainted-oat.ngrok-free.dev` | [`tunel-ngrok.md`](tunel-ngrok.md) |
| Tolerancia a corte de túnel / API | `docker compose stop` + parada de `ngrok` + recarga del panel Netlify | [`tunel-down-up.md`](tunel-down-up.md) |
| Despliegue público Netlify | Panel en producción + caché offline Blobs | [`netlify-publicado.md`](netlify-publicado.md), [`capturas/`](capturas/README.md) |
