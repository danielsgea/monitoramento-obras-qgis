"""Cria a estrutura completa do projeto de monitoramento de obras no QGIS,
usando Planilha_Coleta_Mapeamento_QGIS.xlsx como modelo.

Uso no QGIS (3.34 ou superior): Complementos > Terminal Python > Mostrar editor
> abrir este arquivo > Executar.
"""
import glob
import os
import shutil

from osgeo import gdal, ogr, osr
from qgis.core import (
    Qgis, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsDefaultValue, QgsEditorWidgetSetup, QgsLayoutItemLabel, QgsLayoutItemLegend,
    QgsLayoutItemMap, QgsLayoutItemPage, QgsLayoutItemScaleBar, QgsLayoutPoint,
    QgsLayoutSize, QgsPrintLayout, QgsProject, QgsRasterLayer, QgsReadWriteContext,
    QgsRectangle, QgsRendererCategory, QgsSymbol, QgsVectorLayer,
)
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtWidgets import QMessageBox

gdal.UseExceptions()

# ---------------------------------------------------------------- nomes e caminhos
PASTA_BASE = os.environ.get(
    "QGIS_MONITORAMENTO_ROOT",
    r"G:\Drives compartilhados\Engenharia\10 - Monitoramento de infraestrutura",
)
PREFIXO = "OBR-2026-000-MOB"
NOME_PROJETO = f"{PREFIXO}-monitoramento-obras"

RAIZ = os.path.join(PASTA_BASE, NOME_PROJETO)
DIR_BASE_CARTO = os.path.join(RAIZ, f"{PREFIXO}-base-cartografica")
DIR_BANCO = os.path.join(RAIZ, f"{PREFIXO}-banco-dados")
DIR_PLANILHAS = os.path.join(RAIZ, f"{PREFIXO}-planilhas-coleta")
DIR_ANEXOS = os.path.join(RAIZ, f"{PREFIXO}-anexos-fotos")
DIR_SIMBOLOGIA = os.path.join(RAIZ, f"{PREFIXO}-simbologia-layouts")

PASTAS = [
    RAIZ, DIR_BASE_CARTO, DIR_BANCO, DIR_PLANILHAS, DIR_ANEXOS,
    os.path.join(DIR_ANEXOS, "OB-001"),
    os.path.join(DIR_ANEXOS, "EQ-001"),
    DIR_SIMBOLOGIA,
]

BANCO = os.path.join(DIR_BANCO, f"{PREFIXO}-banco-obras.gpkg")
PLANILHA_ORIGEM = os.path.join(PASTA_BASE, "Planilha_Coleta_Mapeamento_QGIS_2.xlsx")
CAMINHO_SCRIPT = globals().get("__file__", os.getcwd())
PLANILHA_MODELO = os.path.join(
    os.path.dirname(os.path.abspath(CAMINHO_SCRIPT)),
    "Planilha_Coleta_Mapeamento_QGIS.xlsx",
)
PLANILHA_DESTINO = os.path.join(DIR_PLANILHAS, f"{PREFIXO}-planilha-coleta.xlsx")
PRANCHA = os.path.join(DIR_SIMBOLOGIA, f"{PREFIXO}-modelo-prancha.qpt")
PROJETO = os.path.join(RAIZ, f"{NOME_PROJETO}.qgz")

# Extensão padrão de fallback em SIRGAS 2000 / UTM 24S (ajuste ao município)
EXTENSAO_PADRAO = QgsRectangle(540000, 9190000, 580000, 9230000)

# ---------------------------------------------------------------- listas exatas (aba LISTAS)
T, R, I, D = ogr.OFTString, ogr.OFTReal, ogr.OFTInteger, ogr.OFTDate

TIPO_OBRA = [
    "Edificação",
    "Pavimentação",
    "Drenagem",
    "Praça / Parque",
    "Saneamento",
    "Iluminação pública",
    "Reforma / Manutenção",
    "Outro",
]

FONTE_RECURSO = [
    "Recurso próprio",
    "Convênio",
    "Financiamento",
    "Emenda parlamentar",
    "Outro",
]

STATUS_OBRA_CORES = {
    "Planejada": "#9e9e9e",     # cinza
    "Em licitação": "#1e88e5",  # azul
    "Em execução": "#fb8c00",   # laranja
    "Paralisada": "#e53935",    # vermelho
    "Concluída": "#43a047",     # verde
    "Cancelada": "#212121",     # preto
}

