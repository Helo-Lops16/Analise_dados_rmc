from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ============================================================
# 1) CARREGAR OS DADOS
# ============================================================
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

# ============================================================
# 2) CONFERIR A ESTRUTURA
# ============================================================
print("Colunas disponíveis:", df.columns.tolist())
print(df.head().to_string(index=False))

# ============================================================
# 3) SOMAR OS CASOS POR DOENÇA NO PERÍODO
# ============================================================
# Ajuste os nomes das colunas se necessário
coluna_doenca = "Doença"
coluna_casos = "Quantidade de casos"

if coluna_doenca not in df.columns or coluna_casos not in df.columns:
    raise KeyError(
        "A aba epidemiológica não contém as colunas "
        f'"{coluna_doenca}" e "{coluna_casos}".'
    )

df[coluna_casos] = pd.to_numeric(df[coluna_casos], errors="coerce")
df = df.dropna(subset=[coluna_doenca, coluna_casos])

total_por_doenca = (
    df.groupby(coluna_doenca)[coluna_casos]
      .sum()
      .sort_values(ascending=False)
)

print("\nTotal de casos por doença no período:")
print(total_por_doenca)

# ============================================================
# 4) IDENTIFICAR A DOENÇA COM MAIOR NÚMERO DE CASOS
# ============================================================
doenca_maior = total_por_doenca.idxmax()
casos_maior  = total_por_doenca.max()

print(f"\n>>> A doença com maior número de casos foi: {doenca_maior}")
print(f">>> Total de casos: {casos_maior:,}".replace(",", "."))

# ============================================================
# 5) VISUALIZAÇÃO 
# ============================================================
fig, (ax, ax_zoom) = plt.subplots(
    1,
    2,
    figsize=(12, 6),
    gridspec_kw={"width_ratios": [2, 1]}
)


valores = total_por_doenca.values
doencas = total_por_doenca.index

cores = {
    "Dengue": "#FF5733",
    "Chikungunya": "#33FF57",
    "Zika": "#3357FF"
}

listas_cores = [cores.get(doenca, "#808080") for doenca in doencas]

barras = ax.bar(
    doencas,
    valores,
    color = listas_cores
)

ax.set_yscale("linear")
ax.set_ylim(bottom=0)

ax.set_title("Total de casos por doença no período analisado (2020–2025)", fontsize=14)
ax.set_ylabel("Quantidade de casos", fontsize=12)
ax.set_xlabel("Doença", fontsize=12)



for barra, valor in zip(barras, valores):
    ax.annotate(
        f"{valor:,.0f}".replace(",", "."),
        xy=(barra.get_x() + barra.get_width() / 2, valor),
        xytext=(0, 7),
        textcoords="offset points",
        ha="center",
        fontweight="bold"
    )

ax.grid(axis="y", alpha=0.3)

# Amplia a região das doenças com menos casos
doencas_menores = total_por_doenca.drop(doenca_maior)
valores_menores = doencas_menores.values
cores_menores = [
    cores.get(doenca, "#808080")
    for doenca in doencas_menores.index
]

barras_menores = ax_zoom.bar(
    doencas_menores.index,
    valores_menores,
    color=cores_menores
)

ax_zoom.set_ylim(bottom=0)
ax_zoom.set_title("Detalhe das doenças com menos casos", fontsize=12)
ax_zoom.set_ylabel("Quantidade de casos", fontsize=12)
ax_zoom.set_xlabel("Doença", fontsize=12)
ax_zoom.grid(axis="y", alpha=0.3)

for barra, valor in zip(barras_menores, valores_menores):
    ax_zoom.annotate(
        f"{valor:,.0f}".replace(",", "."),
        xy=(barra.get_x() + barra.get_width() / 2, valor),
        xytext=(0, 7),
        textcoords="offset points",
        ha="center",
        fontweight="bold"
    )

plt.tight_layout()

# Salvar gráfico
pasta_saida = pasta_projeto / "resultados" / "Gráficos"
pasta_saida.mkdir(parents=True, exist_ok=True)

caminho_grafico = (
    pasta_saida / "total_casos_por_doenca.png"
)

plt.savefig(caminho_grafico, dpi=300, bbox_inches="tight")
plt.close()

print(f"\nGráfico salvo em: {caminho_grafico}")
