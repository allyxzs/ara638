"""Interface-objeto: máquina de estenografia de taquígrafo — corpo de
baquelite, teclas de acorde em duas fileiras e a fita de papel pautada
saindo pelo topo com a transcrição impressa linha a linha."""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 638 — Transcritor Automático</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#efe6d0;min-height:100vh;
font-family:Georgia,'Times New Roman',serif;
background:radial-gradient(900px 500px at 50% -80px,#4a4034,#241e17 70%)}
header{text-align:center;padding:22px 12px 0}h1{margin:0;font-size:31px;letter-spacing:1px}
.sub{color:#c9b995;margin:5px 0 0;font-style:italic}
.palco{max-width:1080px;margin:0 auto;padding:14px;display:grid;
grid-template-columns:1.15fr .85fr;gap:20px;align-items:start}
@media(max-width:820px){.palco{grid-template-columns:1fr}}
/* a fita de papel pautada que sai da máquina */
.fita{background:linear-gradient(#fdf8ea,#f6ecd2);color:#33302a;border-radius:3px;
padding:16px 20px 20px;box-shadow:0 14px 28px #0009;position:relative;
background-image:repeating-linear-gradient(0deg,transparent 0 27px,#d8c9a3 27px 28px),
linear-gradient(#fdf8ea,#f6ecd2)}
.fita::before,.fita::after{content:"";position:absolute;top:0;bottom:0;width:14px;
background-image:radial-gradient(circle 3.2px,#241e17 3px,transparent 3.6px);
background-size:14px 26px;background-repeat:repeat-y}
.fita::before{left:4px}.fita::after{right:4px}
.fita h2{margin:2px 18px 10px;font-size:17px;letter-spacing:2px;text-transform:uppercase;
border-bottom:2px solid #8a5a2b;padding-bottom:6px}
.linha{margin:0 18px;padding:3px 0;font-size:15px;line-height:1.45}
.linha .tempo{font-family:'Courier New',monospace;font-weight:bold;color:#a03d2d}
.linha .quem{font-variant:small-caps;font-weight:bold;color:#2e6b62}
.linha mark{background:#f2cf6b;padding:0 2px}
.capitulo{margin:12px 18px 2px;font-weight:bold;color:#8a5a2b;letter-spacing:1px}
.busca{display:flex;gap:8px;margin:0 18px 12px}
input,textarea{font:inherit;font-size:14px;border:2px solid #8a7a55;border-radius:5px;
background:#fffdf4;color:#33302a;padding:8px;width:100%}
button{background:#8a5a2b;color:#fff8e6;border:2px solid #5d3b18;border-radius:6px;
padding:8px 16px;font:inherit;cursor:pointer;white-space:nowrap}
button:hover{background:#a06a38}
/* a máquina de estenografia */
.maquina{background:linear-gradient(#3a342c,#211c16);border:3px solid #57503f;
border-radius:18px;padding:18px;box-shadow:0 16px 30px #000a,inset 0 2px 0 #6b6250}
.placa{text-align:center;letter-spacing:4px;color:#d9c48f;font-size:13px;
border:1px solid #8a7a55;border-radius:6px;padding:6px;margin-bottom:14px;
background:#2b2620}
.teclas{display:grid;grid-template-columns:repeat(10,1fr);gap:7px;margin:8px 4px}
.tecla{background:linear-gradient(#efe6d0,#cfc2a2);color:#33302a;border-radius:7px 7px 10px 10px;
text-align:center;padding:13px 0 9px;font-family:'Courier New',monospace;font-weight:bold;
box-shadow:0 4px 0 #8a7a55;cursor:pointer;user-select:none}
.tecla:active,.tecla.pressionada{transform:translateY(3px);box-shadow:0 1px 0 #8a7a55;
background:linear-gradient(#f2cf6b,#ddb44e)}
.teclas.baixo{grid-template-columns:repeat(6,1fr);padding:0 12%}
.rolo{height:26px;border-radius:13px;margin:6px 2px 12px;
background:repeating-linear-gradient(90deg,#fdf8ea 0 34px,#e4d6b2 34px 36px);
border:2px solid #8a7a55;box-shadow:inset 0 -6px 8px #0003}
.maquina h2{color:#efe6d0;margin:16px 0 8px;font-size:17px;letter-spacing:1px}
.nota{color:#c9b995;font-size:13.5px;line-height:1.55}
.placar{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
.selo{background:#2b2620;border:1px solid #8a7a55;border-radius:8px;padding:8px 12px;
text-align:center;color:#d9c48f}.selo b{display:block;font-size:20px;color:#fff8e6}
textarea{min-height:130px;font-family:'Courier New',monospace;font-size:12px}
footer{text-align:center;color:#a5946f;padding:0 12px 26px;font-size:13px}
</style></head><body>
<header><h1>⌨ Transcritor Automático</h1>
<p class="sub">ARA 638 · a fita do taquígrafo: áudios e vídeos viram texto pesquisável — 127.0.0.1:6380</p></header>
<div class="palco">
<section class="fita" aria-label="Fita de papel com a transcrição">
<h2>Fita da sessão</h2>
<div class="busca"><input id="termo" placeholder="buscar na fita (ex.: orçamento)…">
<button id="buscar">Buscar</button></div>
<div id="fita"><p class="linha">Carregando a fita da demo…</p></div>
</section>
<section class="maquina" aria-label="Máquina de estenografia">
<div class="placa">ESTENÓGRAFO · ARA 638</div>
<div class="rolo" aria-hidden="true"></div>
<div class="teclas" id="teclas-cima"></div>
<div class="teclas baixo" id="teclas-baixo"></div>
<div class="placar" id="placar"></div>
<h2>Enfiar outra fita</h2>
<p class="nota">Cole uma legenda/transcrição <b>SRT, VTT ou JSON</b> (com timestamps).
Honestidade de ofício: esta máquina <b>não ouve áudio nem faz reconhecimento de
voz</b> — ela organiza, busca e capitula o texto que você já tem. Tudo local.</p>
<textarea id="conteudo" aria-label="Transcrição SRT, VTT ou JSON"></textarea>
<p><button id="analisar">Imprimir na fita</button></p>
<div class="nota" id="resultado"></div>
</section>
</div>
<footer>local e privado · sem nuvem, sem telemetria · a fita nunca sai da sua máquina</footer>
<script>
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const semAcento=s=>s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
let dados=null;
function destacar(texto,termo){
 if(!termo) return esc(texto);
 const i=semAcento(texto).indexOf(semAcento(termo));
 if(i<0) return esc(texto);
 return esc(texto.slice(0,i))+'<mark>'+esc(texto.slice(i,i+termo.length))+'</mark>'
  +destacar(texto.slice(i+termo.length),termo);
}
function desenhar(termo){
 const caps={}; dados.capitulos.forEach(c=>caps[c.inicio]=c);
 document.getElementById('fita').innerHTML=dados.segmentos.map(s=>{
  const cap=caps[s.inicio]?'<div class="capitulo">✂ Capítulo '+caps[s.inicio].numero+
   ' · '+esc(caps[s.inicio].titulo)+' <small>(' +esc(caps[s.inicio].motivo)+')</small></div>':'';
  return cap+'<p class="linha"><span class="tempo">['+s.tempo+']</span> '+
   (s.falante?'<span class="quem">'+esc(s.falante)+':</span> ':'')+
   destacar(s.texto,termo)+'</p>';}).join('');
 const e=dados.estatisticas;
 document.getElementById('placar').innerHTML=
  [['segmentos',e.segmentos],['palavras',e.palavras],
   ['palavras/min',e.palavras_por_minuto],['capítulos',dados.capitulos.length],
   ['maior pausa',e.maior_pausa_s+'s']]
  .map(([r,v])=>'<div class="selo"><b>'+v+'</b>'+r+'</div>').join('');
}
function mostrar(d){dados=d;desenhar('');}
document.getElementById('buscar').onclick=()=>{
 const termo=document.getElementById('termo').value.trim();
 desenhar(termo);
 if(termo&&dados){
  const n=dados.segmentos.filter(s=>semAcento(s.texto).includes(semAcento(termo))).length;
  document.getElementById('resultado').textContent=
   '“'+termo+'” aparece em '+n+' trecho(s) da fita (destacado em amarelo).';
 }};
document.getElementById('termo').addEventListener('keydown',e=>{
 if(e.key==='Enter') document.getElementById('buscar').click();});
document.getElementById('analisar').onclick=async()=>{
 const r=await fetch('/api/analisar',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({conteudo:document.getElementById('conteudo').value,
   termo:document.getElementById('termo').value.trim()||undefined})});
 const d=await r.json();
 document.getElementById('resultado').textContent=d.erro?('⚠️ '+d.erro):
  ('✅ '+d.estatisticas.segmentos+' segmentos ('+d.formato+'), '+
   d.capitulos.length+' capítulo(s) — fita impressa ao lado.');
 if(!d.erro) mostrar(d);
};
// teclas de acorde do estenótipo (clicáveis: acendem e soltam)
const cima='STPH*FPLTD'.split(''),baixo='AOEUFR'.split('');
const montar=(id,letras)=>{document.getElementById(id).innerHTML=
 letras.map(l=>'<div class="tecla" role="button" tabindex="0">'+l+'</div>').join('');
 document.querySelectorAll('#'+id+' .tecla').forEach(t=>{
  t.onclick=()=>{t.classList.add('pressionada');
   setTimeout(()=>t.classList.remove('pressionada'),220);};});};
montar('teclas-cima',cima);montar('teclas-baixo',baixo);
fetch('/api/demo').then(r=>r.json()).then(mostrar);
</script></body></html>
"""