TIPO_EQUIPAMENTO = [
    "Escola",
    "Unidade de saúde",
    "Praça",
    "Prédio público",
    "Quadra / ginásio",
    "Mercado / feira",
    "Cemitério",
    "Outro",
]

ESTADO_CONSERVACAO_CORES = {
    "Bom": "#43a047",           # verde
    "Regular": "#fdd835",       # amarelo
    "Ruim": "#fb8c00",          # laranja
    "Crítico": "#e53935",       # vermelho
}

SIM_NAO = ["Sim", "Não"]

# ---------------------------------------------------------------- campos exatos (abas OBRAS e EQUIPAMENTOS)
# Formato: (nome_campo, tipo_ogr, tamanho, obrigatorio)
OBRAS = [
    ("id_obra", T, 15, True),                        # A: ID *
    ("nome_obra", T, 150, True),                     # B: Nome da obra *
    ("tipo_obra", T, 40, True),                      # C: Tipo de obra *
    ("bairro_distrito", T, 80, True),                # E: Bairro / distrito / localidade *
    ("endereco_trecho", T, 200, False),              # F: Endereço / trecho / ponto de referência
    ("latitude", R, 0, False),                       # G: Latitude (calculada automaticamente)
    ("longitude", R, 0, False),                      # H: Longitude (calculada automaticamente)
    ("num_contrato", T, 30, False),                  # I: Nº do contrato (opcional)
    ("num_processo_sei", T, 35, False),              # J: Nº do processo (SEI)
    ("empresa_contratada", T, 120, True),            # K: Empresa contratada *
    ("valor_contratado", R, 0, True),                # L: Valor contratado (R$) *
    ("valor_aditivos", R, 0, False),                 # M: Valor dos aditivos (R$)
    ("fonte_recurso", T, 30, False),                 # O: Fonte de recurso
    ("num_convenio", T, 40, False),                  # P: Nº do convênio / contrato de repasse
    ("data_os", D, 0, False),                        # Q: Data da ordem de serviço
    ("prazo_execucao_dias", I, 0, False),            # R: Prazo de execução (dias corridos)
    ("valor_medido", R, 0, False),                   # T: Valor medido acumulado (R$)
    ("exec_fisica", R, 0, False),                    # V: % execução física (0 a 1)
    ("status", T, 25, True),                         # W: Status *
    ("fiscal_responsavel", T, 80, False),            # Y: Fiscal responsável
    ("link_pasta_drive", T, 254, False),             # Z: Link da pasta (Drive)
    ("data_ultima_atualizacao", D, 0, True),         # AA: Data da última atualização *
    ("observacoes", T, 254, False),                  # AB: Observações
]

EQUIPAMENTOS = [
    ("id_equipamento", T, 15, True),                 # A: ID *
    ("nome_equipamento", T, 150, True),              # B: Nome do equipamento *
    ("tipo_equipamento", T, 40, True),               # C: Tipo *
    ("bairro_distrito", T, 80, True),                # E: Bairro / distrito / localidade *
    ("endereco", T, 200, False),                     # F: Endereço / ponto de referência
    ("latitude", R, 0, False),                       # G: Latitude (calculada automaticamente)
    ("longitude", R, 0, False),                      # H: Longitude (calculada automaticamente)
    ("secretaria_responsavel", T, 80, False),        # I: Secretaria / órgão responsável
    ("estado_conservacao", T, 20, False),            # J: Estado de conservação
    ("necessita_intervencao", T, 5, False),          # K: Necessita de intervenção?
    ("data_ultima_vistoria", D, 0, False),           # L: Data da última vistoria
    ("link_pasta_fotos", T, 254, False),             # M: Link da pasta ou das fotos
    ("observacoes", T, 254, False),                  # N: Observações
]

DEFAULT_ZERO = {
    "valor_contratado", "valor_aditivos", "prazo_execucao_dias",
    "valor_medido", "exec_fisica",
}

CAMADAS_OBRAS = [
    ("obras_ponto", "Ponto", ogr.wkbPoint),
    ("obras_linha", "Linha", ogr.wkbMultiLineString),
    ("obras_poligono", "Polígono", ogr.wkbMultiPolygon),
]

CAMADAS_EQUIP = [
    ("equipamentos_ponto", "Ponto", ogr.wkbPoint),
    ("equipamentos_linha", "Linha", ogr.wkbMultiLineString),
    ("equipamentos_poligono", "Polígono", ogr.wkbMultiPolygon),
]

