from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import geopandas as gpd
import geobr

# ==========================================
# 1. CAMINHOS
# ==========================================

pasta_projeto = Path(__file__).resolve().parent.parent

arquivo = (
    pasta_projeto
    / "dados_tratados"
    / "Banco_Integrado_BAS.xlsx"
)

pasta_saida = (
    pasta_projeto
    / "resultados"
    / "Mapas"
)

pasta_epidemiologicos = pasta_saida / "Epidemiologicos"

pasta_saida.mkdir(parents=True, exist_ok=True)
pasta_epidemiologicos.mkdir(parents=True, exist_ok=True)

if not arquivo.exists():
    raise FileNotFoundError(
        f"Arquivo integrado não encontrado: {arquivo}"
    )

# ==========================================
# 2. LER A BASE INTEGRADA
# ==========================================

dados = pd.read_excel(
    arquivo,
    sheet_name="Banco_Integrado"
)

# Período analisado
dados = dados[
    dados["Ano"].between(2020, 2025)
].copy()

# Padronizar códigos IBGE
dados["Código IBGE"] = (
    dados["Código IBGE"]
    .astype(str)
    .str.replace(r"\.0$", "", regex=True)
    .str.zfill(7)
)

# Municípios estudados
codigos = [
    "3501608",  # Americana
    "3509502",  # Campinas
    "3520509",  # Indaiatuba
    "3524709"   # Jaguariúna
]

# ==========================================
# 3. OBTER LIMITES MUNICIPAIS
# ==========================================

print("Obtendo limites municipais...")

limites = geobr.read_municipality(
    code_muni="all",
    year=2022,
    output="arrow",
    show_progress=False
)

limites = limites.to_pandas()

municipios = gpd.GeoDataFrame(
    limites.drop(columns="geometry"),
    geometry=gpd.GeoSeries.from_wkb(
        limites["geometry"]
    ),
    crs="EPSG:4674"
)

municipios["code_muni"] = (
    municipios["code_muni"]
    .astype(str)
    .str.replace(r"\.0$", "", regex=True)
    .str.zfill(7)
)

# Selecionar estado de São Paulo
municipios_sp = municipios[
    municipios["abbrev_state"] == "SP"
].copy()

# Selecionar os quatro municípios
area_estudo = municipios_sp[
    municipios_sp["code_muni"].isin(codigos)
].copy()

if len(area_estudo) != 4:
    raise ValueError(
        "Não foram encontrados os quatro municípios na malha."
    )


# ==========================================
# 4. MAPA DE LOCALIZAÇÃO DA RMC
# ==========================================

print("Gerando mapa de localização da RMC...")

# Municípios que compõem a Região Metropolitana de Campinas
municipios_rmc = [
    "Americana",
    "Artur Nogueira",
    "Campinas",
    "Cosmópolis",
    "Engenheiro Coelho",
    "Holambra",
    "Hortolândia",
    "Indaiatuba",
    "Itatiba",
    "Jaguariúna",
    "Monte Mor",
    "Morungaba",
    "Nova Odessa",
    "Paulínia",
    "Pedreira",
    "Santa Bárbara d'Oeste",
    "Santo Antônio de Posse",
    "Sumaré",
    "Valinhos",
    "Vinhedo"
]

# Selecionar os municípios da RMC
regiao_metropolitana = municipios_sp[
    municipios_sp["name_muni"].isin(municipios_rmc)
].copy()

if len(regiao_metropolitana) != 20:
    print(
        "Atenção: foram encontrados",
        len(regiao_metropolitana),
        "municípios da RMC."
    )

# Criar mapa
fig, ax = plt.subplots(figsize=(11, 10))

# Todos os municípios da RMC
regiao_metropolitana.plot(
    ax=ax,
    color="whitesmoke",
    edgecolor="gray",
    linewidth=0.7
)

# Destacar os quatro municípios estudados
area_estudo.plot(
    ax=ax,
    color="#E69F00",
    edgecolor="black",
    linewidth=1.2
)

# Identificar os municípios estudados
for _, linha in area_estudo.iterrows():

    ponto = linha.geometry.representative_point()

    ax.annotate(
        linha["name_muni"],
        xy=(ponto.x, ponto.y),
        ha="center",
        fontsize=8,
        fontweight="bold"
    )

# Ajustar enquadramento para a RMC
xmin, ymin, xmax, ymax = regiao_metropolitana.total_bounds

margem_x = (xmax - xmin) * 0.08
margem_y = (ymax - ymin) * 0.08

ax.set_xlim(xmin - margem_x, xmax + margem_x)
ax.set_ylim(ymin - margem_y, ymax + margem_y)

ax.set_title(
    "Localização dos municípios estudados\n"
    "Região Metropolitana de Campinas - SP",
    fontsize=14,
    fontweight="bold"
)

ax.axis("off")

fig.text(
    0.5,
    0.03,
    "Fonte: IBGE, malha municipal de 2022. "
    "Elaboração própria.",
    ha="center",
    fontsize=8
)

plt.tight_layout()

