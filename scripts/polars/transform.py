import polars as pl
from scripts.utils import detect_delimiter


class VinculosProcessor:
    """Processador de dados do arquivo vinculos.csv

    Responsável por carregar, limpar, normalizar e enriquecer dados massivos.
    """

    CONFIG = {
        "tamestab": {
            "2": "1 a 4",
            "3": "5 a 9",
            "4": "10 a 19",
            "5": "20 a 49",
            "6": "50 a 99",
            "7": "100 a 249",
            "8": "250 a 499",
            "9": "500 a 999",
            "10": "1.000 ou mais",
        },
        "gr_instrucao": {
            "1": "Analfabeto",
            "2": "5ª Incompleto",
            "3": "5ª Completo Fundamental",
            "4": "6ª a 9ª Fundamental",
            "5": "Fundamental Completo",
            "6": "Médio Incompleto",
            "7": "Médio Completo",
            "8": "Superior Incompleto",
            "9": "Superior Completo",
            "10": "Mestrado",
            "11": "Doutorado",
            "80": "Pós-Graduação completa",
            "99": "Não Identificado",
        },
    }

    def _load_data(self, filepath: str, columns: list[str]) -> pl.DataFrame:
        """
        Carrega um arquivo CSV.

        Detecta o delimitador automaticamente, normaliza nomes de colunas para minúsculo\
            e aplica projeção de colunas (filtro) se especificado.

        Args:
            filepath (str): Caminho do arquivo CSV.
            columns (Sequence[int] | Sequence[str] | None, optional): Lista opcional de\
                colunas para carregar. Defaults to None.

        Returns:
            pl.DataFrame: Plano de execução de leitura.
        """

        delimiter = detect_delimiter(filepath, "iso-8859-1")

        lf = pl.read_csv(
            source=filepath,
            separator=delimiter,
            encoding="iso-8859-1",
            columns=columns,
        )

        # Importa apenas as colunas especificadas
        lf = lf.rename({c: c.lower() for c in lf.columns})

        return lf

    def _transform_main(self, lf: pl.DataFrame) -> pl.DataFrame:
        """
        Aplica transformações no DataFrame principal.

        Realiza conversão decimal de `,` para `.`, mapeamento de códigos (tamestab e\
            gr_instrucao) para descrições legíveis e remoção de colunas técnicas.
        """
        return lf.with_columns(
            pl.col("rem_dez_r$")
            .str.replace(",", ".")
            .cast(pl.Float64, strict=False)
            .fill_nan(None)
            .alias("rendimento_dezembro"),
            pl.col("tamestab")
            .cast(pl.String)
            .replace(self.CONFIG["tamestab"])
            .alias("numero_funcionarios"),
            pl.col("gr_instrucao")
            .cast(pl.String)
            .replace(self.CONFIG["gr_instrucao"])
            .alias("escolaridade"),
            pl.col("ano").cast(pl.Int32).alias("ano"),
        ).drop(["rem_dez_r$", "tamestab", "gr_instrucao"])

    def _transform_cnae_code(self, lf: pl.DataFrame):
        """Limpa formatação dos códigos CNAE removendo pontuações."""
        return lf.with_columns(
            pl.col("cod_classe").str.replace_all(r"[.-]", "").cast(pl.Int64)
        )

    def _merge_cnae(self, lf_main: pl.DataFrame, lf_cnae: pl.DataFrame) -> pl.DataFrame:
        """
        Enriquece os dados com a descrição da atividade econômica (CNAE).

        Realiza left join e trata códigos especiais (977, 999) que não possuem descrição\
            padrão na tabela principal.

        Args:
            lf_main (pl.DataFrame): Tabela principal
            lf_cnae (pl.DataFrame): Tabela CNAE
        """
        lf = lf_main.join(
            other=lf_cnae, left_on="clas_cnae_20", right_on="cod_classe", how="left"
        )

        return lf.with_columns(
            pl.when(
                (pl.col("clas_cnae_20") == 977) & (pl.col("denom_classe").is_null())
            )
            .then(
                pl.lit(
                    "Atividades de serviços pessoais não especificadas anteriormente"
                )
            )
            .when((pl.col("clas_cnae_20") == 999) & (pl.col("denom_classe").is_null()))
            .then(pl.lit("Atividade não classificada"))
            .otherwise(pl.col("denom_classe"))
            .alias("denom_classe")
        ).drop("clas_cnae_20")

    def _transform_municipio(self, lf: pl.DataFrame) -> pl.DataFrame:
        """Normaliza o código IBGE removendo o dígito verificador (divisão inteira porW\
            10)"""
        return lf.with_columns((pl.col("cod_ibge") // 10).alias("cod_ibge"))

    def _merge_municipio(
        self, lf_main: pl.DataFrame, lf_mun: pl.DataFrame
    ) -> pl.DataFrame:
        """Realiza o join para trazer o nome do município baseado no código IBGE."""
        return (
            lf_main.join(
                other=lf_mun, left_on="municipio", right_on="cod_ibge", how="left"
            )
            .drop("municipio")
            .rename({"municipio_right": "municipio"})
        )

    def get_dataframe(
        self,
        filepaths: dict[str, str],
        columns: dict[str, list[str]],
    ) -> pl.DataFrame:
        """
        Executa o pipeline completo de ETL.

        Args:
            filepaths (dict[str, str]): Dicionário com caminhos ('vinculos', 'cnae',\
                'municipios').
            columns (dict[str, list[str]]): Dicionário\
                com listas de colunas a selecionar para cada arquivo. default is None.

        Returns:
            pl.DataFrame: DataFrame processado na memória.
        """

        lf = self._load_data(filepaths["vinculos"], columns["vinculos"])
        cnae = self._load_data(filepaths["cnae"], columns["cnae"])
        municipios = self._load_data(filepaths["municipios"], columns["municipios"])

        lf = self._transform_main(lf)
        cnae = self._transform_cnae_code(cnae)
        municipios = self._transform_municipio(municipios)

        lf = self._merge_cnae(lf, cnae)
        lf = self._merge_municipio(lf, municipios)

        return lf
