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
col_mes = "Mês"
col_casos = "Quantidade de casos"
colunas_obrigatorias = {col_ano, col_doenca, col_mes, col_casos}
faltantes = colunas_obrigatorias.difference(df.columns)
if faltantes:
    raise KeyError(
        "Colunas não encontradas na aba epidemiológica: "
        + ", ".join(sorted(faltantes))
    )

df[col_ano] = pd.to_numeric(df[col_ano], errors="coerce")
df[col_mes] = pd.to_numeric(df[col_mes], errors="coerce")
df[col_casos] = pd.to_numeric(df[col_casos], errors="coerce")
df[col_doenca] = df[col_doenca].astype("string").str.strip()
df = df.dropna(subset=[col_ano, col_mes, col_doenca, col_casos])
df = df[df[col_mes].between(1, 12)]

meses = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
         "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

# Calcula o percentual de cada mês dentro do respectivo ano e doença.
casos_ano_mes = (
    df.groupby([col_ano, col_doenca, col_mes])[col_casos]
    .sum()
    .unstack(col_mes, fill_value=0)
    .reindex(columns=range(1, 13), fill_value=0)
)
totais_anuais = casos_ano_mes.sum(axis=1).replace(0, float("nan"))
percentuais_anuais = casos_ano_mes.div(totais_anuais, axis=0) * 100

# Média anual: cada ano contribui igualmente, mesmo com totais muito diferentes.
sazonal_pct = (
    percentuais_anuais.groupby(level=col_doenca)
    .mean()
    .reindex(columns=range(1, 13))
)
sazonal_pct.columns = meses

anos = sorted(df[col_ano].astype(int).unique())
print("=" * 65)
print(f"SAZONALIDADE MÉDIA — PARTICIPAÇÃO MENSAL ({anos[0]}–{anos[-1]})")
print("=" * 65)
print("Percentual médio dos casos de cada doença em cada mês:")
print(sazonal_pct.round(1).to_string())

print("\nMês com maior participação média por doença:")
for doenca, linha in sazonal_pct.iterrows():
    pico = linha.idxmax()
    print(f"- {doenca}: {pico} ({linha.max():.1f}% em um ano médio)")

concentracao_top3 = sazonal_pct.apply(
    lambda linha: linha.nlargest(3).sum(),
    axis=1
).sort_values(ascending=False)
print("\nParticipação média somada dos 3 meses de maior incidência:")
for doenca, percentual in concentracao_top3.items():
    print(f"- {doenca}: {percentual:.1f}%")

cores = {
    "Dengue": "#E74C3C",
    "Chikungunya": "#27AE60",
    "Zika": "#3498DB"
}
ordem_doencas = ["Dengue", "Chikungunya", "Zika"]
doencas = [d for d in ordem_doencas if d in sazonal_pct.index]
doencas.extend(d for d in sazonal_pct.index if d not in doencas)

fig, ax = plt.subplots(figsize=(11, 6))
for doenca in doencas:
    valores = sazonal_pct.loc[doenca]
    ax.plot(
        meses,
        valores.values,
        marker="o",
        linewidth=2,
        markersize=5,
        label=doenca,
        color=cores.get(doenca, "#808080")
    )

ax.set_title(
    f"Padrão sazonal médio das arboviroses ({anos[0]}–{anos[-1]})",
    fontsize=14,
    fontweight="bold"
)
ax.set_xlabel("Mês")
ax.set_ylabel("Participação média nos casos anuais (%)")
ax.set_ylim(bottom=0)
ax.grid(axis="y", alpha=0.3)
ax.legend(title="Doença", frameon=False)
fig.tight_layout()

pasta_saida = pasta_projeto / "resultados" / "Gráficos"
pasta_saida.mkdir(parents=True, exist_ok=True)
caminho_grafico = pasta_saida / "padroes_sazonais_arboviroses.png"
fig.savefig(caminho_grafico, dpi=300, bbox_inches="tight")
plt.close(fig)

print(f"\nGráfico salvo em: {caminho_grafico}")
