import argparse
import json
import sys
from pathlib import Path

from . import core
from .server import servir

AJUDA = """ARA 638 Transcritor Automático — transcrições pesquisáveis, com capítulos.

Uso: ara638 <comando> [opções]

Comandos:
  demo                            demonstração offline (simulação local rotulada)
  analisar ARQ.srt|.vtt|.json [--termo T]   estatísticas, capítulos e segmentos
  buscar TERMO ARQUIVO            trechos com tempo e contexto vizinho
  capitulos ARQUIVO [--silencio S]          capítulos por pausa/marcador
  exportar ARQUIVO --formato srt|vtt|txt|md [--saida F]
  grafico [ARQUIVO]               gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]               interface web em 127.0.0.1:6380
  --version / --help

Honesto: NÃO faz reconhecimento de voz nem decodifica áudio/vídeo.
A entrada é a legenda/transcrição (SRT/VTT/JSON) que você já tem.
Tudo local e offline; nada sai da máquina.
"""


def _ler(caminho):
    p = Path(caminho)
    return p.read_text(encoding="utf-8", errors="replace"), p.name


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "version"):
        print(f"ara638 {core.VERSAO}")
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara638 {comando}")
    try:
        if comando == "demo":
            print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
        elif comando == "analisar":
            p.add_argument("arquivo")
            p.add_argument("--termo")
            p.add_argument("--silencio", type=float, default=8.0)
            a = p.parse_args(resto)
            conteudo, nome = _ler(a.arquivo)
            print(json.dumps(core.analisar(conteudo, nome=nome, termo=a.termo,
                                           silencio_min=a.silencio),
                             ensure_ascii=False, indent=2))
        elif comando == "buscar":
            p.add_argument("termo")
            p.add_argument("arquivo")
            p.add_argument("--contexto", type=int, default=1)
            a = p.parse_args(resto)
            conteudo, nome = _ler(a.arquivo)
            _, segmentos = core.parse(conteudo, nome=nome)
            achados = core.buscar(segmentos, a.termo, a.contexto)
            for achado in achados:
                quem = f"{achado['falante']}: " if achado["falante"] else ""
                print(f"[{achado['tempo']}] {quem}{achado['trecho']}")
            print(f"{len(achados)} trecho(s) com {a.termo!r}")
        elif comando == "capitulos":
            p.add_argument("arquivo")
            p.add_argument("--silencio", type=float, default=8.0)
            a = p.parse_args(resto)
            conteudo, nome = _ler(a.arquivo)
            _, segmentos = core.parse(conteudo, nome=nome)
            print(json.dumps(core.capitulos(segmentos, a.silencio),
                             ensure_ascii=False, indent=2))
        elif comando == "exportar":
            p.add_argument("arquivo")
            p.add_argument("--formato", default="txt",
                           choices=["srt", "vtt", "txt", "md"])
            p.add_argument("--saida")
            a = p.parse_args(resto)
            conteudo, nome = _ler(a.arquivo)
            _, segmentos = core.parse(conteudo, nome=nome)
            texto = core.exportar(segmentos, a.formato)
            if a.saida:
                Path(a.saida).write_text(texto, encoding="utf-8", newline="")
                print(f"{len(segmentos)} segmentos exportados em {a.saida}")
            else:
                sys.stdout.write(texto)
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            destino = Path(a.arquivo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(core.grafico_svg(), encoding="utf-8")
            print(f"gráfico em {destino}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=6380)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
            return 2
    except (core.ErroTranscricao, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0
