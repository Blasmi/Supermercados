# Comparador de supermercados (se actualiza solo)

## Puesta en marcha
1. Crea un repositorio en GitHub (público) y sube todo el contenido de esta carpeta, incluida `.github`.
2. Settings → Pages → Source: "Deploy from a branch" → Branch `main`, carpeta `/docs`.
3. Pestaña Actions → "Actualizar precios" → Run workflow (primera prueba). Mira el log: te dice qué productos encontró.
4. Tu web estará en https://TU-USUARIO.github.io/NOMBRE-REPO/

Después se ejecuta sola cada día a las 06:00 UTC.

## Ajustar
- Productos mal emparejados: edita sus reglas `R([...])` en `scripts/update_prices.py` (palabras que debe y no debe contener).
- Otro súper: añade una función lector y regístrala en `FETCHERS`.
- Zona de Mercadona: cambia `WH`.
