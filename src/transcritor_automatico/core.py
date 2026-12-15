"""ARA 638 Transcritor Automático — núcleo local e determinístico.

Honestidade de escopo: este agente NÃO faz reconhecimento de voz e não
decodifica áudio/vídeo. A entrada é a transcrição/legenda que você já tem
(SRT, VTT ou JSON com timestamps — por exemplo a legenda exportada de uma
reunião ou a saída de um transcritor que você rode por conta própria).
O que ele faz é organizar esse texto: busca por termo com contexto e tempo,
capítulos por silêncio/marcador, estatísticas de fala e exportação.
Tudo offline, só biblioteca padrão.
"""
import json
import re
import unicodedata
from collections import Counter

VERSAO = "1.0.0"
PORTA = 6380


class ErroTranscricao(ValueError):
    pass


STOPWORDS = set(
    "a o e de da do das dos em no na nos nas um uma uns umas que para com "
    "por pelo pela pelos pelas se ao aos as os é foi ser são está estão "
    "como mais muito já também quando onde isso esse essa este esta eu "
    "você ele ela nós eles elas meu minha seu sua nosso nossa ou mas "
    "então né tá pra pro sobre entre até sem sob".split())

_RE_TEMPO = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[,.](\d{1,3})")
_RE_SETA = re.compile(
    r"(\d+(?::\d{2}){1,2}[,.]\d{1,3})\s*-->\s*(\d+(?::\d{2}){1,2}[,.]\d{1,3})")
_RE_TAG = re.compile(r"<[^>]+>")
_RE_FALANTE = re.compile(r"^\s*(?:<v\s+([^>]+)>|([A-ZÀ-Ú][\wÀ-ú .'-]{0,30}):)\s*(.*)$",
                         re.DOTALL)


def parse_tempo(texto):
    """'00:01:23,456' / '01:23.4' -> segundos (float)."""
    m = _RE_TEMPO.fullmatch(texto.strip())
    if not m:
        raise ErroTranscricao(f"timestamp inválido: {texto!r}")
    h, mi, s, frac = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(s) + int(frac.ljust(3, "0")) / 1000


def fmt_tempo(segundos, virgula=False):
    segundos = max(0.0, float(segundos))
    ms = int(round((segundos - int(segundos)) * 1000))
    total = int(segundos)
    if ms == 1000:
        total, ms = total + 1, 0
    h, resto = divmod(total, 3600)
    mi, s = divmod(resto, 60)
    sep = "," if virgula else "."
    return f"{h:02d}:{mi:02d}:{s:02d}{sep}{ms:03d}"


def fmt_curto(segundos):
    total = int(round(float(segundos)))
    h, resto = divmod(total, 3600)
    mi, s = divmod(resto, 60)
    return f"{h}:{mi:02d}:{s:02d}" if h else f"{mi:02d}:{s:02d}"


def _limpar(texto):
    return re.sub(r"\s+", " ", _RE_TAG.sub("", texto)).strip()


def _segmento(inicio, fim, texto, falante=""):
    texto = _limpar(texto)
    if not falante:
        m = _RE_FALANTE.match(texto)
        # Só trata "Nome:" como falante se o resto existir e o nome for curto.
        if m and m.group(3).strip() and len(m.group(2) or "") <= 30:
            falante = (m.group(1) or m.group(2) or "").strip()
            texto = _limpar(m.group(3))
    return {"inicio": round(float(inicio), 3), "fim": round(float(fim), 3),
            "falante": falante or "", "texto": texto}


def parse_srt(conteudo):
    segmentos = []
    for bloco in re.split(r"\n\s*\n", conteudo.replace("\r\n", "\n").strip()):
        linhas = [l for l in bloco.split("\n") if l.strip()]
        if not linhas:
            continue
        if linhas[0].strip().isdigit():
            linhas = linhas[1:]
        if not linhas:
            continue
        m = _RE_SETA.search(linhas[0])
        if not m:
            raise ErroTranscricao(f"bloco SRT sem timestamps: {linhas[0][:60]!r}")
        segmentos.append(_segmento(parse_tempo(m.group(1)),
                                   parse_tempo(m.group(2)),
                                   " ".join(linhas[1:])))
    return segmentos