VISAO_OBRAS = "vw_consolidado_obras"
VISAO_EQUIP = "vw_consolidado_equipamentos"


def registrar_visoes(ds):
    for visao in (VISAO_OBRAS, VISAO_EQUIP):
        ds.ExecuteSQL(
            "INSERT OR IGNORE INTO gpkg_contents "
            "(table_name, data_type, identifier) "
            f"SELECT '{visao}', 'attributes', '{visao}' "
            "WHERE EXISTS ("
            "SELECT 1 FROM sqlite_master "
            f"WHERE type = 'view' AND name = '{visao}'"
            ")"
        )


# ---------------------------------------------------------------- visões SQL (cálculos da planilha)
def sql_visao_obras():
    partes = []
    for ordem, (tabela, rotulo, _) in enumerate(CAMADAS_OBRAS, 1):
        data_iso = (
            "CASE WHEN typeof(data_os) = 'text' AND data_os LIKE '__/__/____' "
            "THEN substr(data_os,7,4)||'-'||substr(data_os,4,2)||'-'||substr(data_os,1,2) "
            "ELSE COALESCE(CAST(data_os AS TEXT), NULL) END"
        )
        valor_total = "(COALESCE(valor_contratado, 0) + COALESCE(valor_aditivos, 0))"
        data_prev = f"DATE({data_iso}, '+' || COALESCE(prazo_execucao_dias, 0) || ' days')"
        partes.append(f"""
        SELECT fid * 10 + {ordem} AS fid,
               id_obra,
               nome_obra,
               tipo_obra,
               '{rotulo}' AS tipo_geometria,
               bairro_distrito,
               endereco_trecho,
               latitude,
               longitude,
               num_contrato,
               num_processo_sei,
               empresa_contratada,
               COALESCE(valor_contratado, 0) AS valor_contratado,
               COALESCE(valor_aditivos, 0) AS valor_aditivos,
               {valor_total} AS valor_total_atualizado,
               fonte_recurso,
               num_convenio,
               data_os,
               prazo_execucao_dias,
               CASE WHEN data_os IS NOT NULL AND prazo_execucao_dias IS NOT NULL
                    THEN {data_prev} ELSE NULL END AS data_prevista_termino,
               COALESCE(valor_medido, 0) AS valor_medido,
               ROUND(CASE WHEN {valor_total} > 0
                          THEN COALESCE(valor_medido, 0) / {valor_total}
                          ELSE 0 END, 4) AS exec_financeira,
               exec_fisica,
               status,
               CASE WHEN data_os IS NULL OR prazo_execucao_dias IS NULL
                         OR status IN ('Concluída', 'Cancelada') THEN ''
                    WHEN DATE('now') > {data_prev} THEN 'Prazo vencido'
                    ELSE 'No prazo' END AS alerta_prazo,
               fiscal_responsavel,
               link_pasta_drive,
               data_ultima_atualizacao,
               observacoes
        FROM {tabela}""")
    return f"CREATE VIEW {VISAO_OBRAS} AS" + " UNION ALL ".join(partes)


def sql_visao_equipamentos():
    partes = []
    for ordem, (tabela, rotulo, _) in enumerate(CAMADAS_EQUIP, 1):
        partes.append(f"""
        SELECT fid * 10 + {ordem} AS fid,
               id_equipamento,
               nome_equipamento,
               tipo_equipamento,
               '{rotulo}' AS tipo_geometria,
               bairro_distrito,
               endereco,
               latitude,
               longitude,
               secretaria_responsavel,
               estado_conservacao,
               necessita_intervencao,
               data_ultima_vistoria,
               link_pasta_fotos,
               observacoes
        FROM {tabela}""")
    return f"CREATE VIEW {VISAO_EQUIP} AS" + " UNION ALL ".join(partes)


