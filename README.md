# ARA 638 — Transcritor Automático

![Demonstração do ARA 638](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="Logo: máquina de estenografia com fita de papel pautada">

**Áudios e vídeos convertidos em texto pesquisável — a fita do taquígrafo, sem sair da sua máquina.**

O ARA 638 organiza transcrições locais com timestamps: busca por termo com
contexto e tempo, capítulos por silêncio ou marcador, estatísticas de fala
e exportação em SRT/VTT/TXT/Markdown. É uma ferramenta local e
determinística em Python (só biblioteca padrão).

> **Honestidade de escopo:** ele **não faz reconhecimento de voz** e não
> decodifica áudio/vídeo. A entrada é a legenda/transcrição que você já
> tem — o SRT/VTT exportado de uma reunião, a legenda de um vídeo ou o
> JSON de um transcritor que você rode por conta própria. O ARA 638 é o
> taquígrafo que organiza a fita, não o ouvido que escuta a gravação.

## O que ele faz

- **Três formatos de entrada** — SRT, VTT (com `<v Falante>`) e JSON
  (`segmentos`/`segments` com `inicio/fim/texto` ou `start/end/text`,
  incluindo a saída estilo Whisper). Falante `Nome:` no texto também é
  reconhecido.
- **Busca pesquisável** — por termo, insensível a caixa e acento
  (`orcamento` acha “orçamento”), devolvendo tempo `[mm:ss]`, falante,
  trecho e o contexto vizinho (antes/depois).
- **Capítulos** — divide a fita por pausas longas (silêncio ≥ 8s,
  ajustável) ou por marcadores explícitos no texto
  (`[capítulo: Cronograma]`, `[tema: …]`), com título, tempo e motivo.
- **Estatísticas de fala** — segmentos, duração, tempo de fala, cobertura,
  palavras, palavras por minuto, pausas, maior silêncio, totais por
  falante e palavras mais frequentes (sem stopwords).
- **Exportação** — SRT, VTT, TXT com tempos ou Markdown já capitulado.

## Demonstração (valores conferidos)

A demo embutida analisa uma reunião fictícia fixa (`exemplo/reuniao.srt`,
simulação local rotulada, referência 2026-12-15):

```console
$ ./bin/ara638 demo
$ ./bin/ara638 buscar orçamento exemplo/reuniao.srt
```

Resultado: **6 segmentos**, **60 palavras** em **59,0s** (33,5s de fala,
107,5 palavras/min), **3 capítulos** — abertura (00:02), “Cronograma”
(00:31, por marcador) e fechamento (00:55, após silêncio de 12s) — e a
busca por **“orçamento” encontra 4 trechos** (00:02, 00:08, 00:14 e
00:55), cada um com contexto vizinho.

![Interface: máquina de estenografia com a fita pautada saindo](assets/print.png)

![Gráfico da demo](assets/grafico.svg)

## Como rodar

Pré-requisito: Python 3.10+. Sem dependências externas.

```bash
./bin/ara638 demo                                   # simulação local offline
./bin/ara638 analisar exemplo/reuniao.srt --termo orçamento
./bin/ara638 buscar orçamento exemplo/reuniao.srt
./bin/ara638 capitulos exemplo/aula.vtt --silencio 8
./bin/ara638 analisar exemplo/entrevista.json
./bin/ara638 exportar exemplo/reuniao.srt --formato md --saida reuniao.md
./bin/ara638 grafico                                # regenera assets/grafico.svg
./bin/ara638 serve                                  # http://127.0.0.1:6380
./bin/ara638 --version
```

## Interface web

`./bin/ara638 serve` sobe a máquina de estenografia em
**http://127.0.0.1:6380** (somente localhost): corpo de baquelite, teclas
de acorde clicáveis (S T P H \* F P L T D / A O E U F R), rolo de papel e
a fita pautada com furos laterais saindo pelo lado, onde a transcrição é
impressa linha a linha com tempos, capítulos marcados com ✂ e busca
destacada em amarelo. Dá para colar outra transcrição SRT/VTT/JSON e
imprimir na fita na hora.

API JSON local:

| Rota | O que devolve |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ara638", "porta": 6380}` |
| `GET /api/demo` | a análise completa da demo (simulação local) |
| `POST /api/analisar` | corpo `{"conteudo": "...", "termo": "..."}` → estatísticas, capítulos, segmentos e busca |

## Testes

```bash
make test    # unittest: parsers, busca, capítulos, estatísticas, CLI e servidor
make check   # testes + grafico byte a byte + busca no exemplo
```

## Privacidade

Local e privado por construção: os arquivos são lidos do seu disco, a
interface escuta só em `127.0.0.1`, não há comando com rede, contas,
telemetria nem nuvem. Suas reuniões e entrevistas nunca saem da máquina.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
