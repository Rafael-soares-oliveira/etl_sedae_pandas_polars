from scripts.pandas.run import IndiceETL
from scripts.polars.run import VinculosETL

if __name__ == "__main__":
    files_indice = [
        ("data/base-pim_spbrasil.csv", "pim"),
        ("data/base-pmc_spbrasil.csv", "pmc"),
        ("data/base-pms_spbrasil.csv", "pms"),
    ]

    files_vinculos = {
        "vinculos": "data/Vinculos2223.csv",
        "cnae": "data/cnae20.csv",
        "municipios": "data/codigos_municipios_regioes.csv",
    }

    etl_indices = IndiceETL()
    etl_indices.run(files_indice)

    etl_vinculos = VinculosETL()
    etl_vinculos.run(files_vinculos)