def parse_vtt(conteudo):
    texto = conteudo.replace("\r\n", "\n")
    if not texto.lstrip().startswith("WEBVTT"):
        raise ErroTranscricao("arquivo VTT sem cabeçalho WEBVTT")
    segmentos = []
    for bloco in re.split(r"\n\s*\n", texto.strip()):
        linhas = [l for l in bloco.split("\n") if l.strip()]
        if not linhas or linhas[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        idx = next((i for i, l in enumerate(linhas) if "-->" in l), None)
        if idx is None:
            continue
        m = _RE_SETA.search(linhas[idx])
        if not m:
            raise ErroTranscricao(f"cue VTT inválida: {linhas[idx][:60]!r}")
        bruto = " ".join(linhas[idx + 1:])
        falante = ""
        mv = re.search(r"<v\s+([^>]+)>", bruto)
        if mv:
            falante = mv.group(1).strip()
        segmentos.append(_segmento(parse_tempo(m.group(1)),
                                   parse_tempo(m.group(2)), bruto, falante))
    return segmentos


def _tempo_json(valor):
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, str):
        try:
            return float(valor.replace(",", "."))
        except ValueError:
            return parse_tempo(valor)
    raise ErroTranscricao(f"tempo JSON inválido: {valor!r}")


def parse_json(conteudo):
    try:
        dados = json.loads(conteudo)
    except json.JSONDecodeError as e:
        raise ErroTranscricao(f"JSON inválido: {e}") from e
    if isinstance(dados, dict):
        itens = (dados.get("segmentos") or dados.get("segments")
                 or dados.get("legendas") or dados.get("transcricao"))
        if itens is None:
            raise ErroTranscricao(
                "JSON sem lista 'segmentos'/'segments'/'legendas'")
    elif isinstance(dados, list):
        itens = dados
    else:
        raise ErroTranscricao("JSON deve ser lista ou objeto com segmentos")
    segmentos = []
    for i, item in enumerate(itens):
        if not isinstance(item, dict):
            raise ErroTranscricao(f"segmento {i} não é objeto")
        inicio = item.get("inicio", item.get("start", item.get("inicio_s")))
        fim = item.get("fim", item.get("end", item.get("fim_s")))
        texto = item.get("texto", item.get("text", ""))
        if inicio is None or fim is None or not str(texto).strip():
            raise ErroTranscricao(
                f"segmento {i} precisa de inicio/fim/texto (ou start/end/text)")
        falante = str(item.get("falante") or item.get("speaker") or "")
        segmentos.append(_segmento(_tempo_json(inicio), _tempo_json(fim),
                                   str(texto), falante))
    return segmentos


def detectar_formato(conteudo, nome=""):
    nome = nome.lower()
    if nome.endswith(".srt"):
        return "srt"
    if nome.endswith(".vtt"):
        return "vtt"
    if nome.endswith(".json"):
        return "json"
    texto = conteudo.lstrip()
    if texto.startswith("WEBVTT"):
        return "vtt"
    if texto.startswith(("{", "[")):
        return "json"
    if "-->" in texto:
        return "srt"
    raise ErroTranscricao("não reconheci o formato (esperado SRT, VTT ou JSON)")


def parse(conteudo, formato=None, nome=""):
    if not conteudo or not conteudo.strip():
        raise ErroTranscricao("transcrição vazia: cole ou indique um SRT/VTT/JSON")
    formato = (formato or detectar_formato(conteudo, nome)).lower()
    if formato not in ("srt", "vtt", "json"):
        raise ErroTranscricao(f"formato desconhecido: {formato!r} (srt, vtt ou json)")
    segmentos = {"srt": parse_srt, "vtt": parse_vtt, "json": parse_json}[formato](conteudo)
    segmentos = [s for s in segmentos if s["texto"]]
    if not segmentos:
        raise ErroTranscricao("nenhum segmento com texto encontrado")
    for s in segmentos:
        if s["fim"] < s["inicio"]:
            raise ErroTranscricao(
                f"segmento termina antes de começar: {s['texto'][:40]!r}")
    segmentos.sort(key=lambda s: (s["inicio"], s["fim"]))
    return formato, segmentos


def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower())
                   if not unicodedata.combining(c))


def buscar(segmentos, termo, contexto=1):
    """Busca insensível a caixa/acento; devolve tempo + contexto vizinho."""
    termo = (termo or "").strip()
    if not termo:
        raise ErroTranscricao("informe um termo de busca")
    alvo = _sem_acento(termo)
    achados = []
    for i, seg in enumerate(segmentos):
        ocorrencias = _sem_acento(seg["texto"]).count(alvo)
        if not ocorrencias:
            continue
        achados.append({
            "indice": i,
            "tempo": fmt_curto(seg["inicio"]),
            "inicio": seg["inicio"], "fim": seg["fim"],
            "falante": seg["falante"], "trecho": seg["texto"],
            "ocorrencias": ocorrencias,
            "antes": [segmentos[j]["texto"]
                      for j in range(max(0, i - contexto), i)],
            "depois": [segmentos[j]["texto"]
                       for j in range(i + 1, min(len(segmentos), i + 1 + contexto))],
        })
    return achados


