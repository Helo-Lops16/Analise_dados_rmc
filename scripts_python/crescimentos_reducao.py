from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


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
colunas_obrigatorias = {col_ano, col_doenca, col_casos}
faltantes = colunas_obrigatorias.difference(df.columns)
if faltantes:
    raise KeyError(
        "Colunas não encontradas na aba epidemiológica: "
        + ", ".join(sorted(faltantes))
    )

df[col_ano] = pd.to_numeric(df[col_ano], errors="coerce")
df[col_casos] = pd.to_numeric(df[col_casos], errors="coerce")
df[col_doenca] = df[col_doenca].astype("string").str.strip()
df = df.dropna(subset=[col_ano, col_doenca, col_casos])
periodo = df[df[col_ano].between(2020, 2025)]

anos = range(2020, 2026)
ordem_doencas = ["Dengue", "Chikungunya", "Zika"]
casos_ano = (
    periodo.groupby([col_ano, col_doenca])[col_casos]
    .sum()
    .unstack(fill_value=0)
    .reindex(index=anos, columns=ordem_doencas, fill_value=0)
)
casos_ano.index = casos_ano.index.astype(int)

print("=" * 65)
print("CASOS POR ANO E DOENÇA (2020–2025)")
print("=" * 65)
print(casos_ano.to_string(formatters={
    doenca: lambda valor: f"{valor:,.0f}".replace(",", ".")
    for doenca in casos_ano.columns
}))

variacao_anual = (
    casos_ano.pct_change(fill_method=None)
    .mul(100)
    .replace([float("inf"), float("-inf")], float("nan"))
)
print("\nVariação percentual em relação ao ano anterior:")
variacao_formatada = variacao_anual.apply(
    lambda coluna: coluna.map(
        lambda valor: "N/D" if pd.isna(valor) else f"{valor:+.1f}%"
    )
)
print(variacao_formatada.to_string())
print(
    "N/D indica o primeiro ano da série ou que o ano anterior não teve "
    "casos para servir de base."
)

print("\nAno com maior total de casos em cada doença:")
for doenca in casos_ano.columns:
    ano_max = int(casos_ano[doenca].idxmax())
    valor_max = casos_ano.loc[ano_max, doenca]
    print(
        f"- {doenca}: {ano_max} "
        f"({valor_max:,.0f} casos)".replace(",", ".")
    )

cores = {
    "Dengue": "#D94F45",
    "Chikungunya": "#2A9D70",
    "Zika": "#3977B8"
}
fig, axes = plt.subplots(
    len(casos_ano.columns),
    1,
    figsize=(10, 10),
    sharex=True
)

for ax, doenca in zip(axes, casos_ano.columns):
    valores = casos_ano[doenca]
    valor_maximo = valores.max()
    ax.plot(
        casos_ano.index,
        valores,
        marker="o",
        markersize=6,
        linewidth=2,
        color=cores.get(doenca, "#666666")
    )
    ax.set_title(doenca, loc="left", fontsize=12, fontweight="bold")
    ax.set_ylabel("Casos")
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda valor, _: f"{valor:,.0f}".replace(",", "."))
    )
    ax.set_ylim(
        bottom=0,
        top=valor_maximo * 1.25 if valor_maximo > 0 else 1
    )
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    for ano, valor in valores.items():
        ax.annotate(
            f"{valor:,.0f}".replace(",", "."),
            (ano, valor),
            xytext=(0, 7),
            textcoords="offset points",
            ha="center",
            fontsize=8
        )

axes[-1].set_xticks(list(anos))
axes[-1].set_xlabel("Ano")
fig.suptitle(
    "Evolução anual de casos por arbovirose (2020–2025)",
    fontsize=15,
    fontweight="bold"
)
fig.tight_layout(rect=[0, 0, 1, 0.96])

pasta_saida = pasta_projeto / "resultados" / "Gráficos"
pasta_saida.mkdir(parents=True, exist_ok=True)
caminho_grafico = pasta_saida / "crescimento_reducao_arboviroses.png"
fig.savefig(caminho_grafico, dpi=300, bbox_inches="tight")
plt.close(fig)

print(f"\nGráfico salvo em: {caminho_grafico}")
