# Gêmeos Digitais CAL

Site de visita em 3D a obras da Casa da Cultura da América Latina (UnB),
produzido pelo projeto de extensão PJ772-2026. A ficha museológica (técnica,
aquisição, registro) continua no [Acervo CAL](https://www.acervocal.unb.br/).

No ar em: https://museuvirtualcal.vercel.app/

O site é HTML, CSS e JavaScript, sem framework e sem etapa de build, para
permanecer legível. Não abra o `index.html` direto do disco (`file://`): o
catálogo e os modelos só carregam por HTTP.

## Como abrir

Na pasta do projeto (precisa do Node instalado):

```bash
node ferramentas/servidor.mjs
```

Depois abra `http://localhost:3000`. Qualquer servidor estático também serve
(`npx --yes serve .`, Live Server do VS Code), mas só o `servidor.mjs` salva
as miniaturas geradas por `ferramentas/posters.html`.

## Páginas

| Página | O que é |
|---|---|
| `index.html` | Início: obra em destaque girando, quantas obras já estão no site, obras recentes e o projeto |
| `obras.html` | Grade de obras com busca, filtros e ordenação (o estado fica no endereço) |
| `obra.html?id=cal-0607` | Uma obra: visualizador 3D, cubo de vistas, ficha e obra anterior/próxima |
| `museu.html` | Museu virtual: sala 3D inspirada nas salas da CAL, obras para examinar de perto, percurso de obra em obra |
| `sobre.html` | Sobre o processo: as etapas, do escaneamento ao site, com a moringa em 3D mudando conforme a rolagem |
| `404.html` | Página de endereço que não existe, com links para a galeria e o início |

## Mapa da pasta

| Caminho | O que é |
|---|---|
| `css/tokens.css` | Cores, fonte e medidas da CAL |
| `css/base.css` | Reset, tipografia, botões |
| `css/layout.css` | Cabeçalho, menu, seções, rodapé |
| `css/galeria.css` | Cartões de obra, busca e filtros |
| `css/inicio.css` | Página inicial |
| `css/viewer.css` | Página da obra: palco 3D, cubo e ficha |
| `css/museu.css` | Museu virtual: interface por cima do 3D |
| `css/sobre.css` | Página Sobre: etapas e palco 3D |
| `js/data.js` | Lê `data/obras.json` e formata os dados |
| `js/navegacao.js` | Menu do celular (todas as páginas) |
| `js/cartoes.js` | Monta o cartão de uma obra |
| `js/inicio.js` | Página inicial |
| `js/galeria.js` | Página Obras: busca, filtros, ordenação |
| `js/obra.js` | Página da obra: ficha e navegação |
| `js/viewer.js` | Carrega o `.glb`, câmera e cubo |
| `js/downloads.js` | Página da obra: janela "Baixar modelo 3D" (qualidade e formato) |
| `js/museu.js` | Museu virtual: renderizador e interface (entrada, visita sem cabeçalho, ficha) |
| `js/museu-sala.js` | Museu virtual: salas por coleção, pedestais, spots, textos e obras (three.js) |
| `js/museu-luz.js` | Museu virtual: luz dos spots, sombras e cantos calculados nos shaders |
| `js/museu-navegacao.js` | Museu virtual: câmera, mouse, toque e teclado |
| `js/museu-contorno.js` | Museu virtual: contorno da obra sob o mouse |
| `js/sobre.js` | Página Sobre: rolagem, etapas e botões |
| `js/sobre-cena.js` | Página Sobre: a moringa em cada etapa (three.js) |
| `js/sobre-fotogrametria.js` | Página Sobre: o Cangaceiro e o caminho do vídeo da fotogrametria (three.js) |
| `js/fotos.js` | Visor de fotos em tela inteira (bastidores da página Sobre) |
| `data/obras.json` | Obras visíveis no site |
| `data/LEIA-ME.md` | Como cadastrar uma obra |
| `models/` | Uma pasta por obra: `modelo.glb` e `poster.webp` |
| `img/processo/` | Fotos da equipe usadas na página Sobre |
| `ferramentas/` | Scripts de preparo (não fazem parte do site) |

Cada arquivo em `css/` e `js/` começa com um comentário dizendo o que
ele faz e o que ele **não** faz.

## Como incluir uma obra

No Claude Code, `/nova-obra CAL.0000 <caminho do .glb>` faz todos os passos abaixo e só pergunta qual
é a frente da peça e se pode publicar. À mão:

1. Exporte o `.glb` do Blender para `models/cal-<número>/modelo.glb`.
2. Otimize: `node ferramentas/otimizar-glb.mjs models/cal-<número>/modelo.glb`
   (detalhes e instalação em `models/LEIA-ME.md`).
3. Acrescente `{ "id": "cal-<número>", "modelo": "...", "frente": 0 }` em
   `data/obras.json` e rode `node ferramentas/sincronizar-acervo.mjs` para trazer
   título, procedência etc. do Acervo CAL e as medidas do modelo.
4. Escolha a `frente`: `node ferramentas/navegador.mjs vistas cal-<número>` gera uma imagem com 8 ângulos.
5. Gere a miniatura: `node ferramentas/navegador.mjs poster cal-<número>` (ou, com o servidor ligado,
   abra `http://localhost:3000/ferramentas/posters.html?id=cal-<número>`).
6. Confira: `node ferramentas/navegador.mjs conferir cal-<número>` abre a página da obra e o museu,
   mede o modelo e salva imagens numa pasta temporária.

Detalhes dos campos em `data/LEIA-ME.md`.

### Obras da fotogrametria (KIRI Engine)

O modelo do KIRI vem sem tamanho real e com a sombra das fotos na textura. Depois de importar o `.obj`
no Blender e deixar a peça em pé, de frente, salve o `.blend` e rode (altura em cm):

```bash
blender -b CAL.0630.blend --python ferramentas/ajustar-fotogrametria.py -- <pasta de saída> 53 --alvo 60
```

Ele dá a altura real, fecha furinhos, reduz para 200 mil faces e clareia o lado que ficou na sombra.
Opções: `--matiz 220` usa só um tom como referência (220 = azul; útil quando a peça tem uma cor
principal), `--fundo` troca a base manchada pela cor da peça, `--alvo 60` clareia menos (padrão 80).
Saem `modelo.glb` (siga do passo 2 acima), o `.blend` ajustado e a textura. Confira sempre as costas.

## Downloads em alta resolução

Os arquivos para baixar (GLB, OBJ e STL, em qualidade alta e leve) são pesados demais para o
repositório: ficam no GitHub Releases, um release por obra (`modelos-cal-<número>`), sob a licença
CC BY-NC 4.0.

1. No Creality Scan, exporte a malha **sem simplificar** (no máximo 20 milhões de faces) com outro nome,
   ex.: `CAL.<número>-alta.obj` (com o mesmo nome, o `.obj` e a textura do site seriam sobrescritos).
2. No Blender, abra o `.blend` do site e importe o `-alta.obj` com as mesmas opções de antes (eixo para
   cima: Z). Selecione a malha nova e depois a do site (por último); no campo Rotação da malha do site,
   botão direito → "Copy All to Selected". Apague a malha do site e salve como `CAL.<número>-alta.blend`.
   A posição não importa (o script centraliza e apoia no chão). A rotação o script acerta sozinho,
   comparando com o modelo do site, desde que a malha venha do mesmo `.obj` do Creality.
   Obras sem o escaneamento completo (as do ExScan) usam o próprio `.blend` do site e saem numa só qualidade.
3. `node ferramentas/downloads.mjs cal-<número> <caminho>/CAL.<número>-alta.blend --enviar`
   gera os 6 arquivos (cerca de 5 minutos para 7 milhões de faces), envia para um release em rascunho
   e grava os tamanhos em `data/obras.json`. Sem `--enviar`, só gera os arquivos, para conferir.
   O script avisa se as medidas não baterem com as do site (malha diferente da do site) e iguala a cor da
   textura à do site (compara as duas num Chrome sem janela; `--sem-igualar-cor` desliga).
4. Publique o release **antes** de levar a mudança do `obras.json` para a `main`:
   `gh release edit modelos-cal-<número> --draft=false`.

Precisa do Blender instalado (o script acha a versão mais nova em `C:/Program Files/Blender Foundation`;
outro caminho com `BLENDER=...`) e do `gh` com login feito.

## Como publicar

A Vercel (projeto `museuvirtualcal`, ligado a este repositório) publica a branch `main` em
https://museuvirtualcal.vercel.app/ a cada push, em cerca de 1 minuto. Cada branch enviada ao GitHub ganha
um link de prévia próprio. Mudanças maiores entram por uma branch separada e só vão para a `main` depois
de testadas. Arquivos fora do site (`.claude/`, `ferramentas/`) ficam de fora pelo `.vercelignore`.

O endereço antigo (https://lucas-balduino.github.io/Acervo-CAL/) continua no GitHub Pages só para levar
quem abre um link antigo à mesma página na Vercel (um script no `<head>` de cada página).

## Licença

- **Código** (HTML, CSS, JavaScript e `ferramentas/`): licença MIT, em [`LICENSE`](LICENSE).
- **Modelos 3D das obras** (pasta `models/` e os arquivos para baixar nos releases):
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.pt_BR).
- As obras, os dados das fichas (do acervo da CAL), as fotos e as marcas da UnB e da CAL não entram
  na licença do código: os direitos continuam com os seus titulares.