# ---------------------------------------------------------------- criação do banco
def criar_banco():
    ds = gdal.GetDriverByName("GPKG").Create(BANCO, 0, 0, 0, gdal.GDT_Unknown)
    src = osr.SpatialReference()
    src.ImportFromEPSG(31984)

    dominios = {
        "dom_tipo_obra": ("Tipo de obra", TIPO_OBRA),
        "dom_fonte_recurso": ("Fonte de recurso", FONTE_RECURSO),
        "dom_status_obra": ("Status da obra", list(STATUS_OBRA_CORES.keys())),
        "dom_tipo_equipamento": ("Tipo de equipamento", TIPO_EQUIPAMENTO),
        "dom_estado_conservacao": ("Estado de conservação", list(ESTADO_CONSERVACAO_CORES.keys())),
        "dom_sim_nao": ("Sim / Não", SIM_NAO),
    }

    mapa_dominios = {
        "tipo_obra": "dom_tipo_obra",
        "fonte_recurso": "dom_fonte_recurso",
        "status": "dom_status_obra",
        "tipo_equipamento": "dom_tipo_equipamento",
        "estado_conservacao": "dom_estado_conservacao",
        "necessita_intervencao": "dom_sim_nao",
    }

    for nome_dom, (desc, valores) in dominios.items():
        ds.AddFieldDomain(ogr.CreateCodedFieldDomain(
            nome_dom, desc, T, ogr.OFSTNone, {v: v for v in valores}))

    todas_camadas = (
        [(n, g, OBRAS, "id_obra") for n, _, g in CAMADAS_OBRAS]
        + [(n, g, EQUIPAMENTOS, "id_equipamento") for n, _, g in CAMADAS_EQUIP]
    )

    for nome, geometria, campos, chave in todas_camadas:
        camada = ds.CreateLayer(nome, src, geometria, ["GEOMETRY_NAME=geom", "FID=fid"])
        for campo, tipo, tamanho, obrigatorio in campos:
            f = ogr.FieldDefn(campo, tipo)
            if tamanho:
                f.SetWidth(tamanho)
            f.SetNullable(not obrigatorio)
            f.SetUnique(campo == chave)
            if campo in DEFAULT_ZERO:
                f.SetDefault("0")
            if campo in mapa_dominios:
                f.SetDomainName(mapa_dominios[campo])
            camada.CreateField(f)

    ds.ExecuteSQL(sql_visao_obras())
    ds.ExecuteSQL(sql_visao_equipamentos())
    registrar_visoes(ds)

    camada = None
    ds = None


def registrar_visoes_banco_existente():
    ds = gdal.OpenEx(BANCO, gdal.OF_UPDATE | gdal.OF_VECTOR)
    if ds is None:
        raise RuntimeError("Não foi possível abrir o GeoPackage para atualização.")
    registrar_visoes(ds)
    ds = None


# ---------------------------------------------------------------- planilha
def preparar_planilha():
    for origem in (PLANILHA_ORIGEM, PLANILHA_MODELO):
        if os.path.exists(origem):
            shutil.copy2(origem, PLANILHA_DESTINO)
            return

    driver = gdal.GetDriverByName("XLSX")
    if driver is None:
        raise RuntimeError(
            "O driver GDAL XLSX não está disponível. "
            "Instale/ative o suporte a XLSX ou forneça uma planilha modelo."
        )

    ds = driver.Create(PLANILHA_DESTINO, 0, 0, 0, gdal.GDT_Unknown)
    for aba, campos in (("OBRAS", OBRAS), ("EQUIPAMENTOS", EQUIPAMENTOS)):
        camada = ds.CreateLayer(aba, None, ogr.wkbNone)
        for nome, _, _, _ in campos:
            camada.CreateField(ogr.FieldDefn(nome, T))
        camada.CreateFeature(ogr.Feature(camada.GetLayerDefn()))
    camada = None
    ds = None


# ---------------------------------------------------------------- projeto QGIS
def abrir(tabela):
    camada = QgsVectorLayer(f"{BANCO}|layername={tabela}", tabela, "ogr")
    if not camada.isValid():
        raise RuntimeError("Camada não carregou: " + tabela)
    return camada


def definir_widget(camada, campo, tipo, config):
    indice = camada.fields().indexOf(campo)
    if indice >= 0:
        camada.setEditorWidgetSetup(indice, QgsEditorWidgetSetup(tipo, config))


def configurar_coordenadas_automaticas(camada):
    """Configura valores padrão dinâmicos para latitude e longitude em graus decimais
    (SIRGAS 2000 / EPSG:4674) conforme o tipo de geometria da camada:
    - Ponto: próprio ponto
    - Linha: ponto inicial (start_point)
    - Polígono: centróide (centroid)
    """
    nome = camada.name()
    if nome.endswith("_ponto"):
        ponto_ref = "$geometry"
    elif nome.endswith("_linha"):
        ponto_ref = "start_point($geometry)"
    elif nome.endswith("_poligono"):
        ponto_ref = "centroid($geometry)"
    else:
        return

    geom_4674 = f"transform({ponto_ref}, @layer_crs, 'EPSG:4674')"
    expr_lat = f"round(y({geom_4674}), 6)"
    expr_lon = f"round(x({geom_4674}), 6)"

    idx_lat = camada.fields().indexOf("latitude")
    idx_lon = camada.fields().indexOf("longitude")
    if idx_lat >= 0:
        camada.setDefaultValueDefinition(idx_lat, QgsDefaultValue(expr_lat, True))
    if idx_lon >= 0:
        camada.setDefaultValueDefinition(idx_lon, QgsDefaultValue(expr_lon, True))


