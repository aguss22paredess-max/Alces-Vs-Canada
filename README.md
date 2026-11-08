# Alces vs Canadá – Video AlceKnow

Video vertical para TikTok del **Alce Profesor** explicando cómo ganar monedas fácil en *Alces vs Canadá*.

- Resultado: [`output/alceknow_monedas.mp4`](output/alceknow_monedas.mp4)
- 1080×1920 (9:16), 30 fps, H.264 + AAC, ~53 s
- Gancho en el primer frame: "¿CÓMO GANAR MONEDAS FÁCIL? en ALCES VS CANADÁ"
- Texto grande y centrado dentro de la zona segura de TikTok

## Videos

| Video | Script | Duración |
|---|---|---|
| ¿Cómo ganar monedas fácil? | `generate_video.py` | ~53 s |
| ¿Es más fácil ganar como Alce o como Soldado? | `video_alces_vs_soldados.py` | ~35 s |
| Ranking de TODAS las clases de Soldado | `video_ranking_soldados.py` | ~57,5 s |
| Ranking de TODAS las skins de Alce | `video_ranking_skins.py` | ~94 s |
| ¡Alces Vs Canadá tiene Discord! | `video_discord.py` | ~40 s |

El ranking agrega barra de nota animada, íconos de equipo dibujados, tabla final,
música de fondo sintetizada, whoosh en transiciones, ding en cada nota y redoble antes de Pyro.
`python video_ranking_soldados.py --muestras` guarda fotogramas de revisión en `output/muestras_ranking/`.

Para un video nuevo, copia `video_alces_vs_soldados.py` y cambia `SCRIPT`, el gancho y el cierre.
Tipos de tarjeta: `intro` (gancho), `play` (ícono + título + textos), `versus` (dos columnas con VS) y `outro`.

## Generarlo de nuevo

```bash
pip install -r requirements.txt   # también necesita ffmpeg instalado
python generate_video.py              # video de monedas
python video_alces_vs_soldados.py     # video alces vs soldados
```

La voz se genera offline con [Piper](https://github.com/rhasspy/piper) (voz masculina es_MX "ald",
un poco más rápida: `LENGTH_SCALE = 0.85`). El modelo se descarga solo la primera vez en `voices/`.
El guion está en la lista `SCRIPT` de `generate_video.py`.

`python generate_video.py --preview 1 10 30` guarda capturas en `build/` sin renderizar el video.

## Assets
- `assets/alce_profesor_sheet.png` – hoja de modelo del alce (poses y bocas para el lip-sync)
- `assets/iconos_jugadas.png` – íconos de jugadas (??, ?, 👍, !!, corona, libro)

### Ranking de skins
- Voz offline Piper `es_MX-claude-high` (la que mejor reconoció Whisper entre las es_MX disponibles;
  edge-tts no es accesible desde este entorno). El diccionario `FONETICA` corrige solo para el TTS
  cómo suenan AlceCoins, GOLDMOOSE, Aguz, studs, Halloween, etc.
- Subtítulos sincronizados frase por frase, con palabras clave en amarillo (`*así*` en el guion).
- Cada tarjeta dura su narración + 0,5 s.
- `python video_ranking_skins.py --muestras` genera 5 fotogramas y 10 s de voz en `output/muestras_skins/`.

### Discord
- Mismo motor y voz que el ranking de skins; acentos en azul Discord (#5865F2) + amarillo.
- Ícono genérico de burbujas de chat (no el logo oficial) y emojis con Noto Color Emoji.
- `python video_discord.py --muestras` genera 4 fotogramas y 10 s de audio en `output/muestras_discord/`.
