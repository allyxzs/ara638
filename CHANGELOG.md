# Changelog

## 1.0.0 — 2026-12-15

- Primeira versão do ARA 638 Transcritor Automático: organiza
  transcrições/legendas locais SRT, VTT e JSON com timestamps — busca
  por termo com contexto e tempo, capítulos por silêncio/marcador,
  estatísticas de fala, exportação SRT/VTT/TXT/MD e interface web em
  127.0.0.1:6380 (máquina de estenografia com fita pautada).
- Escopo honesto: não faz reconhecimento de voz nem decodifica
  áudio/vídeo; a entrada é a transcrição que o usuário já tem.
- Demo e testes 100% offline (simulação local rotulada); nenhum comando
  usa rede.