def configurar_formulario(camada):
    configurar_coordenadas_automaticas(camada)

    listas = {
        "tipo_obra": TIPO_OBRA,
        "fonte_recurso": FONTE_RECURSO,
        "status": list(STATUS_OBRA_CORES.keys()),
        "tipo_equipamento": TIPO_EQUIPAMENTO,
        "estado_conservacao": list(ESTADO_CONSERVACAO_CORES.keys()),
        "necessita_intervencao": SIM_NAO,
    }
    for campo, opcoes in listas.items():
        definir_widget(camada, campo, "ValueMap", {"map": [{v: v} for v in opcoes]})

    for campo_data in ("data_os", "data_ultima_atualizacao", "data_ultima_vistoria"):
        definir_widget(camada, campo_data, "DateTime", {
            "display_format": "dd/MM/yyyy",
            "field_format": "yyyy-MM-dd",
            "calendar_popup": True,
            "allow_null": True,
        })

    for campo_link in ("link_pasta_drive", "link_pasta_fotos"):
        definir_widget(camada, campo_link, "ExternalResource", {
            "StorageMode": 1,              # diretório / URL
            "DefaultRoot": DIR_ANEXOS,
            "FileWidget": True,
            "FileWidgetButton": True,
            "UseLink": True,
        })


def simbolizar_categorizado(camada, campo, mapa_cores):
    categorias = []
    for valor, cor in mapa_cores.items():
        simbolo = QgsSymbol.defaultSymbol(camada.geometryType())
        simbolo.setColor(QColor(cor))
        if camada.name().endswith("_linha"):
            simbolo.setWidth(1.0)
        categorias.append(QgsRendererCategory(valor, simbolo, valor))
    camada.setRenderer(QgsCategorizedSymbolRenderer(campo, categorias))


def salvar_estilo(camada):
    nome = f"{PREFIXO}-estilo-{camada.name().replace('_', '-')}"
    qml = os.path.join(DIR_SIMBOLOGIA, nome + ".qml")
    if not os.path.exists(qml):
        camada.saveNamedStyle(qml)
    camada.saveStyleToDatabase(
        f"estilo-{camada.name().replace('_', '-')}", "Estilo padrão do projeto", True, "")


def obter_extensao_mapa():
    padroes = ("*.shp", "*.gpkg", "*.tif", "*.tiff", "*.ecw", "*.img")
    projeto = QgsProject.instance()
    for padrao in padroes:
        arquivos = glob.glob(
            os.path.join(DIR_BASE_CARTO, "**", padrao),
            recursive=True,
        )
        for arquivo in arquivos:
            if padrao in ("*.tif", "*.tiff", "*.ecw", "*.img"):
                ref = QgsRasterLayer(arquivo, "ref", "gdal")
            else:
                ref = QgsVectorLayer(arquivo, "ref", "ogr")
            if ref.isValid() and ref.crs().isValid() and not ref.extent().isEmpty():
                transformacao = QgsCoordinateTransform(
                    ref.crs(), projeto.crs(), projeto
                )
                rect = transformacao.transformBoundingBox(ref.extent())
                rect.scale(1.05)
                return rect
    return EXTENSAO_PADRAO


