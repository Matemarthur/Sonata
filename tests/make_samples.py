"""Genera una biblioteca de música sintética (con etiquetas y portadas) para pruebas."""
from __future__ import annotations

import math
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ALBUMS = [
    # artista, álbum, año, género, formato, colores portada, tonos base
    ("Luna Roja", "Marea Alta", 2021, "Indie", "flac", ((255, 120, 60), (120, 30, 140)), 196),
    ("Luna Roja", "Fuego Lento", 2023, "Indie", "flac", ((230, 50, 70), (30, 10, 40)), 220),
    ("Los Cuervos", "Autopista", 2018, "Rock", "flac", ((40, 170, 200), (15, 40, 110)), 164),
    ("Delta Verde", "Selva Digital", 2022, "Electrónica", "flac", ((120, 220, 90), (20, 90, 70)), 247),
    ("Aurora Beltrán", "Cartas al Mar", 2019, "Pop", "m4a", ((255, 130, 190), (110, 60, 190)), 262),
    ("Piano de Medianoche", "Nocturnos", 2015, "Clásica", "flac", ((170, 170, 175), (60, 60, 66)), 131),
]

TITLES = [
    ["Faro", "Sal en la piel", "Ola gigante", "Resaca", "Bajamar"],
    ["Ceniza", "Brasa", "Humo azul", "Última llama"],
    ["Kilómetro cero", "Radio de madrugada", "Diésel", "Neón en la lluvia", "Frontera"],
    ["Fotosíntesis", "Pulso", "Raíces", "Canopy", "Bioluminiscencia", "Deriva"],
    ["Querido mar", "Postal", "Tinta", "Marejada", "Botella"],
    ["Nocturno I", "Nocturno II", "Nocturno III"],
]


def make_cover(path: Path, c1, c2, seed: int, size: int = 600):
    rnd = random.Random(seed)
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x * 0.35 + y * 0.65) / size
            px[x, y] = tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))
    draw = ImageDraw.Draw(img, "RGBA")
    for _ in range(7):
        r = rnd.randint(40, 170)
        cx, cy = rnd.randint(0, size), rnd.randint(0, size)
        col = tuple(rnd.randint(90, 255) for _ in range(3)) + (rnd.randint(30, 80),)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    for k in range(3):
        y = int(size * (0.55 + 0.1 * k))
        draw.rectangle((40, y, size - 40, y + 8), fill=(255, 255, 255, 70 - 15 * k))
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    img.save(path, "PNG")


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def make_track(out: Path, cover: Path, meta: dict, base: float, duration: float, fmt: str):
    f = base
    expr = (
        f"0.28*sin(2*PI*{f}*t)*(0.6+0.4*sin(2*PI*0.7*t))"
        f"+0.18*sin(2*PI*{f * 2}*t)*sin(2*PI*0.5*t)"
        f"+0.12*sin(2*PI*{f * 3.01}*t)*sin(2*PI*1.3*t)"
        f"+0.10*sin(2*PI*{f * 5.02}*t)*(0.5+0.5*sin(2*PI*2.1*t))"
        f"+0.07*sin(2*PI*{f * 0.5}*t)"
    )
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={duration}",
        "-i", str(cover),
        "-map", "0:a", "-map", "1:v",
    ]
    if fmt == "flac":
        cmd += ["-c:a", "flac", "-c:v", "mjpeg", "-disposition:v", "attached_pic"]
    else:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-c:v", "mjpeg", "-disposition:v", "attached_pic"]
    for key, value in meta.items():
        cmd += ["-metadata", f"{key}={value}"]
    cmd.append(str(out))
    run(cmd)


def main(dest: str, duration: float = 40.0):
    root = Path(dest)
    root.mkdir(parents=True, exist_ok=True)
    count = 0
    for ai, (artist, album, year, genre, fmt, colors, base) in enumerate(ALBUMS):
        folder = root / artist / album
        folder.mkdir(parents=True, exist_ok=True)
        cover = folder / "_cover_src.png"
        make_cover(cover, colors[0], colors[1], seed=ai)
        for ti, title in enumerate(TITLES[ai], 1):
            meta = {
                "title": title, "artist": artist, "album": album, "album_artist": artist,
                "genre": genre, "date": str(year), "track": f"{ti}/{len(TITLES[ai])}",
            }
            out = folder / f"{ti:02d} {title}.{fmt}"
            make_track(out, cover, meta, base * (1 + 0.06 * ti), duration + ti * 7, fmt)
            count += 1
        cover.unlink()
    # una pista suelta sin etiquetas
    loose = root / "Sueltas"
    loose.mkdir(exist_ok=True)
    run([
        "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
        "-i", "sine=frequency=330:duration=20", "-c:a", "flac", str(loose / "grabacion sin etiquetas.flac"),
    ])
    count += 1
    print(f"{count} pistas creadas en {root}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/sonata-samples")
