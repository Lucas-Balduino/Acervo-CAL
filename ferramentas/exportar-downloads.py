"""
exportar-downloads.py — roda dentro do Blender, chamado por ferramentas/downloads.mjs (não rode à mão).
Abre o .blend de uma obra e gera os arquivos de download em duas qualidades:
  - alta: a malha como está no .blend (todo o detalhe);
  - leve: a mesma malha simplificada para N faces (modificador Decimate), com a textura limitada a M px.
    Se a malha já tem N faces ou menos (ex.: obras do ExScan, só com o modelo do site), sai uma só
    qualidade, "unica".
Cada qualidade sai em GLB (metros, com textura), OBJ (milímetros, com .mtl e textura) e STL (milímetros,
sem cor), cada formato num .zip com um LEIA-ME.txt (licença e como citar). A peça sai virada como o
modelo do site (se o .blend estiver girado diferente, o script corrige), apoiada no chão e centrada.
No fim grava manifesto.json com faces e tamanhos.

Não salva o .blend (tudo o que muda fica só na memória) e não mexe no material. A textura recebe a curva
de cor que downloads.mjs mede (para a peça ter a mesma cor do site) e só é reduzida na versão leve, quando
passa do limite. No modo "comparar", exporta só um comparar.glb leve, para essa medição.

Uso (feito pelo downloads.mjs):
  blender -b --factory-startup obra.blend --python-exit-code 1 --python exportar-downloads.py -- <pasta> <dados.json>
"""

import json
import os
import shutil
import sys
import zipfile

import bpy
import numpy as np
from mathutils import Matrix

LIMITE_GITHUB = 2 * 1024**3  # cada arquivo de um release do GitHub precisa ter menos de 2 GiB
NOMES = {"alta": "Alta resolução", "leve": "Leve", "unica": "Única"}
FACES_DA_COMPARACAO = 300_000  # modo "comparar": .glb leve só para medir a cor


def avisar(texto):
    print(f"[downloads] {texto}", flush=True)


def mil(numero):
    """216730 → "216.730" """
    return f"{numero:,}".replace(",", ".")


def triangulos(malhas):
    total = 0
    for o in malhas:
        o.data.calc_loop_triangles()
        total += len(o.data.loop_triangles)
    return total


def caixa(malhas):
    """Menor e maior ponto de todas as malhas (coordenadas do mundo, depois de aplicar as transformações)."""
    pontos = []
    for o in malhas:
        co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        pontos.append(co.reshape(-1, 3))
    todos = np.concatenate(pontos)
    return todos.min(axis=0), todos.max(axis=0)


def selecionar(malhas):
    # No Blender 5, objetos recém-apagados (os do modelo do site) ainda aparecem como None na lista.
    for o in bpy.context.view_layer.objects:
        if o is not None:
            o.select_set(False)
    for o in malhas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = malhas[0]


def imagens_usadas(malhas):
    vistas = {}
    for o in malhas:
        for slot in o.material_slots:
            mat = slot.material
            if not (mat and mat.use_nodes):
                continue
            for no in mat.node_tree.nodes:
                if no.bl_idname == "ShaderNodeTexImage" and no.image:
                    vistas[no.image.name] = no.image
    return list(vistas.values())


def preparar_imagens(malhas, pasta):
    """Garante que cada textura exista como arquivo (o OBJ copia o arquivo, não a imagem da memória)."""
    for img in imagens_usadas(malhas):
        caminho = bpy.path.abspath(img.filepath) if img.filepath else ""
        if img.packed_file or not os.path.isfile(caminho):
            nome = bpy.path.clean_name(img.name) + (".jpg" if img.file_format == "JPEG" else ".png")
            img.filepath_raw = os.path.join(pasta, nome)
            img.save()
            # No Blender 5, a imagem continua embutida depois de salva, e o OBJ não copia imagem embutida:
            # os materiais passam a usar a cópia salva, aberta do arquivo.
            if img.packed_file:
                externa = bpy.data.images.load(img.filepath_raw)
                externa.colorspace_settings.name = img.colorspace_settings.name
                trocar_imagem(malhas, img, externa)
            avisar(f"textura {img.name} salva fora do .blend para exportar")


