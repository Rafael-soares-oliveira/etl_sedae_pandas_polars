import pandas as pd
from scripts.utils import detect_encoding, detect_delimiter


class IndiceProcessor:
    CONFIG = {
        "pim": {
            "rename": {
                "UF": "uf",
                "indice_pim_sem_ajuste": "indice_sem_ajuste_sazonal",
                "indice_pim _com_ajuste_sazonal": "indice_com_ajuste_sazonal",
                "Segmentação": "segmento",
                "Date": "date",
            },
            "drop": [],
        },
        "pmc": {
            "rename": {
                "UF": "uf",
                "Segmentação": "segmento",
                "indice_atividade_comercio_sem_ajuste": "indice_sem_ajuste_sazonal",
                "indice_atividade_comercio_com_ajuste_sazonal": "indice_com_ajuste_sazonal",
            },
            "drop": ["ordena segmentação"],
        },
        "pms": {
            "rename": {
                "UF": "uf",
                "Segmentação": "segmento",
                "indice_atividade_servicos_sem_ajuste": "indice_sem_ajuste_sazonal",
                "indice_atividade_servicos_com_ajuste_sazonal": "indice_com_ajuste_sazonal",
            },
            "drop": [],
        },
    }

    def _load_data(self, filepath: str) -> pd.DataFrame:
        """Carregar arquivo CSV, realizar transformações e retornar um DataFrame"""
        encoding = detect_encoding(filepath)
        delimiter = detect_delimiter(filepath, encoding)
        return pd.read_csv(
            filepath_or_buffer=filepath,
            decimal=",",
            encoding=encoding,
            delimiter=delimiter,
        )

    def _transform(self, df) -> pd.DataFrame:
        """Padroniza tipos de dados"""

        # Arredondar valores numéricos
        num_cols = df.select_dtypes("number").columns
        df[num_cols] = df[num_cols].round(2)

        # Converter datas
        df["date"] = pd.to_datetime(df["date"], dayfirst=True)

        return df

    def _process_growth_rates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Adiciona colunas de crescimento percentual."""
        cols_target = ["indice_sem_ajuste_sazonal", "indice_com_ajuste_sazonal"]
        cols_new = [
            "crescimento_pct_sem_ajuste_sazonal",
            "crescimento_pct_com_ajuste_sazonal",
        ]

        df[cols_new] = (
            df.groupby("segmento")[cols_target].pct_change().mul(100).round(2)
        )

        return df

    def get_dataframes(
        self,
        filepath: str,
        indice: str,
        ufs: list[str] = ["São Paulo", "Brasil"],
    ) -> dict[str, pd.DataFrame]:
        """Processa os DataFrames e realiza as transformações."""

        if indice not in self.CONFIG:
            raise KeyError(f"Índice `{indice}` inválido.")

        config = self.CONFIG[indice]

        df = self._load_data(filepath)

        if config["drop"]:
            df.drop(columns=config["drop"], inplace=True, errors="ignore")

        df.rename(columns=config["rename"], inplace=True)
        df = self._transform(df)

        results = {}
        for uf in ufs:
            df_uf = df[df["uf"] == uf].copy()

            if df_uf.empty:
                raise pd.errors.EmptyDataError("DataFrame vazio.")

            df_uf = df_uf.drop(columns="uf").sort_values(by=["segmento", "date"])
            results[uf] = self._process_growth_rates(df_uf)

        return results
