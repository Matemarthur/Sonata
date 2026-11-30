# Sonata

Reproductor de música local para Linux. Biblioteca estilo iTunes (canciones, álbumes,
artistas, géneros, playlists inteligentes) y pantalla "Reproduciendo ahora" estilo Poweramp
(portada grande, color de acento sacado de la portada, espectro, ecualizador de 10 bandas y cola).

## Instalar (CachyOS / Arch)

    ./install.sh

Instala `mpv` y `ffmpeg` con pacman, crea un entorno virtual con PySide6, mutagen, numpy y
python-mpv, y agrega "Sonata" al menú de aplicaciones.

## Usar

1. Abre Sonata y pulsa **Usar mi carpeta de música** (o *Agregar carpeta…* en la barra lateral).
2. Doble clic en una canción para reproducirla. Clic derecho: siguiente, cola, favorita.
3. El botón de ecualizador (arriba a la derecha) o `Ctrl+L` abre la pantalla de reproducción.

| Atajo | Acción |
|---|---|
| Espacio | Reproducir / pausa |
| Ctrl+→ / Ctrl+← | Siguiente / anterior |
| Ctrl+↑ / Ctrl+↓ | Volumen |
| Ctrl+F | Buscar |
| Ctrl+L | Pantalla de reproducción |
| Esc | Cerrar pantalla de reproducción |

Datos en `~/.local/share/sonata` (biblioteca), `~/.config/sonata` (ajustes) y `~/.cache/sonata` (portadas).

## Notas técnicas

- Audio: libmpv. El ecualizador es una cadena de filtros `lavfi` (equalizer + alimiter).
- Espectro: se precalcula con ffmpeg + numpy al cargar cada pista y se sincroniza con la posición.
- Sin libmpv, la app abre en "modo simulado" (sin sonido) y lo avisa abajo a la izquierda.

## Pruebas

    python tests/make_samples.py /tmp/musica-prueba   # genera 29 pistas con etiquetas y portadas
    python tests/backend_check.py /tmp/musica-prueba  # escaneo, consultas, playlists, espectro, filtros
    python tests/screenshots.py /tmp/musica-prueba    # capturas offscreen de cada pantalla

## Configuración (v0.2.0)
Botón del engranaje (arriba a la derecha) o `Ctrl+,`: tema (sistema/oscuro/medianoche/claro), color de acento,
idioma (automático/español/inglés), carpetas de música, normalización de volumen y espectro.

## Próximamente / Coming soon
- Editar las etiquetas de varias canciones a la vez
- Cambiar la portada de una canción
- Descargar etiquetas y portadas automáticamente (MusicBrainz)
- Borrar canciones desde la interfaz