def criar_prancha(projeto):
    mm = Qgis.LayoutUnit.Millimeters
    prancha = QgsPrintLayout(projeto)
    prancha.initializeDefaults()
    prancha.setName(f"{PREFIXO}-modelo-prancha")
    prancha.pageCollection().page(0).setPageSize("A3", QgsLayoutItemPage.Orientation.Landscape)

    def posicionar(item, x, y, largura=None, altura=None):
        prancha.addLayoutItem(item)
        item.attemptMove(QgsLayoutPoint(x, y, mm))
        if largura:
            item.attemptResize(QgsLayoutSize(largura, altura, mm))

    mapa = QgsLayoutItemMap(prancha)
    posicionar(mapa, 10, 25, 300, 262)
    mapa.setExtent(obter_extensao_mapa())
    mapa.setFrameEnabled(True)

    titulo = QgsLayoutItemLabel(prancha)
    titulo.setText(f"MONITORAMENTO DE OBRAS E EQUIPAMENTOS PÚBLICOS — {NOME_PROJETO}")
    posicionar(titulo, 10, 8, 400, 12)

    legenda = QgsLayoutItemLegend(prancha)
    legenda.setTitle("Legenda")
    legenda.setLinkedMap(mapa)
    posicionar(legenda, 318, 25)

    escala = QgsLayoutItemScaleBar(prancha)
    escala.setStyle("Single Box")
    escala.setLinkedMap(mapa)
    escala.applyDefaultSize()
    posicionar(escala, 318, 270)

    projeto.layoutManager().addLayout(prancha)
    if not os.path.exists(PRANCHA):
        prancha.saveAsTemplate(PRANCHA, QgsReadWriteContext())


def criar_projeto():
    projeto = QgsProject.instance()
    projeto.clear()
    projeto.setFileName(PROJETO)
    projeto.setTitle(NOME_PROJETO)
    projeto.setCrs(QgsCoordinateReferenceSystem("EPSG:31984"))
    projeto.setFilePathStorage(Qgis.FilePathType.Relative)

    arvore = projeto.layerTreeRoot()
    grupo_obras = arvore.addGroup("01 - OBRAS E CONTRATOS")
    grupo_equip = arvore.addGroup("02 - EQUIPAMENTOS PÚBLICOS")
    grupo_base = arvore.addGroup("03 - BASE CARTOGRÁFICA E IMAGEM")

    def incluir(camada, grupo):
        projeto.addMapLayer(camada, False)
        grupo.addLayer(camada)

    for tabela, _, _ in CAMADAS_OBRAS:
        camada = abrir(tabela)
        configurar_formulario(camada)
        simbolizar_categorizado(camada, "status", STATUS_OBRA_CORES)
        incluir(camada, grupo_obras)
        salvar_estilo(camada)
    incluir(abrir(VISAO_OBRAS), grupo_obras)

    for tabela, _, _ in CAMADAS_EQUIP:
        camada = abrir(tabela)
        configurar_formulario(camada)
        simbolizar_categorizado(camada, "estado_conservacao", ESTADO_CONSERVACAO_CORES)
        incluir(camada, grupo_equip)
        salvar_estilo(camada)
    incluir(abrir(VISAO_EQUIP), grupo_equip)

    satelite = QgsRasterLayer(
        "type=xyz&url=https://mt1.google.com/vt/lyrs%3Ds%26x%3D{x}%26y%3D{y}%26z%3D{z}"
        "&zmin=0&zmax=20", "Google Satellite", "wms")
    if satelite.isValid():
        incluir(satelite, grupo_base)

    criar_prancha(projeto)
    if not projeto.write(PROJETO):
        raise RuntimeError("Não foi possível salvar o projeto: " + projeto.error())


# ---------------------------------------------------------------- execução
def main():
    if not os.path.isdir(PASTA_BASE):
        mensagem = (
            "Pasta não encontrada. Confira o Google Drive ou configure "
            "a variável QGIS_MONITORAMENTO_ROOT.\n\n" + PASTA_BASE
        )
        print(mensagem)
        QMessageBox.critical(None, "Pasta não encontrada", mensagem)
        return

    for pasta in PASTAS:
        os.makedirs(pasta, exist_ok=True)
    print("Pastas conferidas/criadas em:", RAIZ)

    for caminho, funcao in ((BANCO, criar_banco), (PLANILHA_DESTINO, preparar_planilha)):
        if os.path.exists(caminho):
            print("Já existe, mantido:", caminho)
        else:
            funcao()
            print("Criado:", caminho)

    if QgsProject.instance().isDirty():
        resposta = QMessageBox.question(
            None, "Projeto aberto",
            "O projeto atual tem alterações não salvas e será substituído. Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            print("Cancelado: salve o projeto atual e execute novamente.")
            return

    QgsProject.instance().clear()
    registrar_visoes_banco_existente()
    criar_projeto()
    print("Projeto criado/atualizado:", PROJETO)
    print("Concluído.")


def executar():
    try:
        main()
    except Exception as exc:
        mensagem = f"Falha ao criar o projeto: {exc}"
        print(mensagem)
        QMessageBox.critical(None, "Erro ao criar projeto", mensagem)


executar()