import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from transcritor_automatico import core  # noqa: E402
from transcritor_automatico.cli import main  # noqa: E402
from transcritor_automatico.server import fazer_handler  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402

VTT = ("WEBVTT\n\n00:00.500 --> 00:05.000\n"
       "<v Professora Lúcia>Fotossíntese e clorofila.</v>\n\n"
       "00:22.000 --> 00:27.000\n<v Aluno Pedro>Entendi, obrigado.</v>\n")
JSON_SEG = json.dumps({"segmentos": [
    {"inicio": 0, "fim": 4.2, "falante": "Ana", "texto": "Como começou?"},
    {"inicio": 21, "fim": 26.5, "falante": "Jorge", "texto": "Com livros doados."}]})
JSON_WHISPER = json.dumps({"segments": [
    {"start": 1.5, "end": 3.0, "text": "olá mundo"}]})


class TestParse(unittest.TestCase):
    def test_tempo_ida_e_volta(self):
        self.assertEqual(core.parse_tempo("00:01:23,456"), 83.456)
        self.assertEqual(core.parse_tempo("01:23.4"), 83.4)
        self.assertEqual(core.fmt_tempo(83.456, virgula=True), "00:01:23,456")
        self.assertEqual(core.fmt_curto(3725), "1:02:05")
        with self.assertRaises(core.ErroTranscricao):
            core.parse_tempo("ontem")

    def test_srt_demo_falantes(self):
        formato, segs = core.parse(core.DEMO_SRT)
        self.assertEqual(formato, "srt")
        self.assertEqual(len(segs), 6)
        self.assertEqual(segs[0]["falante"], "Marina")
        self.assertTrue(segs[0]["texto"].startswith("Bom dia"))

    def test_vtt_voz_e_tags(self):
        formato, segs = core.parse(VTT)
        self.assertEqual(formato, "vtt")
        self.assertEqual(segs[0]["falante"], "Professora Lúcia")
        self.assertNotIn("<v", segs[0]["texto"])

    def test_json_segmentos_e_whisper(self):
        _, segs = core.parse(JSON_SEG)
        self.assertEqual([s["falante"] for s in segs], ["Ana", "Jorge"])
        _, segs2 = core.parse(JSON_WHISPER)
        self.assertEqual(segs2[0]["texto"], "olá mundo")
        self.assertEqual(segs2[0]["inicio"], 1.5)

    def test_erros_honestos(self):
        for ruim in ("", "texto solto sem tempo", '{"segmentos": []}',
                     "1\n00:00:05,000 --> 00:00:01,000\ninvertido\n"):
            with self.assertRaises(core.ErroTranscricao, msg=ruim):
                core.parse(ruim)


class TestBuscaCapitulosStats(unittest.TestCase):
    def setUp(self):
        _, self.segs = core.parse(core.DEMO_SRT)

    def test_busca_com_tempo_e_contexto(self):
        achados = core.buscar(self.segs, "orcamento")  # sem acento acha
        self.assertEqual([a["tempo"] for a in achados],
                         ["00:02", "00:08", "00:14", "00:55"])
        self.assertEqual(achados[1]["antes"][0][:7], "Bom dia")
        self.assertTrue(achados[1]["depois"])
        self.assertEqual(core.buscar(self.segs, "inexistente"), [])
        with self.assertRaises(core.ErroTranscricao):
            core.buscar(self.segs, "  ")

    def test_capitulos_silencio_e_marcador(self):
        caps = core.capitulos(self.segs)
        self.assertEqual(len(caps), 3)
        self.assertEqual(caps[1]["titulo"], "Cronograma")
        self.assertEqual(caps[1]["motivo"], "marcador")
        self.assertEqual(caps[2]["motivo"], "silêncio de 12s")
        # limiar alto: só o marcador divide
        self.assertEqual(len(core.capitulos(self.segs, silencio_min=60)), 2)

    def test_estatisticas_conferidas(self):
        est = core.estatisticas(self.segs)
        self.assertEqual(est["segmentos"], 6)
        self.assertEqual(est["palavras"], 60)
        self.assertEqual(est["duracao_s"], 59.0)
        self.assertEqual(est["maior_pausa_s"], 12.0)
        self.assertEqual(est["por_falante"]["Marina"]["segmentos"], 3)
        self.assertEqual(est["palavras_frequentes"][0]["palavra"], "orçamento")

    def test_exportar_formatos_e_roundtrip(self):
        srt = core.exportar(self.segs, "srt")
        _, de_volta = core.parse(srt)
        self.assertEqual(len(de_volta), 6)
        self.assertTrue(core.exportar(self.segs, "vtt").startswith("WEBVTT"))
        self.assertIn("[00:02] Marina:", core.exportar(self.segs, "txt"))
        md = core.exportar(self.segs, "md")
        self.assertIn("## 2. Cronograma (00:31)", md)
        with self.assertRaises(core.ErroTranscricao):
            core.exportar(self.segs, "pdf")


class TestDemoCliServidor(unittest.TestCase):
    def test_demo_deterministica_e_honesta(self):
        d1, d2 = core.demo(), core.demo()
        self.assertEqual(d1, d2)
        self.assertTrue(d1["simulacao_local"])
        self.assertFalse(d1["reconhecimento_de_voz"])
        self.assertEqual(len(d1["busca"]["achados"]), 4)
        self.assertEqual(core.grafico_svg(), core.grafico_svg())
        self.assertIn("6 segmentos", core.grafico_svg())
        self.assertIn("sem reconhecimento de voz", core.grafico_svg())

    def test_cli_demo_e_versao(self):
        self.assertEqual(main(["--version"]), 0)
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["comando-que-nao-existe"]), 2)

    def test_servidor_health_demo_post_pagina(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        try:
            def pegar(caminho):
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{porta}{caminho}", timeout=5) as r:
                    return r.read().decode("utf-8")

            health = json.loads(pegar("/api/health"))
            self.assertEqual(health, {"ok": True, "agente": "ara638",
                                      "porta": 6380})
            demo = json.loads(pegar("/api/demo"))
            self.assertEqual(demo["estatisticas"]["segmentos"], 6)
            pagina = pegar("/")
            self.assertIn("ESTENÓGRAFO", pagina)
            self.assertIn("não ouve áudio", pagina)
            pedido = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/analisar",
                data=json.dumps({"conteudo": VTT,
                                 "termo": "clorofila"}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(pedido, timeout=5) as r:
                resultado = json.loads(r.read().decode("utf-8"))
            self.assertEqual(resultado["formato"], "vtt")
            self.assertEqual(len(resultado["busca"]["achados"]), 1)
        finally:
            servidor.shutdown()


if __name__ == "__main__":
    unittest.main()
