#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Cena: máquina de estenografia de baquelite com teclas de acorde e a fita
de papel pautada saindo pelo topo, linhas da demo sendo impressas
(elemento animado do GIF). Dados reais da demo do agente.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from transcritor_automatico import core  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
L, A = 820, 460


def fonte(tamanho, negrito=False, mono=False):
    if mono:
        nomes = ["DejaVuSansMono-Bold.ttf" if negrito else "DejaVuSansMono.ttf"]
    else:
        nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf"]
    for nome in nomes:
        caminho = "/usr/share/fonts/truetype/dejavu/" + nome
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(linhas_visiveis, passo=5):
    d = core.demo()
    img = Image.new("RGB", (L, A), (36, 30, 23))
    dr = ImageDraw.Draw(img)
    dr.ellipse([-160, -260, 980, 180], fill=(64, 54, 42))  # luz de bancada
    # fita de papel pautada saindo da máquina (lado direito)
    fx, fw = 486, 304
    dr.rectangle([fx, 26, fx + fw, 330], fill=(253, 248, 234))
    for y in range(58, 330, 30):
        dr.line([(fx + 8, y), (fx + fw - 8, y)], fill=(216, 201, 163), width=1)
    for y in range(40, 330, 28):  # furos laterais da fita
        for x in (fx + 12, fx + fw - 12):
            dr.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(36, 30, 23))
    dr.text((fx + 30, 34), "FITA DA SESSÃO", font=fonte(15, True),
            fill=(138, 90, 43))
    caps = {c["inicio"]: c for c in d["capitulos"]}
    y = 66
    for seg in d["segmentos"][:linhas_visiveis]:
        if seg["inicio"] in caps and seg["inicio"] != d["segmentos"][0]["inicio"]:
            dr.text((fx + 30, y), f">> cap. {caps[seg['inicio']]['numero']}: "
                    f"{caps[seg['inicio']]['titulo']}", font=fonte(13, True),
                    fill=(160, 61, 45))
            y += 24
        texto = f"[{seg['tempo']}] {seg['falante']}: {seg['texto']}"
        # quebra simples em 2 linhas de ~38 caracteres
        palavras, linhas, atual = texto.split(), [], ""
        for p in palavras:
            if len(atual) + len(p) + 1 > 33:
                linhas.append(atual)
                atual = p
            else:
                atual = (atual + " " + p).strip()
        linhas.append(atual)
        for linha in linhas[:2]:
            dr.text((fx + 30, y), linha, font=fonte(11.5, mono=True),
                    fill=(51, 48, 42))
            y += 19
        y += 7
        if y > 310:
            break
    # corpo da máquina de estenografia
    dr.rounded_rectangle([36, 196, 452, 408], 20, fill=(42, 37, 30),
                         outline=(107, 98, 80), width=3)
    dr.rounded_rectangle([120, 212, 368, 240], 6, fill=(43, 38, 32),
                         outline=(138, 122, 85), width=2)
    dr.text((244, 219), "ESTENÓGRAFO · ARA 638", font=fonte(14, True),
            fill=(217, 196, 143), anchor="ma")
    # rolo de papel
    dr.rounded_rectangle([56, 252, 432, 276], 12, fill=(253, 248, 234),
                         outline=(138, 122, 85), width=2)
    for x in range(90, 430, 34):
        dr.line([(x, 254), (x, 274)], fill=(216, 201, 163), width=2)
    # teclas de acorde
    cima, baixo = "STPH*FPLTD", "AOEUFR"
    for i, letra in enumerate(cima):
        x = 56 + i * 38
        acesa = i == (passo * 3) % len(cima)
        dr.rounded_rectangle([x, 292, x + 32, 330], 7,
                             fill=(242, 207, 107) if acesa else (239, 230, 208),
                             outline=(138, 122, 85), width=2)
        dr.text((x + 16, 300), letra, font=fonte(17, True, mono=True),
                fill=(51, 48, 42), anchor="ma")
    for i, letra in enumerate(baixo):
        x = 112 + i * 46
        dr.rounded_rectangle([x, 342, x + 38, 380], 7, fill=(207, 194, 162),
                             outline=(138, 122, 85), width=2)
        dr.text((x + 19, 350), letra, font=fonte(17, True, mono=True),
                fill=(51, 48, 42), anchor="ma")
    # título e placar
    dr.text((36, 30), "ARA 638 — Transcritor Automático",
            font=fonte(21, True), fill=(239, 230, 208))
    est = d["estatisticas"]
    dr.text((36, 72), f"{est['segmentos']} segmentos · {est['palavras']} palavras · "
            f"{len(d['capitulos'])} capítulos", font=fonte(17),
            fill=(201, 185, 149))
    dr.text((36, 98), "busca “orçamento”: 4 trechos",
            font=fonte(17), fill=(201, 185, 149))
    dr.text((36, 124), "organiza SRT/VTT/JSON — sem reconhecimento de voz",
            font=fonte(15), fill=(165, 148, 111))
    dr.text((36, 424), "simulação local · 127.0.0.1:6380 · nada sai da máquina",
            font=fonte(15), fill=(201, 185, 149))
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(6).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(1 + i // 2, i) for i in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=150, loop=0)
    print("print.png e demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
