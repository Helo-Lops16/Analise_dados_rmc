
from pathlib import Path
import pandas as pd

# Localização das pastas
pasta_projeto = Path(__file__).resolve().parent.parent

arquivo = (
    pasta_projeto
    / "dados_originais"
    / "Banco_Dados_BAS_Arboviroses_RMC.xlsx"
)

# Verifica se o arquivo existe
if not arquivo.exists():
    print("ERRO: Arquivo Excel não encontrado!")
    print("Confira se ele está na pasta 01_DADOS_ORIGINAIS.")
    raise SystemExit

print("=" * 55)
print("CONFERÊNCIA DOS DADOS - PROJETO BAS")
print("=" * 55)

# Abas que vamos conferir
abas = [
    "Dados_Climaticos",
    "Dados_Epidemiologicos",
    "Dados_Territoriais"
]

# Cabeçalho está na quarta linha do Excel
for aba in abas:

    print(f"\n\nABA: {aba}")
    print("-" * 55)

    dados = pd.read_excel(
        arquivo,
        sheet_name=aba,
        header=3
    )

    # Remove linhas totalmente vazias
    dados = dados.dropna(how="all")

    print("Quantidade de registros:", len(dados))
    print("Quantidade de colunas:", len(dados.columns))

    print("\nColunas encontradas:")
    for coluna in dados.columns:
        print("-", coluna)

    print("\nValores ausentes por coluna:")
    print(dados.isna().sum())

    print("\nPrimeiras 3 linhas:")
    print(dados.head(3).to_string(index=False))

print("\n\nCONFERÊNCIA FINALIZADA!")
