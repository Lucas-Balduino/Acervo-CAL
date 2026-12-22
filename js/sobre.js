/*
  sobre.js — página "Sobre o processo": acompanha a rolagem, descobre qual etapa está sendo lida
  (e quanto dela já passou) e avisa o 3D (sobre-cena.js). Também cuida da trilha de etapas
  (à esquerda no computador), dos pontos e da barra de progresso do celular, dos botões de camada
  (por cima do 3D, só na última etapa), do giro da peça ao rolar, da contagem de obras e liga o visor das fotos (fotos.js).
  Na seção "Outro caminho" (fotogrametria), carrega o 3D do Cangaceiro (sobre-fotogrametria.js) quando ela se
  aproxima da tela e liga os botões de textura.
  Sem WebGL (ou se o 3D falhar), a página continua legível: as etapas viram uma lista comum.
*/

import { carregarObras } from "./data.js";
import { ligarVisor } from "./fotos.js";

const historia = document.getElementById("historia");
const palco = document.getElementById("palco");
const etapas = [...document.querySelectorAll(".etapa")];
const numero = document.getElementById("palco-numero");
const nome = document.getElementById("palco-nome");
const carga = document.getElementById("palco-carga");
const navPontos = document.getElementById("palco-pontos");
const trilha = document.querySelector("#trilha ol");
const camadas = document.getElementById("camadas");
const barraProgresso = document.getElementById("palco-progresso");

// Cor de fundo do palco em cada etapa (a mesma do 3D, para não piscar enquanto carrega).
const FUNDOS = {
  obra: "#efe8dc", captura: "#0f1720", projetos: "#0f1720", malha: "#1e2429",
  textura: "#ececec", blender: "#3d3d3d", web: "#ececec", site: "#efe8dc",
};

const movimentoReduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const toque = window.matchMedia("(pointer: coarse)").matches;

contarObras();
mostrarMetodologia();
ligarVisor([...document.querySelectorAll(".fotogrametria-foto, .bastidores figure")], document.getElementById("visor"));

let cena = null;
let etapaAtiva = -1;

if (temWebGL()) {
  historia.classList.add("com-3d");
  montarNavegacao();
  ligarCamadas();
  acompanharRolagem();
  iniciar3D();
  prepararFotogrametria();
}

async function iniciar3D() {
  try {
    const { criarCena } = await import("./sobre-cena.js");
    cena = await criarCena(palco, { leve: toque, movimentoReduzido });
    carga.hidden = true;
    palco.classList.add("pronto");
    atualizarRolagem();
    // Só desenha enquanto o palco aparece na tela.
    new IntersectionObserver(([registro]) => cena.ligar(registro.isIntersecting && !document.hidden)).observe(palco);
    document.addEventListener("visibilitychange", () => {
      const r = palco.getBoundingClientRect();
      cena.ligar(!document.hidden && r.bottom > 0 && r.top < innerHeight);
    });
    window.sobre = { ...window.sobre, cena, definirEtapa: cena.definirEtapa };
  } catch (erro) {
    console.error("Não foi possível montar o 3D da página", erro);
    historia.classList.remove("com-3d");
  }
}

/* ---------- Rolagem ---------- */

function acompanharRolagem() {
  let pedido = 0;
  let ultimaPosicao = scrollY;
  const agendar = () => {
    if (!pedido) pedido = requestAnimationFrame(() => ((pedido = 0), atualizarRolagem()));
  };
  addEventListener("scroll", () => {
    // Rolar também dá um empurrão no giro da peça (nas etapas em que ela gira sozinha).
    cena?.empurrarGiro(scrollY - ultimaPosicao);
    ultimaPosicao = scrollY;
    agendar();
  }, { passive: true });
  addEventListener("resize", agendar);
  atualizarRolagem();
}

// Onde o cartão de texto fica preso (logo abaixo do cabeçalho; no celular, abaixo do palco).
function topoDoCartao(etapa) {
  return parseFloat(getComputedStyle(etapa.querySelector(".etapa-cartao")).top) || 0;
}

// Progresso da etapa: 0 quando o cartão prende, 1 quando ele vai soltar.
function progressoDa(etapa) {
  const r = etapa.getBoundingClientRect();
  const percurso = r.height - etapa.querySelector(".etapa-cartao").offsetHeight;
  return percurso > 0 ? (topoDoCartao(etapa) - r.top) / percurso : 0;
}

function atualizarRolagem() {
  // A etapa ativa é a última cujo topo já passou do meio da área do texto.
  const topo = topoDoCartao(etapas[0]);
  const linha = topo + (innerHeight - topo) / 2;
  let indice = 0;
  etapas.forEach((etapa, i) => {
    if (etapa.getBoundingClientRect().top <= linha) indice = i;
  });
  const etapa = etapas[indice];
  const progresso = Math.min(1, Math.max(0, progressoDa(etapa)));

  if (indice !== etapaAtiva) {
    etapaAtiva = indice;
    etapas.forEach((e, i) => e.classList.toggle("ativa", i === indice));
    numero.textContent = String(indice + 1).padStart(2, "0");
    nome.textContent = etapa.dataset.nome;
    palco.style.backgroundColor = FUNDOS[etapa.dataset.etapa];
    palco.classList.toggle("escuro", ["captura", "projetos", "malha", "blender"].includes(etapa.dataset.etapa));
    for (const botao of document.querySelectorAll("[data-ir-para]")) {
      botao.setAttribute("aria-current", Number(botao.dataset.irPara) === indice ? "step" : "false");
    }
    camadas.hidden = etapa.dataset.etapa !== "site";
  }
  // Trilha: etapas lidas cheias, a atual na medida da rolagem.
  trilha.querySelectorAll("li").forEach((item, i) => {
    item.style.setProperty("--progresso", i < indice ? 1 : i === indice ? progresso.toFixed(3) : 0);
  });
  barraProgresso.style.setProperty("--progresso", progresso.toFixed(3));
  cena?.definirEtapa(etapa.dataset.etapa, progresso);
}

