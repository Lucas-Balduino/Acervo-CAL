/*
  inicio.js — página inicial: obra em destaque girando, quantas obras já estão
  digitalizadas e as obras mais recentes.
*/

import { carregarObras, linkDaObra } from "./data.js";
import { criarCartao } from "./cartoes.js";

const QUANTAS_NA_INICIAL = 4;

const obras = await carregarObras();

// Quantas obras já estão no site (sem meta: o projeto fecha com as que ficarem prontas).
document.getElementById("contagem-obras").textContent = String(obras.length);

// Obra em destaque: a marcada com "destaque": true, ou a primeira da lista.
const destaque = obras.find((o) => o.destaque) || obras[0];
const viewer = document.getElementById("destaque");
const legenda = document.getElementById("destaque-legenda");
if (destaque) {
  viewer.cameraOrbit = `${destaque.frente || 0}deg 78deg 115%`;
  if (destaque.poster) viewer.poster = destaque.poster;
  viewer.src = destaque.modelo;
  viewer.alt = `Modelo 3D de ${destaque.titulo}`;
  legenda.href = linkDaObra(destaque);
  legenda.querySelector("strong").textContent = destaque.titulo;
  legenda.querySelector("span").textContent = `${destaque.registro} · ver em detalhe →`;
} else {
  viewer.remove();
  legenda.remove();
}

// Mais recentes = últimas cadastradas no obras.json.
const recentes = obras.slice(-QUANTAS_NA_INICIAL).reverse();
document.getElementById("grade-inicio").replaceChildren(...recentes.map(criarCartao));
