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

col_ano = "Ano"
col_doenca = "Doença"
col_casos = "Quantidade de casos"

df[col_casos] = pd.to_numeric(df[col_casos], errors="coerce")
df = df.dropna(subset=[col_ano, col_doenca, col_casos])

# Totais gerais por ano
casos_ano = (
    df.groupby(col_ano)[col_casos]
    .sum()
    .sort_values(ascending=False)
)

# Totais por ano e doença
tabela = (
    df.groupby([col_ano, col_doenca])[col_casos]
    .sum()
    .unstack(fill_value=0)
)

print("=" * 55)
print("TOTAL DE CASOS POR ANO")
print("=" * 55)
print(casos_ano.to_string())

ano_top = casos_ano.index[0]
print(
    f"\n>>> Ano com maior número de casos: {ano_top} "
    f"({casos_ano.iloc[0]:,.0f} casos)"
    .replace(",", ".")
)
print(f">>> Top 3 anos: {list(casos_ano.head(3).index)}")

cores = {
    "Dengue": "#E74C3C",
    "Chikungunya": "#27AE60",
    "Zika": "#3498DB"
}

anos = tabela.index.tolist()
x = range(len(anos))
largura = 0.25

fig, ax = plt.subplots(figsize=(11, 6))

doencas = [d for d in ["Dengue", "Chikungunya", "Zika"] if d in tabela.columns]

for indice, doenca in enumerate(doencas):
    deslocamento = (indice - (len(doencas) - 1) / 2) * largura
    barras = ax.bar(
        [valor + deslocamento for valor in x],
        tabela[doenca].values,
        width=largura,
        label=doenca,
        color=cores.get(doenca, "#808080")
    )

    for barra, valor in zip(barras, tabela[doenca].values):
        if valor > 0:
            ax.text(
                barra.get_x() + barra.get_width() / 2,
                valor,
                f"{valor:,.0f}".replace(",", "."),
                ha="center",
                va="bottom",
                fontsize=8
            )

ax.set_xticks(list(x), anos)
ax.set_title("Casos epidemiológicos por ano e doença (2020–2025)", fontsize=14)
ax.set_xlabel("Ano")
ax.set_ylabel("Quantidade de casos")
ax.grid(axis="y", alpha=0.25)
ax.legend(title="Doença", frameon=False)

fig.tight_layout()

pasta_saida = pasta_projeto / "resultados" / "Gráficos"
pasta_saida.mkdir(parents=True, exist_ok=True)
caminho_grafico = pasta_saida / "casos_por_ano_e_doenca.png"

fig.savefig(caminho_grafico, dpi=300, bbox_inches="tight")
plt.close(fig)

print(f"\nGráfico salvo em: {caminho_grafico}")