plt.savefig(
    pasta_saida / "mapa_localizacao_RMC.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("Mapa de localização da RMC gerado!")


# ==========================================
# 5. FUNÇÃO PARA MAPAS EPIDEMIOLÓGICOS
# ==========================================

def gerar_mapa_doenca(coluna, nome_doenca, nome_arquivo):

    print(f"Gerando mapa de {nome_doenca}...")

    # Somar casos de 2020 a 2025 por município
    resumo = dados.groupby(
        ["Código IBGE", "Município"],
        as_index=False
    )[coluna].sum()

    # Juntar os dados aos limites geográficos
    mapa = area_estudo.merge(
        resumo,
        left_on="code_muni",
        right_on="Código IBGE",
        how="left",
        validate="one_to_one"
    )

    if mapa[coluna].isna().any():
        raise ValueError(
            f"Existem dados ausentes para {nome_doenca}."
        )

    # Criar mapa
    fig, ax = plt.subplots(figsize=(10, 8))

    mapa.plot(
        column=coluna,
        cmap="YlOrRd",
        linewidth=0.9,
        edgecolor="black",
        legend=True,
        ax=ax,
        legend_kwds={
            "label": "Número de casos",
            "shrink": 0.7
        }
    )

    # Nome e quantidade de casos
    for _, linha in mapa.iterrows():

        ponto = linha.geometry.representative_point()

        ax.annotate(
            f'{linha["Município"]}\n'
            f'{int(linha[coluna]):,} casos'.replace(",", "."),
            xy=(ponto.x, ponto.y),
            ha="center",
            fontsize=8,
            fontweight="bold"
        )

    ax.set_title(
        f"Distribuição dos casos de {nome_doenca}\n"
        "Americana, Campinas, Indaiatuba e Jaguariúna "
        "(2020–2025)",
        fontsize=13,
        fontweight="bold"
    )

    ax.axis("off")

    fig.text(
        0.5,
        0.03,
        "Fonte: Base epidemiológica integrada da pesquisa BAS. "
        "Elaboração própria.",
        ha="center",
        fontsize=8
    )

    plt.tight_layout()

    plt.savefig(
        pasta_epidemiologicos / nome_arquivo,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(
        f"Salvo: {pasta_epidemiologicos / nome_arquivo}"
    )


# ==========================================
# 6. GERAR OS TRÊS MAPAS
# ==========================================

gerar_mapa_doenca(
    "Casos_Dengue",
    "Dengue",
    "mapa_dengue_2020_2025.png"
)

gerar_mapa_doenca(
    "Casos_Chikungunya",
    "Chikungunya",
    "mapa_chikungunya_2020_2025.png"
)

gerar_mapa_doenca(
    "Casos_Zika",
    "Zika",
    "mapa_zika_2020_2025.png"
)


# ==========================================
# 7. MAPAS ANUAIS DE ZIKA (2020–2025)
# ==========================================

print("\nGerando mapas anuais de Zika...")

pasta_zika = pasta_epidemiologicos / "Zika"
pasta_zika.mkdir(parents=True, exist_ok=True)

for ano in range(2020, 2026):

    print(f"Processando Zika - {ano}...")

    # Selecionar o ano
    dados_ano = dados[
        dados["Ano"] == ano
    ].copy()

    # Somar casos por município
    resumo_zika = dados_ano.groupby(
        ["Código IBGE", "Município"],
        as_index=False
    )["Casos_Zika"].sum()

    # Unir aos limites geográficos
    mapa_zika = area_estudo.merge(
        resumo_zika,
        left_on="code_muni",
        right_on="Código IBGE",
        how="left",
        validate="one_to_one"
    )

    if mapa_zika["Casos_Zika"].isna().any():
        raise ValueError(
            f"Existem dados ausentes de Zika em {ano}."
        )

    # Criar mapa
    fig, ax = plt.subplots(figsize=(10, 8))

    mapa_zika.plot(
        column="Casos_Zika",
        cmap="YlOrRd",
        linewidth=0.9,
        edgecolor="black",
        legend=True,
        ax=ax,
        legend_kwds={
            "label": "Número de casos de Zika",
            "shrink": 0.7
        }
    )

    # Identificar municípios e casos
    for _, linha in mapa_zika.iterrows():

        ponto = linha.geometry.representative_point()

        ax.annotate(
            f'{linha["Município"]}\n'
            f'{int(linha["Casos_Zika"]):,} casos'.replace(",", "."),
            xy=(ponto.x, ponto.y),
            ha="center",
            fontsize=8,
            fontweight="bold"
        )

    ax.set_title(
        f"Distribuição dos casos de Zika - {ano}\n"
        "Região Metropolitana de Campinas",
        fontsize=13,
        fontweight="bold"
    )

    ax.axis("off")

    fig.text(
        0.5,
        0.03,
        "Fonte: Base epidemiológica integrada da pesquisa BAS. "
        "Elaboração própria.",
        ha="center",
        fontsize=8
    )

    plt.tight_layout()

    # Salvar mapa
    caminho = pasta_zika / f"mapa_zika_{ano}.png"

    plt.savefig(
        caminho,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(f"Mapa de Zika {ano} salvo!")

print("Todos os mapas anuais de Zika foram gerados!")
