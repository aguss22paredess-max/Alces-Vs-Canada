#!/usr/bin/env python3
"""
AlceKnow - "¡Alces Vs Canadá tiene Discord!"

Reutiliza el motor de video_ranking_skins.py (misma voz, subtitulos,
musica con ducking, fondo, alce y tipografia) con acentos color Discord.

    python video_discord.py            -> output/alceknow_discord.mp4
    python video_discord.py --muestras -> output/muestras_discord/ (4 PNG + 10 s de audio)
"""
from __future__ import annotations

import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import generate_video as g
import video_ranking_soldados as rs
import video_ranking_skins as vs
from generate_video import (FONT_BLACK, FONT_BOLD, INK, WHITE, YELLOW, W, H,
                            FPS, drop_shadow, ease_out, ease_out_back, font,
                            paste_center)
from video_ranking_soldados import SR, pill, text
from video_ranking_skins import CARD, TEXT_W, Seg, narrate, tight

OUTPUT = os.path.join(g.ROOT, "output", "alceknow_discord.mp4")
MUESTRAS = os.path.join(g.ROOT, "output", "muestras_discord")

BLURPLE = (88, 101, 242)          # #5865F2
BLURPLE_D = (60, 70, 190)
GOLD = rs.GOLD
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# Solo para el TTS (verificado con Whisper)
vs.FONETICA.update({
    "Aguz": "A gús",          # con "Agús" la g se suaviza y suena "Abus"
    "badge": "bádye",
})

# --- guion (narracion acortada para entrar en 30-40 s) ----------------------
HOOK = ("¿Una duda del juego a las *tres de la mañana*? Tranquilo, *pillo*.")
INTRO = "¡Alces Vs Canadá ya tiene servidor de *Discord*!"
ITEMS = [
    dict(key="bot", emoji="🤖", pose="explicando",
         title="El Profesor Alce, ahora como *BOT*",
         voz="Ahora soy un *bot*: pregúntame qué *clase* comprar, qué *skin* "
             "vale la pena o cómo ganar *monedas*."),
    dict(key="codigos", emoji="🎁", pose="senalando",
         title="Códigos *antes que nadie*",
         voz="Los *códigos nuevos* salen primero en el Discord. Como "
             "*GOLDMOOSE*: el *Alce Dorado* gratis."),
    dict(key="novedades", emoji="📢", pose="normal_parado",
         title="Novedades y *adelantos*",
         voz="Ahí te enteras primero de nuevas *skins*, *clases* y *eventos*. "
             "Que no te pase lo de la *Calabaza*…"),
    dict(key="creador", emoji="👑", pose="senalando",
         title="Juega con el *creador*",
         voz="Ahí se avisa cuándo juega *Aguz*, el *creador*. Juega con él y "
             "te llevas el *badge secreto*."),
]
CTA = "El link está en el *comentario fijado*. Te espero, *pillo*."
OUTRO = "¿Qué es lo primero que me *preguntarías*? *¡Comenta!*"


# ---------------------------------------------------------------------------
# Graficos
# ---------------------------------------------------------------------------

def emoji(ch, size):
    f = ImageFont.truetype(EMOJI_FONT, 109)
    im = Image.new("RGBA", (180, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    k = size / max(im.size)
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))),
                     Image.LANCZOS)