def trocar_imagem(malhas, antiga, nova):
    for o in malhas:
        for slot in o.material_slots:
            if slot.material and slot.material.use_nodes:
                for no in slot.material.node_tree.nodes:
                    if no.bl_idname == "ShaderNodeTexImage" and no.image == antiga:
                        no.image = nova


def limitar_texturas(malhas, maximo, pasta):
    for img in imagens_usadas(malhas):
        w, h = img.size
        if max(w, h) <= maximo:
            continue
        fator = maximo / max(w, h)
        img.scale(max(1, round(w * fator)), max(1, round(h * fator)))
        extensao = ".jpg" if img.file_format == "JPEG" else ".png"
        img.filepath_raw = os.path.join(pasta, os.path.splitext(bpy.path.basename(img.filepath))[0] + "-leve" + extensao)
        img.save()
        avisar(f"textura {img.name}: {w}×{h} → {img.size[0]}×{img.size[1]} px (versão leve)")


def aplicar_curva(malhas, curva, pasta):
    """
    Passa cada canal da textura pela curva de cor (256 valores de 0 a 1, medida por igualar-cor.mjs), para a
    peça baixada ter a mesma cor da exibida no site. Só na memória e numa cópia em `pasta`.
    """
    entrada = np.linspace(0.0, 1.0, 256)
    for img in imagens_usadas(malhas):
        canais = img.channels
        px = np.empty(img.size[0] * img.size[1] * canais, dtype=np.float32)
        img.pixels.foreach_get(px)
        for c in range(min(3, canais)):
            px[c::canais] = np.interp(px[c::canais], entrada, curva[c])
        img.pixels.foreach_set(px)
        extensao = ".jpg" if img.file_format == "JPEG" else ".png"
        img.filepath_raw = os.path.join(pasta, os.path.splitext(bpy.path.basename(img.filepath))[0] + "-cor" + extensao)
        img.save()
        avisar(f"textura {img.name}: cor igualada à do site")


def simplificar(malhas, alvo, total):
    for o in malhas:
        bpy.context.view_layer.objects.active = o
        mod = o.modifiers.new("Simplificar", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = alvo / total
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)


def tamanho_da_textura(malhas):
    tamanhos = [list(img.size) for img in imagens_usadas(malhas)]
    return max(tamanhos, key=lambda s: s[0] * s[1]) if tamanhos else None


def leia_me(dados, nivel, formato, faces, dimensoes):
    unidade = "metros" if formato == "glb" else "milímetros"
    eixo = "Z" if formato == "stl" else "Y"
    cor = "sem cor (só a forma)" if formato == "stl" else "com a textura (cor) do escaneamento"
    linhas = [
        f"{dados['titulo']} ({dados['registro']})",
        "Casa da Cultura da América Latina (CAL) – Universidade de Brasília",
        "Modelo 3D do projeto de extensão Gêmeos Digitais CAL",
        "",
        f"Qualidade: {NOMES[nivel]} – {mil(faces)} faces",
        f"Formato: {formato.upper()}, {cor}",
        f"Unidade: {unidade}. Medidas da peça (L × A × P): {dimensoes}.",
        f"A peça está na mesma posição do site, apoiada no chão e centrada (eixo {eixo} para cima).",
        "",
        "Licença: Creative Commons Atribuição-NãoComercial 4.0 Internacional (CC BY-NC 4.0)",
        "https://creativecommons.org/licenses/by-nc/4.0/deed.pt-br",
        "Você pode copiar, estudar, imprimir e adaptar este modelo, desde que cite a fonte",
        "e não o use para fins comerciais.",
        "",
        "Como citar:",
        dados["citacao"],
        "",
        f"Página da obra: {dados['site']}",
        "",
    ]
    return "\r\n".join(linhas)


