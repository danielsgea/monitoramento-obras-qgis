# Projeto QGIS - Monitoramento de Obras

Script para criar no QGIS a estrutura completa de monitoramento de obras e equipamentos públicos, incluindo banco GeoPackage, planilha de coleta, estilos, simbologia e prancha de impressão.

## Requisitos

- QGIS 3.34 ou superior.
- GDAL disponível no ambiente do QGIS.
- Suporte a arquivos GeoPackage.
- Acesso à pasta base do projeto no Google Drive ou em disco local.
- Conexão com a internet para carregar a camada `Google Satellite`, caso esteja disponível.

## Pasta e configuração

Por padrão, o script procura os dados em:

```text
G:\Drives compartilhados\Engenharia\10 - Monitoramento de infraestrutura
```

Essa pasta pode ser substituída por meio da variável de ambiente `QGIS_MONITORAMENTO_ROOT`:

```text
QGIS_MONITORAMENTO_ROOT=C:\caminho\para\Monitoramento de infraestrutura
```

O script procura uma planilha modelo nesta ordem:

```text
<pasta-base>\Planilha_Coleta_Mapeamento_QGIS_2.xlsx
<pasta-do-script>\Planilha_Coleta_Mapeamento_QGIS.xlsx
```

A segunda opção é o modelo versionado neste repositório, que contém as abas `LEIA-ME`, `OBRAS`, `EQUIPAMENTOS`, `RESUMO`, `LISTAS` e `DICIONARIO`. Se nenhum dos arquivos estiver disponível, o script tenta criar uma planilha XLSX vazia usando o driver `XLSX` do GDAL. A criação automática depende de esse driver estar disponível na instalação do QGIS.

## Uso no QGIS

1. Abra o QGIS 3.34 ou superior.
2. Acesse **Complementos > Terminal Python**.
3. Abra o Editor Python.
4. Carregue `OBR-2026-000-MOB-criar-projeto.py`.
5. Execute o script.

Antes de substituir um projeto aberto, o script solicita confirmação caso existam alterações não salvas.

## Estrutura criada

```text
OBR-2026-000-MOB-monitoramento-obras/
|-- OBR-2026-000-MOB-base-cartografica/
|-- OBR-2026-000-MOB-banco-dados/
|   `-- OBR-2026-000-MOB-banco-obras.gpkg
|-- OBR-2026-000-MOB-planilhas-coleta/
|   `-- OBR-2026-000-MOB-planilha-coleta.xlsx
|-- OBR-2026-000-MOB-anexos-fotos/
|   |-- OB-001/
|   `-- EQ-001/
|-- OBR-2026-000-MOB-simbologia-layouts/
|   |-- estilos .qml
|   `-- OBR-2026-000-MOB-modelo-prancha.qpt
`-- OBR-2026-000-MOB-monitoramento-obras.qgz
```

## Banco de dados

O GeoPackage contém camadas de obras e equipamentos nos tipos ponto, linha e polígono.

### Obras

- `obras_ponto`
- `obras_linha`
- `obras_poligono`

### Equipamentos

- `equipamentos_ponto`
- `equipamentos_linha`
- `equipamentos_poligono`

### Visões consolidadas

- `vw_consolidado_obras`
- `vw_consolidado_equipamentos`

As visões calculam valor total atualizado, execução financeira, data prevista de término e alerta de prazo.

## Sistema de coordenadas

O banco e o projeto são configurados com SIRGAS 2000 / UTM zona 24S:

- CRS do projeto: EPSG:31984
- Latitude e longitude automáticas: EPSG:4674

Para camadas de ponto, as coordenadas usam a geometria. Para linhas, o ponto inicial. Para polígonos, o centróide.

## Base cartográfica

A extensão inicial da prancha é obtida do primeiro dado válido encontrado em `base-cartografica` e transformada para o CRS do projeto (EPSG:31984). O script procura arquivos vetoriais e raster:

- Vetoriais: `.shp`, `.gpkg`
- Raster: `.tif`, `.tiff`, `.ecw`, `.img`

Caso nenhum dado válido seja encontrado, usa-se uma extensão padrão configurada no script.

## Personalização

Edite as constantes no início do script para ajustar:

- Pasta base.
- Prefixo e nome do projeto.
- Listas de tipos, fontes e status.
- Cores dos símbolos.
- Extensão padrão do mapa.

Campos obrigatórios, domínios e configurações de formulário são definidos nas listas `OBRAS` e `EQUIPAMENTOS`.

## Comportamento de arquivos existentes

- Banco GeoPackage existente: dados e camadas são preservados; o script registra no catálogo as visões consolidadas existentes, se necessário.
- Planilha existente: mantida.
- Projeto `.qgz` existente: o projeto é reprocessado e atualizado.
- Estilos `.qml` existentes: mantidos.
- Modelo de prancha `.qpt` existente: mantido.

Não são removidos arquivos ou dados já existentes pelo script.
