
from pathlib import Path
import pandas as pd
import unicodedata


def normalizar_texto(valor):
    if not isinstance(valor, str):
        return valor
    valor = unicodedata.normalize("NFKD", valor)
    valor = "".join(
        caractere for caractere in valor
        if not unicodedata.combining(caractere)
    )
    return "".join(
        caractere for caractere in valor
        if caractere.isascii() and (caractere.isalnum() or caractere.isspace())
    ).strip()


def encontrar_coluna(df, nome):
    correspondencias = {
        normalizar_texto(coluna).lower(): coluna
        for coluna in df.columns
    }
    chave = normalizar_texto(nome).lower()
    if chave in correspondencias:
        return correspondencias[chave]

    prefixo = chave[:4]
    for coluna_normalizada, coluna_original in correspondencias.items():
        if prefixo and prefixo in coluna_normalizada:
            return coluna_original
    return None

# Caminhos
pasta = Path(__file__).resolve().parent.parent

arquivo = (
    pasta / "dados_originais"
    / "Banco_Dados_BAS_Arboviroses_RMC.xlsx"
)

saida = (
    pasta / "dados_tratados"
    / "Banco_Integrado_BAS.xlsx"
)
saida.parent.mkdir(parents=True, exist_ok=True)

# Ler as três abas
clima = pd.read_excel(
    arquivo, sheet_name="Dados_Climaticos", header=3
).dropna(how="all")

epidemiologia = pd.read_excel(
    arquivo, sheet_name="Dados_Epidemiologicos", header=3
).dropna(how="all")

territorio = pd.read_excel(
    arquivo, sheet_name="Dados_Territoriais", header=3
).dropna(how="all")

clima.columns = [normalizar_texto(coluna) for coluna in clima.columns]
epidemiologia.columns = [
    normalizar_texto(coluna) for coluna in epidemiologia.columns
]
territorio.columns = [normalizar_texto(coluna) for coluna in territorio.columns]

# Padronizar o nome da coluna de município
clima = clima.rename(columns={
    encontrar_coluna(clima, "Município"): "Município"
})

epidemiologia = epidemiologia.rename(columns={
    encontrar_coluna(epidemiologia, "Município"): "Município"
})

for df in (clima, epidemiologia, territorio):
    for coluna in df.select_dtypes(include=["object", "string"]).columns:
        df[coluna] = df[coluna].apply(
            lambda valor: valor.strip() if isinstance(valor, str) else valor
        )

for df in (clima, epidemiologia):
    if len(df.columns) > 1:
        df.rename(columns={df.columns[1]: "Mês"}, inplace=True)

coluna_doenca = encontrar_coluna(epidemiologia, "Doenca")
coluna_quantidade = encontrar_coluna(epidemiologia, "Quantidade")
epidemiologia.rename(columns={
    coluna_doenca: "Doença",
    coluna_quantidade: "Quantidade de casos"
}, inplace=True)

# Organizar os casos por doença
casos = epidemiologia.pivot(
    index=["Ano", "Mês", "Município"],
    columns="Doença",
    values="Quantidade de casos"
).reset_index()

casos.columns.name = None

casos = casos.rename(columns={
    "Dengue": "Casos_Dengue",
    "Chikungunya": "Casos_Chikungunya",
    "Zika": "Casos_Zika"
})

# Selecionar variáveis climáticas
clima = clima[[
    encontrar_coluna(clima, "Ano"),
    "Mês",
    "Município",
    encontrar_coluna(clima, "Temperatura"),
    encontrar_coluna(clima, "Precipitação"),
    encontrar_coluna(clima, "Umidade"),
    encontrar_coluna(clima, "Fonte")
]].rename(columns={
    encontrar_coluna(clima, "Temperatura"): "Temperatura média (°C)",
    encontrar_coluna(clima, "Precipitação"): "Precipitação acumulada (mm)",
    encontrar_coluna(clima, "Umidade"): "Umidade relativa média (%)"
})

# Selecionar variáveis territoriais
colunas_territorio = {
    encontrar_coluna(territorio, "Codigo"): "Código IBGE",
    encontrar_coluna(territorio, "Municipio"): "Município",
    encontrar_coluna(territorio, "Ano"): "Ano",
    encontrar_coluna(territorio, "Populacao"): "População",
    encontrar_coluna(territorio, "Densidade"): "Densidade (hab./km²)",
    encontrar_coluna(territorio, "Area"): "Área territorial (km²)"
}
colunas_territorio = {
    origem: destino
    for origem, destino in colunas_territorio.items()
    if origem is not None
}
territorio = territorio[list(colunas_territorio)].rename(columns=colunas_territorio)

territorio["População"] = pd.to_numeric(
    territorio["População"].astype(str).str.replace(r"[^\d]", "", regex=True),
    errors="coerce"
)

# Integrar clima e epidemiologia
integrado = clima.merge(
    casos,
    on=["Ano", "Mês", "Município"],
    how="left",
    validate="one_to_one"
)

# Integrar informações territoriais
integrado = integrado.merge(
    territorio,
    on=["Ano", "Município"],
    how="left",
    validate="many_to_one"
)

# Organizar a tabela
integrado = integrado.sort_values(
    ["Município", "Ano", "Mês"]
).reset_index(drop=True)

# Calcular incidências por 100 mil habitantes
doencas = ["Dengue", "Chikungunya", "Zika"]

for doenca in doencas:
    integrado[f"Incidencia_{doenca}"] = (
        integrado[f"Casos_{doenca}"]
        / integrado["População"] * 100000
    )

# Conferência
print("\nCONFERÊNCIA DO BANCO INTEGRADO")
print("-" * 45)

print("Total de registros:", len(integrado))
print("Total de colunas:", len(integrado.columns))

print("\nRegistros por município:")
print(integrado["Município"].value_counts())

print("\nValores ausentes:")
print(integrado.isna().sum())

# Salvar arquivo
with pd.ExcelWriter(saida, engine="openpyxl") as writer:
    integrado.to_excel(
        writer,
        sheet_name="Banco_Integrado",
        index=False
    )

print("\nBanco integrado criado com sucesso!")
print("Arquivo:", saida)