/* ---------- Trilha e pontos de navegação ---------- */

function montarNavegacao() {
  etapas.forEach((etapa, i) => {
    const item = document.createElement("li");
    const botao = document.createElement("button");
    botao.type = "button";
    botao.dataset.irPara = i;
    botao.innerHTML = '<span class="trilha-barra"><i></i></span><span class="trilha-numero"></span><span class="trilha-nome"></span>';
    botao.querySelector(".trilha-numero").textContent = String(i + 1).padStart(2, "0");
    botao.querySelector(".trilha-nome").textContent = etapa.dataset.nome;
    item.appendChild(botao);
    trilha.appendChild(item);

    const ponto = document.createElement("button");
    ponto.type = "button";
    ponto.dataset.irPara = i;
    ponto.setAttribute("aria-label", `Etapa ${i + 1}: ${etapa.dataset.nome}`);
    ponto.title = etapa.dataset.nome;
    navPontos.appendChild(ponto);
  });

  document.querySelectorAll("[data-ir-para]").forEach((botao) => {
    botao.addEventListener("click", () => irPara(Number(botao.dataset.irPara)));
  });
}

// Vai para o começo da etapa (logo depois de o texto prender). Para etapas vizinhas a
// rolagem é suave; para longe, é direta (senão o 3D passaria correndo por todas as etapas).
function irPara(indice) {
  const etapa = etapas[indice];
  const r = etapa.getBoundingClientRect();
  const percurso = r.height - etapa.querySelector(".etapa-cartao").offsetHeight;
  const destino = scrollY + r.top - topoDoCartao(etapa) + percurso * 0.02;
  const perto = Math.abs(indice - etapaAtiva) <= 1;
  scrollTo({ top: destino, behavior: perto && !movimentoReduzido ? "smooth" : "auto" });
}

/* ---------- Camadas (última etapa) ---------- */

function ligarCamadas() {
  const botoes = document.querySelectorAll("[data-camada]");
  botoes.forEach((botao) => {
    botao.addEventListener("click", () => {
      botoes.forEach((b) => b.setAttribute("aria-pressed", String(b === botao)));
      cena?.definirCamada(botao.dataset.camada);
    });
  });
}

/* ---------- Fotogrametria (seção "Outro caminho") ---------- */

// O 3D do Cangaceiro só carrega quando a seção se aproxima (a página já carrega a moringa).
function prepararFotogrametria() {
  const secao = document.getElementById("fotogrametria");
  const palcoFoto = document.getElementById("foto-palco");
  const cargaFoto = document.getElementById("foto-carga");
  const botoes = palcoFoto.querySelectorAll("[data-textura]");
  secao.classList.add("com-3d");

  const aproximar = new IntersectionObserver(async ([registro]) => {
    if (!registro.isIntersecting) return;
    aproximar.disconnect();
    try {
      const { criarFotogrametria } = await import("./sobre-fotogrametria.js");
      const foto = await criarFotogrametria(palcoFoto, { leve: toque, movimentoReduzido });
      cargaFoto.hidden = true;
      palcoFoto.classList.add("pronto");
      const visivel = () => {
        const r = palcoFoto.getBoundingClientRect();
        return !document.hidden && r.bottom > 0 && r.top < innerHeight;
      };
      new IntersectionObserver(() => foto.ligar(visivel())).observe(palcoFoto);
      document.addEventListener("visibilitychange", () => foto.ligar(visivel()));
      foto.ligar(visivel());
      botoes.forEach((botao) => {
        botao.addEventListener("click", () => {
          botoes.forEach((b) => b.setAttribute("aria-pressed", String(b === botao)));
          foto.definirTextura(botao.dataset.textura);
          foto.mostrarCostas();
        });
      });
      window.sobre = { ...window.sobre, foto };
    } catch (erro) {
      console.error("Não foi possível montar o 3D da fotogrametria", erro);
      secao.classList.remove("com-3d");
    }
  }, { rootMargin: "600px 0px" });
  aproximar.observe(palcoFoto);
}

/* ---------- Outros ---------- */

async function contarObras() {
  try {
    const obras = await carregarObras();
    document.getElementById("contagem-obras").textContent = obras.length;
  } catch {
    // Sem a lista de obras, a frase fica com o traço.
  }
}

// Bloco de download da metodologia: se estiver visível, mostra o tamanho do PDF no botão.
async function mostrarMetodologia() {
  const bloco = document.getElementById("metodologia");
  const link = document.getElementById("metodologia-link");
  if (bloco.hidden) return; // o PDF ainda não foi adicionado
  try {
    const resposta = await fetch(link.href, { method: "HEAD" });
    if (!resposta.ok) return;
    const bytes = Number(resposta.headers.get("content-length"));
    if (!bytes) return;
    // Abaixo de 1 MB, em KB ("190 KB" diz mais que "0,2 MB").
    const tamanho = bytes < 1e6
      ? `${Math.round(bytes / 1e3)} KB`
      : `${(bytes / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} MB`;
    link.textContent = `Baixar PDF (${tamanho})`;
  } catch {
    // Sem rede, o botão fica sem o tamanho.
  }
}

function temWebGL() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
  } catch {
    return false;
  }
}
