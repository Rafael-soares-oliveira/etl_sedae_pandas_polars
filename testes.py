from scripts.polars.transform import VinculosProcessor

files_vinculos = {
    "vinculos": "data/Vinculos2223.csv",
    "cnae": "data/cnae20.csv",
    "municipios": "data/codigos_municipios_regioes.csv",
}

columns = {
    "vinculos": [
        "ANO",
        "MUNICIPIO",
        "CLAS_CNAE_20",
        "GR_INSTRUCAO",
        "REM_DEZ_R$",
        "TAMESTAB",
    ],
    "cnae": ["cod_classe", "denom_classe"],
    "municipios": ["municipio", "cod_ibge"],
}

if __name__ == "__main__":
    vinculos = VinculosProcessor()
    df = vinculos.get_dataframe(files_vinculos, columns)

    print(df.head())