def _titulo(texto, limite=52):
    m = re.match(r"\s*\[(?:cap[íi]tulo|tema)\s*:\s*([^\]]+)\]", texto, re.I)
    if m:
        texto = m.group(1)
    texto = texto.strip(" ]")
    palavras = texto.split()
    titulo = " ".join(palavras[:8])
    if len(titulo) > limite:
        titulo = titulo[:limite - 1].rsplit(" ", 1)[0] + "…"
    return titulo[:1].upper() + titulo[1:] if titulo else "Sem título"


def capitulos(segmentos, silencio_min=8.0):
    """Capítulos por pausa longa (>= silencio_min) ou marcador explícito
    no texto: '[capítulo: X]', '[tema: X]' ou linha começando 'Capítulo'."""
    if not segmentos:
        return []
    grupos = []
    atual = [segmentos[0]]
    motivo = "início"
    motivos = ["início"]
    for anterior, seg in zip(segmentos, segmentos[1:]):
        marcador = bool(re.match(
            r"\s*(\[(cap[íi]tulo|tema)\s*:|cap[íi]tulo\b)", seg["texto"], re.I))
        pausa = seg["inicio"] - anterior["fim"]
        if marcador or pausa >= silencio_min:
            grupos.append(atual)
            motivos.append("marcador" if marcador else f"silêncio de {pausa:.0f}s")
            atual = [seg]
        else:
            atual.append(seg)
    grupos.append(atual)
    resultado = []
    for n, (grupo, motivo) in enumerate(zip(grupos, motivos), 1):
        palavras = sum(len(s["texto"].split()) for s in grupo)
        resultado.append({
            "numero": n, "titulo": _titulo(grupo[0]["texto"]),
            "inicio": grupo[0]["inicio"], "fim": grupo[-1]["fim"],
            "tempo": fmt_curto(grupo[0]["inicio"]),
            "segmentos": len(grupo), "palavras": palavras,
            "motivo": motivo,
            "falantes": sorted({s["falante"] for s in grupo if s["falante"]}),
        })
    return resultado


def estatisticas(segmentos):
    duracao = max(s["fim"] for s in segmentos) - min(s["inicio"] for s in segmentos)
    fala = sum(max(0.0, s["fim"] - s["inicio"]) for s in segmentos)
    palavras = sum(len(s["texto"].split()) for s in segmentos)
    pausas = [b["inicio"] - a["fim"]
              for a, b in zip(segmentos, segmentos[1:]) if b["inicio"] > a["fim"]]
    por_falante = {}
    for s in segmentos:
        nome = s["falante"] or "(sem falante)"
        f = por_falante.setdefault(nome, {"segmentos": 0, "palavras": 0,
                                          "segundos_fala": 0.0})
        f["segmentos"] += 1
        f["palavras"] += len(s["texto"].split())
        f["segundos_fala"] = round(f["segundos_fala"] + s["fim"] - s["inicio"], 1)
    contagem = Counter(
        w for s in segmentos
        for w in re.findall(r"[a-zà-ú]{3,}", s["texto"].lower())
        if w not in STOPWORDS)
    return {
        "segmentos": len(segmentos),
        "duracao_s": round(duracao, 1),
        "tempo_fala_s": round(fala, 1),
        "cobertura_fala_pct": round(100 * fala / duracao, 1) if duracao else 0.0,
        "palavras": palavras,
        "palavras_por_minuto": round(palavras / (fala / 60), 1) if fala else 0.0,
        "pausas": len(pausas),
        "silencio_total_s": round(sum(pausas), 1),
        "maior_pausa_s": round(max(pausas), 1) if pausas else 0.0,
        "por_falante": por_falante,
        "palavras_frequentes": [{"palavra": p, "vezes": n}
                                for p, n in contagem.most_common(8)],
    }


