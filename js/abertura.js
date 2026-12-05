/*
  abertura.js — abertura da página inicial (que é o museu virtual): abre e fecha o painel
  "Sobre o projeto" e mostra quantas obras há no site. Não cuida do 3D nem da entrada no museu
  (carregamento, botão "Entrar no museu", visita): isso é o museu.js.
*/

import { carregarObras } from "./data.js";

const painel = document.getElementById("abertura-projeto");
const botaoProjeto = document.getElementById("botao-projeto");

botaoProjeto.addEventListener("click", () => painel.showModal());
painel.querySelector(".abertura-projeto-fechar").addEventListener("click", () => painel.close());
// Clique no fundo escurecido (fora do painel) também fecha. O conteúdo ocupa o <dialog> inteiro,
// então só o fundo tem o próprio <dialog> como alvo.
painel.addEventListener("click", (evento) => {
  if (evento.target === painel) painel.close();
});
painel.addEventListener("close", () => botaoProjeto.focus({ preventScroll: true }));

// Quantas obras estão no site (sem meta: o projeto fecha com as que ficarem prontas).
const obras = await carregarObras();
for (const elemento of document.querySelectorAll("[data-contagem-obras]")) {
  elemento.textContent = String(obras.length);
}
