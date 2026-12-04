# Dashboard para Kindle 4

Genera cada 30 minutos una imagen de 600×800 con la fecha, el clima de la
Ciudad de México y una frase, palabra en italiano o dato curioso que cambia
cada día. GitHub la publica en:

    https://TU-USUARIO.github.io/kindle-dashboard/dashboard.png

El Kindle (con kindle-dash) la descarga y la muestra.

## Archivos

- `generate.py`: arma la imagen (diseño, clima, iconos).
- `contenido.py`: las frases, palabras y datos. Edítalo a gusto.
- `.github/workflows/dashboard.yml`: la tarea automática de GitHub.
- La tipografía (Inter) la instala GitHub en cada ejecución.

## Puesta en marcha en GitHub (una sola vez)

1. Crea un repositorio **público** llamado `kindle-dashboard` y sube estos archivos.
2. En el repo: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. En **Actions**, abre "Generar imagen del Kindle" y pulsa **Run workflow**.
4. Abre `https://TU-USUARIO.github.io/kindle-dashboard/dashboard.png`: ahí está la imagen.

## Probar en tu computadora

    pip install Pillow
    python generate.py --demo        # con datos de clima de ejemplo