def exportar(segmentos, formato="txt"):
    formato = formato.lower()
    if formato == "srt":
        return "\n\n".join(
            f"{i}\n{fmt_tempo(s['inicio'], virgula=True)} --> "
            f"{fmt_tempo(s['fim'], virgula=True)}\n"
            + (f"{s['falante']}: " if s["falante"] else "") + s["texto"]
            for i, s in enumerate(segmentos, 1)) + "\n"
    if formato == "vtt":
        return "WEBVTT\n\n" + "\n\n".join(
            f"{fmt_tempo(s['inicio'])} --> {fmt_tempo(s['fim'])}\n"
            + (f"<v {s['falante']}>" if s["falante"] else "") + s["texto"]
            for s in segmentos) + "\n"
    if formato == "md":
        linhas = ["# Transcrição organizada — ARA 638", ""]
        caps = capitulos(segmentos)
        por_inicio = {c["inicio"]: c for c in caps}
        for s in segmentos:
            if s["inicio"] in por_inicio:
                c = por_inicio[s["inicio"]]
                linhas += [f"## {c['numero']}. {c['titulo']} ({c['tempo']})", ""]
            quem = f"**{s['falante']}** " if s["falante"] else ""
            linhas.append(f"[{fmt_curto(s['inicio'])}] {quem}{s['texto']}")
        return "\n".join(linhas) + "\n"
    if formato == "txt":
        return "\n".join(
            f"[{fmt_curto(s['inicio'])}] "
            + (f"{s['falante']}: " if s["falante"] else "") + s["texto"]
            for s in segmentos) + "\n"
    raise ErroTranscricao(f"formato de exportação desconhecido: {formato!r}")


def analisar(conteudo, formato=None, nome="", termo=None, silencio_min=8.0):
    formato, segmentos = parse(conteudo, formato, nome)
    resultado = {
        "formato": formato,
        "estatisticas": estatisticas(segmentos),
        "capitulos": capitulos(segmentos, silencio_min),
        "segmentos": [
            {**s, "tempo": fmt_curto(s["inicio"])} for s in segmentos],
        "reconhecimento_de_voz": False,
        "nota": ("organiza transcrição/legenda existente (SRT/VTT/JSON); "
                 "não decodifica áudio nem faz reconhecimento de voz"),
    }
    if termo:
        resultado["busca"] = {"termo": termo,
                              "achados": buscar(segmentos, termo)}
    return resultado


DEMO_SRT = """1
00:00:02,000 --> 00:00:07,500
Marina: Bom dia, hoje a pauta é o orçamento do trimestre e o cronograma.

2
00:00:08,000 --> 00:00:13,000
Rafael: O orçamento cresceu porque o fornecedor reajustou o contrato.

3
00:00:13,500 --> 00:00:19,000
Marina: Então precisamos revisar o orçamento linha a linha até sexta.

4
00:00:31,000 --> 00:00:37,000
Rafael: [capítulo: Cronograma] No cronograma, a entrega piloto fica para março.

5
00:00:37,500 --> 00:00:43,000
Marina: E o treinamento da equipe entra antes da entrega piloto.

6
00:00:55,000 --> 00:01:01,000
Rafael: Fechando: orçamento revisado, cronograma aprovado e responsáveis definidos.
"""


def demo():
    resultado = analisar(DEMO_SRT, "srt", termo="orçamento")
    resultado["simulacao_local"] = True
    resultado["referencia"] = "reunião fictícia fixa de 2026-12-15 (demo offline)"
    return resultado


def grafico_svg():
    d = demo()
    caps = d["capitulos"]
    maior = max((c["palavras"] for c in caps), default=1) or 1
    cores = ["#8a5a2b", "#2e6b62", "#a03d2d", "#44586e"]
    barras, y = [], 108
    for i, c in enumerate(caps):
        largura = int(400 * c["palavras"] / maior)
        rotulo = c["titulo"].replace("&", "&amp;").replace("<", "&lt;")
        barras.append(
            f'<text x="40" y="{y + 16}" font-size="14" fill="#2b2620">'
            f'{c["numero"]}. {rotulo[:34]} ({c["tempo"]})</text>'
            f'<rect x="330" y="{y}" width="{largura}" height="20" rx="4" '
            f'fill="{cores[i % len(cores)]}"/>'
            f'<text x="{340 + largura}" y="{y + 16}" font-size="14" '
            f'fill="#2b2620">{c["palavras"]} palavras</text>')
        y += 40
    est = d["estatisticas"]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="330" '
        'viewBox="0 0 760 330" font-family="Georgia, serif">\n'
        '<rect width="760" height="330" fill="#f3ecdc"/>\n'
        '<text x="40" y="44" font-size="24" fill="#2b2620">'
        'ARA 638 — Transcritor Automático</text>\n'
        f'<text x="40" y="72" font-size="15" fill="#6a5f4c">demo local: '
        f'{est["segmentos"]} segmentos · {est["palavras"]} palavras · '
        f'{len(caps)} capítulos · busca “orçamento”: '
        f'{len(d["busca"]["achados"])} trechos</text>\n'
        + "\n".join(barras)
        + '\n<text x="40" y="300" font-size="13" fill="#6a5f4c">'
          'organiza legenda/transcrição existente — sem reconhecimento de voz'
          '</text>\n</svg>\n')