def hstack(parts, gap=14, valign="center"):
    w = sum(p.width for p in parts) + gap * (len(parts) - 1)
    h = max(p.height for p in parts)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for p in parts:
        out.alpha_composite(p, (x, (h - p.height) // 2))
        x += p.width + gap
    return out


def chat_icon(size):
    """Icono generico de chat: dos burbujas de dialogo (no es el logo)."""
    S = 400
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # burbuja de atras (amarilla)
    d.rounded_rectangle((150, 40, 380, 210), 50, fill=YELLOW, outline=INK,
                        width=12)
    d.polygon([(320, 200), (360, 260), (290, 205)], fill=YELLOW)
    d.line([(320, 205), (360, 260), (285, 207)], fill=INK, width=12)
    # burbuja principal (azul Discord)
    d.rounded_rectangle((20, 110, 300, 320), 60, fill=BLURPLE, outline=INK,
                        width=12)
    d.polygon([(70, 305), (40, 380), (130, 312)], fill=BLURPLE)
    d.line([(70, 312), (40, 380), (135, 316)], fill=INK, width=12)
    for k in range(3):
        cx = 95 + k * 65
        d.ellipse((cx - 20, 195, cx + 20, 235), fill=WHITE)
    return im.resize((size, size), Image.LANCZOS)


def emoji_badge(ch, size=150):
    S = 300
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, S - 7, S - 7), fill=BLURPLE, outline=INK, width=10)
    d.ellipse((24, 24, S - 25, S - 25), outline=(140, 150, 255), width=6)
    e = emoji(ch, 170)
    im.alpha_composite(e, ((S - e.width) // 2, (S - e.height) // 2))
    return im.resize((size, size), Image.LANCZOS)


def clock(size, t):
    S = 400
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for sx in (-1, 1):                       # campanitas
        d.ellipse((200 + sx * 120 - 50, 20, 200 + sx * 120 + 50, 110),
                  fill=(220, 60, 60), outline=INK, width=10)
    d.ellipse((30, 50, 370, 390), fill=WHITE, outline=INK, width=16)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        r0 = 140 if k % 3 else 120
        d.line((200 + r0 * math.sin(a), 220 - r0 * math.cos(a),
                200 + 155 * math.sin(a), 220 - 155 * math.cos(a)),
               fill=INK, width=8 if k % 3 == 0 else 5)
    d.line((200, 220, 200, 120), fill=INK, width=16)            # 12
    d.line((200, 220, 280, 220), fill=INK, width=20)            # 3
    a = t * 2 * math.pi / 2.0                                   # segundero
    d.line((200, 220, 200 + 130 * math.sin(a), 220 - 130 * math.cos(a)),
           fill=(220, 50, 50), width=6)
    d.ellipse((186, 206, 214, 234), fill=INK)
    return im.resize((size, size), Image.LANCZOS)


def down_arrow(size):
    S = 400
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(140, 20), (260, 20), (260, 200), (360, 200), (200, 380),
           (40, 200), (140, 200)]
    d.polygon(pts, fill=YELLOW, outline=INK, width=14)
    d.line([(160, 40), (160, 210)], fill=(255, 240, 160), width=10)
    return im.resize((size, size), Image.LANCZOS)


def secret_badge(size, t):
    S = 400
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rays = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for k in range(12):
        a = k / 12 * 2 * math.pi + t * 0.8
        rd.polygon([(200, 200), (200 + 200 * math.cos(a - .09),
                                 200 + 200 * math.sin(a - .09)),
                    (200 + 200 * math.cos(a + .09),
                     200 + 200 * math.sin(a + .09))],
                   fill=GOLD + (90,))
    im.alpha_composite(rays.filter(ImageFilter.GaussianBlur(3)))
    hexa = [(200 + 150 * math.cos(math.pi / 6 + k * math.pi / 3),
             200 + 150 * math.sin(math.pi / 6 + k * math.pi / 3))
            for k in range(6)]
    d.polygon(hexa, fill=BLURPLE, outline=INK, width=14)
    inner = [(200 + 118 * math.cos(math.pi / 6 + k * math.pi / 3),
              200 + 118 * math.sin(math.pi / 6 + k * math.pi / 3))
             for k in range(6)]
    d.polygon(inner, outline=GOLD, width=10)
    d.text((200, 208), "?", font=font(FONT_BLACK, 170), fill=YELLOW,
           anchor="mm", stroke_width=12, stroke_fill=INK)
    # brillo que cruza
    sh = (t * 0.7) % 1.6 - 0.3
    gl = Image.new("L", (S, S), 0)
    ImageDraw.Draw(gl).polygon([(sh * S - 40, 0), (sh * S + 10, 0),
                                (sh * S - 140, S), (sh * S - 190, S)],
                               fill=150)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).polygon(hexa, fill=255)
    gl = Image.composite(gl, Image.new("L", (S, S), 0), mask)
    white = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    white.putalpha(gl)
    im.alpha_composite(white)
    return im.resize((size, size), Image.LANCZOS)


def tear_pumpkin(size):
    b = vs.skin_badge("calabaza", BLURPLE, 300)
    d = ImageDraw.Draw(b)
    # lagrima bajo el ojo derecho
    d.polygon([(170, 168), (158, 196), (182, 196)], fill=(90, 190, 255))
    d.ellipse((156, 182, 184, 210), fill=(90, 190, 255), outline=INK,
              width=3)
    return b.resize((size, size), Image.LANCZOS)


