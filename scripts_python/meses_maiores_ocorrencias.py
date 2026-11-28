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

col_mes = "Mês"
col_doenca = "Doença"
col_casos = "Quantidade de casos"
colunas_obrigatorias = {col_mes, col_doenca, col_casos}
faltantes = colunas_obrigatorias.difference(df.columns)
if faltantes:
    raise KeyError(
        "Colunas não encontradas na aba epidemiológica: "
        + ", ".join(sorted(faltantes))
    )

df[col_mes] = pd.to_numeric(df[col_mes], errors="coerce")
df[col_casos] = pd.to_numeric(df[col_casos], errors="coerce")
df[col_doenca] = df[col_doenca].astype("string").str.strip()
df = df.dropna(subset=[col_mes, col_doenca, col_casos])
df = df[df[col_mes].between(1, 12)]

meses = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
         "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
ordem_meses = range(1, 13)

por_mes_doenca = (
    df.groupby([col_mes, col_doenca])[col_casos]
    .sum()
    .unstack(fill_value=0)
    .reindex(ordem_meses, fill_value=0)
)
total_mes = por_mes_doenca.sum(axis=1)

print("=" * 60)
print("CASOS POR MÊS E DOENÇA (2020–2025)")
print("=" * 60)
print("\nTotal geral por mês:")
for numero_mes, total in total_mes.items():
    print(f"{meses[numero_mes - 1]:>3}: {total:>9,.0f}".replace(",", "."))

mes_top = int(total_mes.idxmax())
print(
    f"\nMês com maior total combinado: {meses[mes_top - 1]} "
    f"({total_mes.loc[mes_top]:,.0f} casos)".replace(",", ".")
)

print("\nMês com mais casos por doença:")
for doenca in por_mes_doenca.columns:
    totais = por_mes_doenca[doenca]
    mes_doenca_top = int(totais.idxmax())
    print(
        f"- {doenca}: {meses[mes_doenca_top - 1]} "
        f"({totais.loc[mes_doenca_top]:,.0f} casos)".replace(",", ".")
    )

cores = {
    "Dengue": "#E74C3C",
    "Chikungunya": "#27AE60",
    "Zika": "#3498DB"
}
doencas = sorted(
    por_mes_doenca.columns,
    key=lambda doenca: ["Dengue", "Chikungunya", "Zika"].index(doenca)
    if doenca in ["Dengue", "Chikungunya", "Zika"]
    else len(cores)
)

fig, axes = plt.subplots(
    1,
    len(doencas),
    figsize=(5 * len(doencas), 5),
    squeeze=False
)

for ax, doenca in zip(axes[0], doencas):
    valores = por_mes_doenca[doenca]
    barras = ax.bar(
        range(12),
        valores.values,
        color=cores.get(doenca, "#808080"),
        width=0.72
    )
    ax.set_title(doenca, fontsize=13, fontweight="bold")
    ax.set_xticks(range(12), meses, rotation=45, ha="right")
    ax.set_ylabel("Quantidade de casos")
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda valor, _: f"{valor:,.0f}".replace(",", "."))
    )
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    maximo = valores.max()
    ax.set_ylim(top=maximo * 1.18 if maximo > 0 else 1)
    for barra, valor in zip(barras, valores.values):
        if valor > 0:
            ax.annotate(
                f"{valor:,.0f}".replace(",", "."),
                (barra.get_x() + barra.get_width() / 2, valor),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8
            )

fig.suptitle(
    "Distribuição mensal de casos por doença (2020–2025)",
    fontsize=15,
    fontweight="bold"
)
fig.tight_layout(rect=[0, 0, 1, 0.92])

pasta_saida = pasta_projeto / "resultados" / "Gráficos"
pasta_saida.mkdir(parents=True, exist_ok=True)
caminho_grafico = pasta_saida / "casos_por_mes_e_doenca.png"
fig.savefig(caminho_grafico, dpi=300, bbox_inches="tight")
plt.close(fig)

print(f"\nGráfico salvo em: {caminho_grafico}")