def compactar(destino, pasta, leia):
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for nome in sorted(os.listdir(pasta)):
            zf.write(os.path.join(pasta, nome), nome)
        zf.writestr("LEIA-ME.txt", leia.encode("utf-8"))
    return os.path.getsize(destino)


def exportar(nivel, malhas, dados, saida, dimensoes):
    faces = triangulos(malhas)
    resultado = {"faces": faces, "textura": tamanho_da_textura(malhas)}
    base = f"{dados['id']}-{nivel}"
    for formato in ("glb", "obj", "stl"):
        temporaria = os.path.join(saida, f"tmp-{nivel}-{formato}")
        shutil.rmtree(temporaria, ignore_errors=True)
        os.makedirs(temporaria)
        arquivo = os.path.join(temporaria, f"{base}.{formato}")
        selecionar(malhas)
        if formato == "glb":
            bpy.ops.export_scene.gltf(
                filepath=arquivo, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                export_draco_mesh_compression_enable=False, export_image_format="AUTO",
                export_cameras=False, export_lights=False, export_animations=False,
            )
        elif formato == "obj":
            bpy.ops.wm.obj_export(
                filepath=arquivo, export_selected_objects=True, global_scale=1000.0,
                forward_axis="NEGATIVE_Z", up_axis="Y", export_uv=True, export_normals=True,
                export_materials=True, path_mode="COPY", apply_modifiers=True,
            )
        else:
            bpy.ops.wm.stl_export(
                filepath=arquivo, export_selected_objects=True, global_scale=1000.0,
                forward_axis="Y", up_axis="Z", ascii_format=False, apply_modifiers=True,
            )
        zip_destino = os.path.join(saida, f"{base}-{formato}.zip")
        bytes_zip = compactar(zip_destino, temporaria, leia_me(dados, nivel, formato, faces, dimensoes))
        shutil.rmtree(temporaria, ignore_errors=True)
        if bytes_zip >= LIMITE_GITHUB:
            raise SystemExit(f"{os.path.basename(zip_destino)} tem {bytes_zip / 1024**3:.2f} GiB: passa do limite de 2 GiB do GitHub. Simplifique a malha.")
        resultado[formato] = bytes_zip
        avisar(f"{os.path.basename(zip_destino)}: {bytes_zip / 1024**2:.1f} MB")
    return resultado


def giro_ate_o_site(malhas, modelo_site):
    """
    Rotação que leva a peça do .blend à mesma orientação do modelo do site (models/<id>/modelo.glb).
    Compara a rotação do objeto no .blend com a do nó no .glb, que guardam a mesma malha do scanner
    (só deslocada e em outra escala). Assim o download sai virado como no site mesmo que o .blend
    tenha sido girado depois. Devolve None se não houver modelo do site ou se a diferença for mínima.
    """
    if not modelo_site or not os.path.exists(modelo_site):
        return None
    rotacao_blend = malhas[0].matrix_world.to_3x3().normalized()
    antes = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=modelo_site)
    except Exception as erro:  # sem Draco, por exemplo
        avisar(f"não consegui abrir o modelo do site para comparar a rotação ({erro})")
        return None
    novos = [o for o in bpy.data.objects if o not in antes]
    malhas_site = [o for o in novos if o.type == "MESH"]
    rotacao_site = malhas_site[0].matrix_world.to_3x3().normalized() if malhas_site else None
    for o in novos:
        bpy.data.objects.remove(o, do_unlink=True)
    if rotacao_site is None:
        return None
    giro = rotacao_site @ rotacao_blend.inverted()
    graus = np.degrees(giro.to_quaternion().angle)
    if graus < 0.2:
        avisar("rotação igual à do modelo do site")
        return None
    avisar(f"girada {graus:.1f}° para ficar como o modelo do site")
    return giro