def bubble(content, fill, pad=(28, 18), tail="left"):
    w, h = content.width + pad[0] * 2, content.height + pad[1] * 2
    im = Image.new("RGBA", (w + 30, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox = 30 if tail == "left" else 0
    d.rounded_rectangle((ox, 0, ox + w - 1, h - 1), 30, fill=fill,
                        outline=INK, width=5)
    if tail == "left":
        d.polygon([(ox + 4, h - 34), (0, h + 14), (ox + 46, h - 4)],
                  fill=fill, outline=INK)
    else:
        d.polygon([(w - 4, h - 34), (w + 26, h + 14), (w - 46, h - 4)],
                  fill=fill, outline=INK)
    im.alpha_composite(content, (ox + pad[0], pad[1]))
    return im


def moose_avatar(size):
    sheet = Image.open(g.SHEET).convert("RGB")
    head = g.remove_bg(g.cell(sheet, 0, 0).crop((60, 10, 300, 210)))
    S = 260
    av = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(av)
    d.ellipse((4, 4, S - 5, S - 5), fill=(240, 235, 225), outline=BLURPLE,
              width=12)
    hd = head.resize((int(head.width * 1.0), int(head.height * 1.0)))
    hd = hd.resize((230, int(230 * hd.height / hd.width)), Image.LANCZOS)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer.alpha_composite(hd, ((S - hd.width) // 2, 30))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((10, 10, S - 11, S - 11), fill=255)
    clip = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    clip.paste(layer, (0, 0), Image.composite(layer.getchannel("A"),
                                              Image.new("L", (S, S), 0), mask))
    av.alpha_composite(clip)
    return av.resize((size, size), Image.LANCZOS)


# ---------------------------------------------------------------------------
# Linea de tiempo y audio
# ---------------------------------------------------------------------------

def build_timeline():
    segs = [Seg("hook", HOOK, "normal_parado", lead=0.0),
            Seg("intro", INTRO, "senalando", lead=0.1)]
    for it in ITEMS:
        s = Seg("item", it["voz"], it["pose"], lead=0.1)
        s.events = dict(it)
        segs.append(s)
    segs.append(Seg("cta", CTA, "explicando", lead=0.1))
    segs.append(Seg("outro", OUTRO, "senalando", lead=0.1))
    for s in segs:
        s.narr = narrate(s.voz)
        vl = len(s.narr.audio) / SR
        tail = {"hook": 0.2, "outro": 0.45}.get(s.kind, 0.3)
        s.dur = s.lead + vl + tail
        if s.kind == "hook":
            s.dur = max(3.0, s.dur)
    t = 0.0
    for s in segs:
        s.start = t
        t += s.dur
    return segs, t


def pop_sfx():
    n = int(SR * 0.12)
    tt = np.arange(n) / SR
    f = 500 + 900 * tt / tt[-1]
    return (0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) *
            np.exp(-tt * 25)).astype(np.float32)


def build_audio(segs, total):
    n = int(SR * (total + 2))
    voz = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)

    def put(buf, sig, t, gain=1.0):
        i = int(t * SR)
        if i >= len(buf):
            return
        sig = sig[:len(buf) - i]
        buf[i:i + len(sig)] += gain * sig

    for k, s in enumerate(segs):
        put(voz, s.narr.audio, s.start + s.lead)
        if k > 0:
            put(fx, rs.whoosh(), max(0, s.start - 0.18), 0.35)
        if s.kind == "intro":
            put(fx, rs.ding(), s.start + 0.1, 0.6)
            put(fx, g.sfx("sparkle", SR).astype(np.float32), s.start + 0.35,
                0.6)
        if s.kind == "item":
            put(fx, rs.ding(), s.start + 0.3, 0.45)
            if s.events["key"] == "bot":
                put(fx, pop_sfx(), s.start + 1.2, 0.5)
                put(fx, pop_sfx(), s.start + 2.6, 0.5)
        if s.kind == "cta":
            put(fx, pop_sfx(), s.start + 0.4, 0.5)

    music = rs.make_music(total)[:n]
    music = np.pad(music, (0, max(0, n - len(music))))
    env = np.abs(voz)
    win = int(SR * 0.2)
    env = np.convolve(env, np.ones(win) / win, mode="same")
    duck = 1.0 - 0.7 * np.clip(env / (env.max() * 0.25 + 1e-6), 0, 1)
    mix = voz + fx + music * 0.5 * duck
    mix = mix[:int(SR * total)]
    fade = int(SR * 0.25)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix /= max(1.0, float(np.abs(mix).max()) / 0.95)
    path = os.path.join(g.BUILD, "discord_audio.wav")
    vs.write_wav(path, mix)
    nf = int(total * FPS) + 1
    hop = SR / FPS
    lip = np.array([np.sqrt(np.mean(voz[int(f * hop):int(f * hop + hop)] ** 2)
                            + 1e-12) for f in range(nf)])
    lip /= lip.max()
    return path, lip, mix


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

class Renderer(vs.Renderer):
    def __init__(self, segs, total, lip):
        super().__init__(segs, total, lip)
        self.chat = chat_icon(300)
        self.hook_txt = drop_shadow(text(
            "¿Tienes una duda del juego… a las *3 de la mañana?*", 84,
            TEXT_W, stroke=10))
        self.intro_txt = drop_shadow(text(
            "¡Alces Vs Canadá ya tiene *DISCORD!*", 92, TEXT_W, stroke=10))
        self.cta_txt = drop_shadow(hstack([
            text("Link en el *comentario fijado*", 76, TEXT_W - 120,
                 stroke=9), emoji("📌", 90)], gap=10))
        self.outro = drop_shadow(text(
            "¿Qué le preguntarías al *Profesor?* *¡COMENTA!*", 84, TEXT_W,
            stroke=10))
        self.arrow = down_arrow(300)
        self.items = [x for x in segs if x.kind == "item"]
        self.headers = {}
        for s in self.items:
            ev = s.events
            title = text(ev["title"], 60, TEXT_W - 40, stroke=8)
            self.headers[id(s)] = (emoji_badge(ev["emoji"], 150),
                                   drop_shadow(title))
        # tarjeta 1: chat de ejemplo
        self.av = moose_avatar(110)
        self.user_av = self._user_avatar(80)
        q = text("¿qué clase compro?", 52, 600, color=INK, stroke=0,
                 fp=FONT_BOLD)
        self.q_bubble = bubble(q, (235, 236, 245), tail="right")
        ans = hstack([text("Pyro sin pensarlo: *9,6/10*", 50, 640,
                           stroke=5), emoji("🔥", 56)], gap=8)
        name = hstack([text("Profesor Alce", 34, 400, color=(200, 205, 255),
                            stroke=0, fp=FONT_BOLD),
                       pill("BOT", BLURPLE, fg=WHITE, size=22, pad=(10, 3))],
                      gap=10)
        ans_block = Image.new("RGBA", (max(ans.width, name.width),
                                       ans.height + name.height + 4),
                              (0, 0, 0, 0))
        ans_block.alpha_composite(name, (0, 0))
        ans_block.alpha_composite(ans, (0, name.height + 4))
        self.a_bubble = bubble(ans_block, (54, 57, 80), tail="left")
        self.typing = [bubble(self._dots(k), (54, 57, 80), tail="left")
                       for k in range(3)]
        # tarjeta 2
        self.code = vs.code_box("GOLDMOOSE")
        self.dorado = hstack([vs.skin_badge("dorado", GOLD, 120),
                              text("= *Alce Dorado* gratis", 54, 560,
                                   stroke=7)], gap=18)
        # tarjeta 3
        self.chips = [pill(t, BLURPLE, fg=WHITE, size=40, pad=(20, 9))
                      for t in ("Nuevas skins", "Clases", "Eventos")]
        self.pumpkin = tear_pumpkin(170)
        # tarjeta 4
        self.badge_lbl = text("Badge *secreto*", 58, 600, stroke=8)
        self.aguz = text("Se avisa cuándo juega *Aguz*", 44, TEXT_W - 40,
                         stroke=6)

    def _dots(self, k):
        im = Image.new("RGBA", (120, 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for j in range(3):
            r = 11 if j == k else 8
            cx = 20 + j * 40
            d.ellipse((cx - r, 20 - r, cx + r, 20 + r),
                      fill=WHITE if j == k else (160, 165, 200))
        return im

    def _user_avatar(self, size):
        S = 200
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((4, 4, S - 5, S - 5), fill=(250, 170, 60), outline=INK,
                  width=8)
        d.ellipse((70, 40, 130, 100), fill=WHITE)
        d.pieslice((40, 105, 160, 225), 180, 360, fill=WHITE)
        return im.resize((size, size), Image.LANCZOS)

    # -- moose: guiño, encogerse de hombros, lagrima -----------------------
    def _draw_moose(self, img, f, s, t, lt):
        closed, opened = self.poses[s.pose]
        talk = self.mouth[min(f, len(self.mouth) - 1)]
        sp = opened if talk else closed
        lvl = self.lip[min(f, len(self.lip) - 1)]
        bob = math.sin(t * 2 * math.pi * 0.9) * 5 - 6 * lvl
        key = s.events.get("key") if s.kind == "item" else s.kind
        if key == "novedades" and lt > s.dur - 2.6:
            k = lt - (s.dur - 2.6)
            bob -= abs(math.sin(k * math.pi * 2.4)) * 22 * (k < 1.3)
        if s.kind == "intro" and lt < 0.9:
            bob -= abs(math.sin(lt * math.pi * 3)) * 26
        sx = 1.0 + 0.012 * math.sin(t * 2 * math.pi * 0.45) + 0.012 * lvl
        sp = sp.resize((int(sp.width * sx), int(sp.height * sx)),
                       Image.BILINEAR)
        x = (W - sp.width) // 2
        y = int(vs.MOOSE_BOTTOM - sp.height + bob)
        img.alpha_composite(sp, (x, y))
        k = vs.MOOSE_SCALE * sx
        d = ImageDraw.Draw(img)
        if s.kind == "hook":
            # reloj que suena, luego guiño
            a = ease_out_back(lt / 0.35)
            wob = math.sin(lt * 40) * 6 if lt < s.dur - 1.0 else 0
            paste_center(img, clock(200, lt), x + sp.width - 20,
                         y + 120 * k, scale=max(a, 0.01), angle=wob)
            if lt > s.dur - 1.1:
                ex, ey = x + 195 * k, y + 123 * k
                r = 12 * k
                d.ellipse((ex - r, ey - r, ex + r, ey + r), fill=(140, 95, 60))
                d.arc((ex - r, ey - r * 0.6, ex + r, ey + r * 0.9), 200, 340,
                      fill=INK, width=5)
                paste_center(img, emoji("✨", 60), ex + 70, ey - 50,
                             scale=ease_out_back((lt - s.dur + 1.1) / 0.3))
        if key == "novedades" and lt > s.dur - 2.6:
            a = ease_out((lt - (s.dur - 2.6)) / 0.3)
            col = (255, 255, 255, int(220 * a))
            for side in (-1, 1):
                cx = W / 2 + side * 115
                cy = y + 300 * k
                for j in range(3):
                    o = j * 15
                    d.arc((cx - 28 - o, cy - 56 - o, cx + 28 + o, cy + o),
                          200 if side < 0 else 270, 270 if side < 0 else 340,
                          fill=col, width=6)
            # lagrima
            tx, ty = x + 196 * k, y + (140 + (lt * 40) % 30) * k
            d.polygon([(tx, ty - 14), (tx - 9, ty + 4), (tx + 9, ty + 4)],
                      fill=(90, 190, 255, int(255 * a)))
            d.ellipse((tx - 9, ty - 4, tx + 9, ty + 13),
                      fill=(90, 190, 255, int(255 * a)))

    def _draw_dots(self, img, s):
        if s.kind != "item":
            return
        cur = self.items.index(s)
        d = ImageDraw.Draw(img)
        for k in range(len(self.items)):
            cx = W / 2 + (k - 1.5) * 40
            r = 12 if k == cur else 9
            d.ellipse((cx - r, vs.DOTS_Y - r, cx + r, vs.DOTS_Y + r),
                      fill=BLURPLE if k <= cur else (95, 90, 130),
                      outline=INK, width=3)

    # -- segmentos ---------------------------------------------------------
    def _draw_hook(self, img, s, t, lt):
        pulse = 1 + 0.03 * math.sin(t * 2 * math.pi * 1.6)
        paste_center(img, self.hook_txt, W / 2, 520, scale=pulse)
        a = ease_out_back((lt - 0.2) / 0.4)
        paste_center(img, emoji("🌙", 120), W / 2, 830 + math.sin(t * 2) * 8,
                     scale=max(a, 0.01))

    def _draw_intro(self, img, s, t, lt):
        self._confetti(img, lt)          # detras del texto
        glow = Image.new("RGBA", (520, 520), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((60, 60, 460, 460), fill=BLURPLE + (150,))
        glow = glow.filter(ImageFilter.GaussianBlur(50))
        a = ease_out_back(lt / 0.4)
        paste_center(img, glow, W / 2, 470, scale=max(a, 0.01))
        paste_center(img, self.chat, W / 2, 470,
                     scale=max(a, 0.01) * (1 + 0.04 * math.sin(t * 6)))
        b = ease_out_back((lt - 0.15) / 0.4)
        paste_center(img, self.intro_txt, W / 2, 800, scale=max(b, 0.01))

    def _card(self, img, lt):
        x0, y0, x1, y1 = CARD
        ap = ease_out(lt / 0.25)
        card = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        d = ImageDraw.Draw(card)
        d.rounded_rectangle((0, 0, card.width - 1, card.height - 1), 48,
                            fill=(14, 12, 32, 190), outline=BLURPLE + (255,),
                            width=10)
        d.rounded_rectangle((14, 14, card.width - 15, card.height - 15), 38,
                            outline=YELLOW + (90,), width=3)
        paste_center(img, card, W / 2, (y0 + y1) / 2 + (1 - ap) * 40,
                     alpha=ap)

    def _draw_item(self, img, s, t, lt):
        self._card(img, lt)
        x0, y0, x1, y1 = CARD
        n = self.items.index(s) + 1
        tag = pill(f"{n} / 4", BLURPLE, fg=WHITE, size=40, pad=(28, 8))
        paste_center(img, tag, W / 2, y0, scale=max(ease_out_back(lt / .35),
                                                    .01))
        badge, title = self.headers[id(s)]
        a = ease_out_back((lt - 0.05) / 0.4)
        paste_center(img, drop_shadow(badge, blur=10), W / 2, y0 + 130,
                     scale=max(a, 0.01) * (1 + 0.03 * math.sin(t * 4)))
        b = ease_out_back((lt - 0.15) / 0.4)
        paste_center(img, title, W / 2, y0 + 120 + 75 + title.height / 2 - 42,
                     scale=max(b, 0.01))
        top = y0 + 200 + title.height - 84 + 20
        getattr(self, "_content_" + s.events["key"])(img, s, t, lt, top, y1)

    def _content_bot(self, img, s, t, lt, top, bottom):
        x0, _, x1, _ = CARD
        # pregunta del usuario (derecha)
        a = ease_out_back((lt - 1.0) / 0.35)
        if a > 0:
            qy = top + 60
            paste_center(img, self.q_bubble, x1 - 60 - 80 - self.q_bubble.width
                         / 2, qy, scale=max(a, .01))
            paste_center(img, self.user_av, x1 - 70, qy + 10,
                         scale=max(a, .01))
        # bot escribiendo... y responde (izquierda)
        ay = top + 220
        if lt > 1.6:
            paste_center(img, self.av, x0 + 80, ay + 20,
                         scale=max(ease_out_back((lt - 1.6) / .3), .01))
        if 1.6 < lt < 2.6:
            bub = self.typing[int(lt * 6) % 3]
            paste_center(img, bub, x0 + 140 + bub.width / 2, ay)
        elif lt >= 2.6:
            a = ease_out_back((lt - 2.6) / 0.35)
            k = min(1.0, (x1 - 30 - (x0 + 140)) / self.a_bubble.width)
            paste_center(img, self.a_bubble, x0 + 140 + self.a_bubble.width
                         * k / 2, ay, scale=max(a, .01) * k)

    def _content_codigos(self, img, s, t, lt, top, bottom):
        a = ease_out_back((lt - 1.2) / 0.4)
        if a > 0:
            sh = 1 + 0.03 * math.sin(lt * 7)
            paste_center(img, self.code, W / 2, top + 85, scale=max(a, .01)
                         * sh * 0.92)
        a = ease_out((lt - 2.4) / 0.35)
        if a > 0:
            paste_center(img, self.dorado, W / 2, top + 240 + (1 - a) * 20,
                         alpha=a)

    def _content_novedades(self, img, s, t, lt, top, bottom):
        n = len(self.chips)
        w = sum(c.width for c in self.chips) + 16 * (n - 1)
        x = W / 2 - w / 2
        for k, c in enumerate(self.chips):
            a = ease_out_back((lt - 1.0 - k * 0.35) / 0.35)
            if a > 0:
                paste_center(img, c, x + c.width / 2, top + 70,
                             scale=max(a, .01))
            x += c.width + 16
        a = ease_out_back((lt - (s.dur - 2.6)) / 0.4)
        if a > 0:
            paste_center(img, self.pumpkin, W / 2, top + 260,
                         scale=max(a, .01), angle=math.sin(lt * 3) * 4)

    def _content_creador(self, img, s, t, lt, top, bottom):
        a = ease_out((lt - 0.8) / 0.35)
        if a > 0:
            paste_center(img, self.aguz, W / 2, top + 30, alpha=a)
        a = ease_out_back((lt - (s.dur - 3.0)) / 0.45)
        if a > 0:
            paste_center(img, secret_badge(220, t), W / 2, top + 190,
                         scale=max(a, .01))
            paste_center(img, self.badge_lbl, W / 2, top + 330,
                         scale=max(a, .01))

    def _draw_cta(self, img, s, t, lt):
        a = ease_out_back(lt / 0.4)
        paste_center(img, self.cta_txt, W / 2, 470, scale=max(a, 0.01))
        bounce = abs(math.sin(lt * math.pi * 2.2)) * 50
        b = ease_out_back((lt - 0.2) / 0.4)
        paste_center(img, self.arrow, W / 2, 780 + bounce,
                     scale=max(b, 0.01))

    def _draw_outro(self, img, s, t, lt):
        pop = ease_out_back(lt / 0.4)
        paste_center(img, drop_shadow(self.icons["interrobang"]), W / 2, 440,
                     scale=1.9 * max(pop, 0.01) *
                     (1 + 0.05 * math.sin(t * 2 * math.pi * 1.4)))
        paste_center(img, self.outro, W / 2, 740, scale=max(pop, 0.01))


# ---------------------------------------------------------------------------

def main(argv):
    os.makedirs(g.BUILD, exist_ok=True)
    segs, total = build_timeline()
    print(f"Duración total: {total:.2f} s")
    for s in segs:
        print(f"  {s.kind:6s} {s.start:6.2f}s  {s.dur:5.2f}s  "
              f"{s.events.get('key', '')}")
    if not 30 <= total <= 40:
        print("AVISO: la duración está fuera de 30–40 s")
    audio, lip, mix = build_audio(segs, total)
    r = Renderer(segs, total, lip)
    if "--muestras" in argv:
        os.makedirs(MUESTRAS, exist_ok=True)
        it = {s.events["key"]: s for s in segs if s.kind == "item"}
        out = next(s for s in segs if s.kind == "outro")
        picks = {"1_gancho": segs[0].dur - 0.5,
                 "2_tarjeta_bot": it["bot"].start + it["bot"].dur - 0.6,
                 "3_tarjeta_codigos": it["codigos"].start +
                 it["codigos"].dur - 0.6,
                 "4_cierre": out.start + out.dur - 0.6}
        for x in argv[2:]:
            picks[f"extra_{x}"] = float(x)
        for name, tt in picks.items():
            r.frame(int(tt * FPS)).save(os.path.join(MUESTRAS, name + ".png"))
            print("muestra", name, round(tt, 2))
        clip = mix[:int(SR * 10)]
        wav = os.path.join(g.BUILD, "discord_10s.wav")
        vs.write_wav(wav, clip)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav,
                        "-c:a", "aac", "-b:a", "160k",
                        os.path.join(MUESTRAS, "audio_muestra_10s.m4a")],
                       check=True)
        return
    nframes = int(round(total * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", audio,
           "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
           "-shortest", "-movflags", "+faststart", OUTPUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(nframes):
        proc.stdin.write(r.frame(f).tobytes())
        if f % 300 == 0:
            print(f"  frame {f}/{nframes}")
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg falló")
    print("Listo:", OUTPUT)


if __name__ == "__main__":
    main(sys.argv)
