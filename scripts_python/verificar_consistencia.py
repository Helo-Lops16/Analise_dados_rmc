
from pathlib import Path
import pandas as pd

pasta = Path(__file__).resolve().parent.parent

arquivo = (
    pasta / "dados_originais"
    / "Banco_Dados_BAS_Arboviroses_RMC.xlsx"
)

abas = {
    "Climaticos": "Dados_Climaticos",
    "Epidemiologicos": "Dados_Epidemiologicos",
    "Territoriais": "Dados_Territoriais"
}

for nome, aba in abas.items():

    df = pd.read_excel(
        arquivo,
        sheet_name=aba,
        header=3
    ).dropna(how="all")

    df.columns = df.columns.str.strip()

    for coluna in df.select_dtypes(include=["object", "string"]).columns:
        df[coluna] = df[coluna].apply(
            lambda valor: valor.strip() if isinstance(valor, str) else valor
        )

    print("\n" + "=" * 55)
    print(nome.upper())
    print("=" * 55)

    print("\nMunicípios:")
    coluna_municipio = (
        "Munícipio de referência"
        if nome == "Climaticos"
        else "Município de residência"
        if nome == "Epidemiologicos"
        else "Município"
    )

    if coluna_municipio in df.columns:
        print(sorted(df[coluna_municipio].dropna().unique()))

    if nome == "Territoriais":
        print("\nAnos encontrados:")
        print(sorted(df["Ano da população"].dropna().unique()))
    else:
        print("\nAnos encontrados:")
        print(sorted(df["Ano"].dropna().unique()))

    if nome == "Climaticos":
        chaves = ["Ano", "Mês", coluna_municipio]

    elif nome == "Epidemiologicos":
        chaves = ["Ano", "Mês", "Município de residência", "Doença"]

    else:
        chaves = ["Ano da população", "Município"]

    duplicados = df.duplicated(subset=chaves, keep=False)

    print("\nRegistros duplicados:", duplicados.sum())

    if duplicados.any():
        print(df.loc[duplicados, chaves].to_string(index=False))

    if nome == "Epidemiologicos":
        print("\nDoenças encontradas:")
        print(df["Doença"].value_counts())

        print("\nTotal de casos por doença:")
        print(df.groupby("Doença")["Quantidade de casos"].sum())

print("\n\nVERIFICAÇÃO CONCLUÍDA!")
