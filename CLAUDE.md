# Sonata: notas para Claude

Reproductor de música local para Linux (CachyOS, KDE Plasma). Python + PySide6 (Qt Quick/QML) + libmpv.
Diseño: biblioteca estilo iTunes + pantalla "Reproduciendo ahora" estilo Poweramp. Interfaz en español e inglés (cambio en vivo), temas oscuro/medianoche/claro/sistema.

## Cómo correrlo
- Una vez: `bash install.sh`. Después: `./sonata.sh` o `.venv/bin/python -m sonata`, siempre desde la raíz del proyecto.
- Datos del usuario: `~/.local/share/sonata` (biblioteca), `~/.config/sonata` (ajustes), `~/.cache/sonata` (portadas).
  `SONATA_HOME=/tmp/x` aísla todo para pruebas.
- Sin libmpv arranca con `NullEngine` (sin sonido) y lo avisa en la barra inferior.

## Estructura
- `sonata/app.py`: arranque; expone `player`, `viz`, `library`, `i18n` y `prefs` a QML como context properties.
- `sonata/translator.py` + `sonata/locales/{es,en}.json`: idiomas. `sonata/prefs.py`: tema, acento y opciones de la pantalla de Configuración.
- `sonata/engine.py`: audio. `MpvEngine` (libmpv) y `NullEngine`; `build_filters()` arma la cadena lavfi del ecualizador.
- `sonata/player.py`: cola, aleatorio, repetición, ecualizador, presets, conteo de reproducciones, color de acento.
- `sonata/db.py`: SQLite y reglas de playlists inteligentes (`build_smart`). `sonata/scanner.py`: escaneo con mutagen y portadas.
- `sonata/library.py`: puente entre la base de datos y QML (secciones, búsqueda, orden, detalle, escaneo).
- `sonata/visualizer.py`: espectro precalculado con ffmpeg + numpy y sincronizado con la posición.
- `qml/`: interfaz. `Main.qml` (ventana), `Theme.qml` (paletas y acentos), `Tr.qml` (traducciones), `SettingsView` (Configuración), `TopBar`, `Sidebar`, `SongsView`, `AlbumsView`,
  `CollectionList`, `NowPlaying`, `EqPanel`, `QueuePanel`, `Spectrum`, `SmartDialog` y componentes pequeños.
- `tests/`: `make_samples.py` (música sintética), `backend_check.py`, `screenshots.py` (capturas offscreen).

## Trampas conocidas de QML en este proyecto
- Los `.qml` se leen del disco al arrancar: no hay compilación, basta reiniciar.
- No llamar `onAlgo` a una propiedad (Qt la toma como manejador de la señal de `algo`).
- No declarar propiedades `left`/`right` en componentes basados en `Item` (son finales).
- No llamar `ContextMenu` a un componente propio (choca con el tipo de Qt 6.9+).
- Biblioteca: acento `Theme.accent`. Pantalla de reproducción: `player.accent` (portada) si `prefs.coverAccent`.
- NUNCA escribir textos ni colores hexadecimales fijos en QML: textos con `Tr.t("clave")` / `Tr.p("clave", n)` y colores con `Theme.*`.
  Toda clave nueva va en `es.json` Y `en.json` (`backend_check.py` falla si faltan).
- Artista desconocido se guarda como `""` en la base y se muestra con `Tr.artist()`.
- Los iconos (`Icon.qml`) usan `layer.enabled` porque `Shape` ignora el `clip` de los Flickable.
- Carpetas de música no disponibles (disco desconectado) NO se borran de la biblioteca al reescanear.

## Cómo verificar cambios
1. `python tests/make_samples.py /tmp/musica-prueba`
2. `QT_QPA_PLATFORM=offscreen python tests/backend_check.py /tmp/musica-prueba`
3. `QT_QPA_PLATFORM=offscreen python tests/screenshots.py /tmp/musica-prueba` y revisar las capturas.

## Estado
- Probado: backend, interfaz (capturas offscreen) y que ffmpeg acepta el filtro del ecualizador.
- Sin probar: audio real con libmpv y bibliotecas de miles de canciones.
- Pendiente: reproducir al abrir donde se quedó, selector de salida de audio, atajos configurables, bandeja del sistema, reproducción sin cortes (gapless), playlists inteligentes con varias reglas, edición de etiquetas,
  vigilar carpetas, controles multimedia de KDE (MPRIS), refresco incremental en bibliotecas grandes.

## Cómo trabajar con el dueño
- Hablar en español. Es principiante en Git: dar comandos de uno en uno y explicar qué hace cada uno.
- Si pide "qué debo cambiar", indicar archivo y líneas. Si pide que lo edites, editar y resumir en 2-3 líneas qué cambió.