def principal():
    saida, arquivo_dados = sys.argv[sys.argv.index("--") + 1:]
    with open(arquivo_dados, encoding="utf-8") as f:
        dados = json.load(f)

    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    malhas = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get() and not o.hide_render]
    if not malhas:
        raise SystemExit("Nenhuma malha visível no .blend.")
    avisar(f"malhas: {', '.join(o.name for o in malhas)}")

    giro = giro_ate_o_site(malhas, dados.get("modeloSite"))

    # Aplica modificadores e transformações (só na memória) para medir e exportar a forma final.
    selecionar(malhas)
    bpy.ops.object.make_single_user(object=True, obdata=True)
    for o in malhas:
        bpy.context.view_layer.objects.active = o
        for mod in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    selecionar(malhas)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if giro is not None:
        for o in malhas:
            o.data.transform(giro.to_4x4())
            o.data.update()

    # O scanner exporta em milímetros; o .blend fica nessa escala (centenas de unidades).
    minimo, maximo = caixa(malhas)
    em_mm = float((maximo - minimo).max()) > 10
    metros = 0.001 if em_mm else 1.0
    centro = (minimo + maximo) / 2
    ajuste = Matrix.Scale(metros, 4) @ Matrix.Translation((-centro[0], -centro[1], -minimo[2]))
    for o in malhas:
        o.data.transform(ajuste)
        o.data.update()
    minimo, maximo = caixa(malhas)
    l, p, a = (round(float(x), 1) for x in (maximo - minimo) * 100)
    dimensoes = f"{l:.1f} × {a:.1f} × {p:.1f} cm".replace(".", ",")
    avisar(f"escala do .blend: {'milímetros' if em_mm else 'metros'}; medidas {dimensoes}")

    pasta_texturas = os.path.join(saida, "tmp-texturas")
    os.makedirs(pasta_texturas, exist_ok=True)
    preparar_imagens(malhas, pasta_texturas)
    if dados.get("curvaDeCor"):
        aplicar_curva(malhas, dados["curvaDeCor"], pasta_texturas)

    total = triangulos(malhas)
    if dados.get("modo") == "comparar":
        # Só um .glb leve, para downloads.mjs comparar a cor com a do site.
        if total > FACES_DA_COMPARACAO:
            simplificar(malhas, FACES_DA_COMPARACAO, total)
        limitar_texturas(malhas, 2048, pasta_texturas)
        selecionar(malhas)
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(saida, "comparar.glb"), export_format="GLB", use_selection=True,
            export_apply=True, export_yup=True, export_draco_mesh_compression_enable=False,
            export_image_format="AUTO", export_cameras=False, export_lights=False, export_animations=False,
        )
        shutil.rmtree(pasta_texturas, ignore_errors=True)
        avisar("pronto")
        return

    manifesto = {"id": dados["id"], "medidas": {"largura": l, "altura": a, "profundidade": p}}
    alvo = int(dados["facesLeve"])
    if alvo >= total:
        avisar(f"a malha tem {mil(total)} faces (até {mil(alvo)}): uma só qualidade, sem versão leve")
        manifesto["unica"] = exportar("unica", malhas, dados, saida, dimensoes)
    else:
        manifesto["alta"] = exportar("alta", malhas, dados, saida, dimensoes)
        avisar(f"simplificando {mil(total)} → {mil(alvo)} faces…")
        simplificar(malhas, alvo, total)
        limitar_texturas(malhas, int(dados["texturaLeve"]), pasta_texturas)
        manifesto["leve"] = exportar("leve", malhas, dados, saida, dimensoes)

    shutil.rmtree(pasta_texturas, ignore_errors=True)
    with open(os.path.join(saida, "manifesto.json"), "w", encoding="utf-8") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)
    avisar("pronto")


principal()
