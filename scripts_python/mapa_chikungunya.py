
from pathlib import Path

import matplotlib
import geobr
import geopandas as gpd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# =====================================
# 1. CAMINHOS
# =====================================

pasta_projeto = Path(__file__).resolve().parent.parent
arquivo = pasta_projeto / "dados_tratados" / "Banco_Integrado_BAS.xlsx"

pasta_saida = pasta_projeto / "resultados" / "Mapas" / "Epidemiologicos"
pasta_saida.mkdir(parents=True, exist_ok=True)

if not arquivo.exists():
    raise FileNotFoundError(f"Arquivo integrado não encontrado: {arquivo}")

# =====================================
# 2. LER A PLANILHA
# =====================================

dados = pd.read_excel(
    arquivo,
    sheet_name="Banco_Integrado"
)

# =====================================
# 3. SELECIONAR O ANO
# =====================================

ano = 2024

dados_ano = dados[dados["Ano"] == ano].copy()

# Somar casos por município
resumo = dados_ano.groupby(
    ["Código IBGE", "Município"],
    as_index=False
)["Casos_Chikungunya"].sum()

# =====================================
# 4. OBTER LIMITES MUNICIPAIS
# =====================================

limites = geobr.read_municipality(
    code_muni="all",
    year=2022,
    output="arrow",
    show_progress=False
)

limites = limites.to_pandas()

municipios = gpd.GeoDataFrame(
    limites.drop(columns="geometry"),
    geometry=gpd.GeoSeries.from_wkb(limites["geometry"]),
    crs="EPSG:4674"
)

# Padronizar códigos IBGE
resumo["Código IBGE"] = (
    resumo["Código IBGE"]
    .astype(str)
    .str.replace(r"\.0$", "", regex=True)
    .str.zfill(7)
)

municipios["code_muni"] = (
    municipios["code_muni"]
    .astype(str)
    .str.replace(r"\.0$", "", regex=True)
    .str.zfill(7)
)

# Selecionar os municípios estudados
codigos = ["3501608", "3509502", "3520509", "3524709"]

municipios = municipios[
    (municipios["abbrev_state"] == "SP")
    & municipios["code_muni"].isin(codigos)
]

if municipios.empty:
    raise ValueError("Não foram encontrados limites para os municípios selecionados.")

# =====================================
# 5. UNIR DADOS E MAPA
# =====================================

mapa = municipios.merge(
    resumo,
    left_on="code_muni",
    right_on="Código IBGE",
    how="inner",
    validate="one_to_one"
)

if mapa.empty:
    raise ValueError("Os códigos IBGE dos dados não corresponderam aos limites.")

# =====================================
# 6. CRIAR MAPA
# =====================================

fig, ax = plt.subplots(figsize=(10, 8))

mapa.plot(
    column="Casos_Chikungunya",
    cmap="YlOrRd",
    linewidth=0.8,
    edgecolor="black",
    legend=True,
    ax=ax,
    missing_kwds={
        "color": "lightgrey",
        "label": "Sem dados"
    }
)

# Adicionar nomes dos municípios
for _, linha in mapa.iterrows():
    ponto = linha.geometry.representative_point()

    ax.annotate(
        linha["Município"],
        xy=(ponto.x, ponto.y),
        ha="center",
        fontsize=8
    )

ax.set_title(
    f"Distribuição dos casos de Chikungunya - {ano}",
    fontsize=14
)

ax.axis("off")

plt.tight_layout()

# Salvar
plt.savefig(
    pasta_saida / f"mapa_chikungunya_{ano}.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print(f"Mapa gerado com sucesso: {pasta_saida / f'mapa_chikungunya_{ano}.png'}")
