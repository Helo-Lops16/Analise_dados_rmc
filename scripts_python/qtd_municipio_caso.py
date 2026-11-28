from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


pasta_projeto = Path(__file__).resolve().parent.parent
arquivo = (
    pasta_projeto
    / "dados_originais"
    / "Banco_Dados_BAS_Arboviroses_RMC.xlsx"
)

if not arquivo.exists():
    raise FileNotFoundError(f"Arquivo não encontrado: {arquivo}")

df = pd.read_excel(
    arquivo,
    sheet_name="Dados_Epidemiologicos",
    header=3
).dropna(how="all")

col_municipio = "Município de residência"
col_doenca = "Doença"
col_casos = "Quantidade de casos"

colunas_obrigatorias = {col_municipio, col_doenca, col_casos}
faltantes = colunas_obrigatorias.difference(df.columns)
if faltantes:
    raise KeyError(
        "Colunas não encontradas na aba epidemiológica: "
        + ", ".join(sorted(faltantes))
    )

df[col_municipio] = df[col_municipio].astype("string").str.strip()
df[col_doenca] = df[col_doenca].astype("string").str.strip()
df[col_casos] = pd.to_numeric(df[col_casos], errors="coerce")
df = df.dropna(subset=[col_municipio, col_doenca, col_casos])

total = (
    df.groupby([col_doenca, col_municipio], as_index=False)[col_casos]
    .sum()
)

maximos = total.groupby(col_doenca)[col_casos].transform("max")
campeoes = (
    total.loc[total[col_casos] == maximos]
    .sort_values([col_casos, col_doenca], ascending=[False, True])
)

print("Município com maior número de casos, por doença:")
for _, linha in campeoes.iterrows():
    casos = f"{linha[col_casos]:,.0f}".replace(",", ".")
    print(
        f"- {linha[col_doenca]} -> "
        f"{linha[col_municipio]} ({casos} casos)"
    )

# Gráfico dos totais por município em cada doença
tabela = total.pivot(
    index=col_municipio,
    columns=col_doenca,
    values=col_casos
).fillna(0)

cores = {
    "Dengue": "#E74C3C",
    "Chikungunya": "#27AE60",
    "Zika": "#3498DB"
}
ordem_doencas = [d for d in ["Dengue", "Chikungunya", "Zika"] if d in tabela.columns]

fig, axes = plt.subplots(
    1,
    len(ordem_doencas),
    figsize=(5 * len(ordem_doencas), 6),
    sharey=False
)

if len(ordem_doencas) == 1:
    axes = [axes]

for ax, doenca in zip(axes, ordem_doencas):
    dados = tabela[doenca].sort_values(ascending=True)
    barras = ax.barh(
        dados.index,
        dados.values,
        color=cores.get(doenca, "#808080")
    )

    ax.set_title(doenca, fontsize=13)
    ax.set_xlabel("Quantidade de casos")
    ax.grid(axis="x", alpha=0.25)

    for barra, valor in zip(barras, dados.values):
        ax.text(
            valor + max(dados.values) * 0.015,
            barra.get_y() + barra.get_height() / 2,
            f"{valor:,.0f}".replace(",", "."),
            va="center",
            ha="left",
            fontsize=8,
            fontweight="bold"
        )

    margem = max(dados.values) * 0.20 if dados.max() > 0 else 1
    ax.set_xlim(right=dados.max() + margem)

fig.suptitle(
    "Total de casos por município e doença (2020–2025)",
    fontsize=15,
    fontweight="bold"
)
fig.tight_layout(rect=[0, 0, 1, 0.95])

pasta_saida = pasta_projeto / "resultados" / "Gráficos"
pasta_saida.mkdir(parents=True, exist_ok=True)
caminho_grafico = pasta_saida / "casos_por_municipio_e_doenca.png"

fig.savefig(caminho_grafico, dpi=300, bbox_inches="tight")
plt.close(fig)

print(f"\nGráfico salvo em: {caminho_grafico}")