from scripts.polars.transform import VinculosProcessor
from scripts.polars.load import save_dataframe_polars
from sqlalchemy.types import String, Integer, Float
from sqlalchemy import create_engine
from scripts.utils import DatabaseConfig


class VinculosETL:
    def __init__(self) -> None:
        # 1. Configuração do Schema SQL
        self.table_name = "emprego_salario_setor"
        self.dtype = {
            "ano": Integer(),
            "rendimento_dezembro": Float(),
            "numero_funcionarios": String(50),
            "escolaridade": String(100),
            "denom_classe": String(255),
            "municipio": String(150),
        }

        # 2. Definição de Colunas para leitura
        self.columns = {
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

        # 3. Conexões e Processadores
        self.config = DatabaseConfig.from_env()
        self.engine = create_engine(url=self.config.to_url())
        self.processor = VinculosProcessor()

    def run(self, filepaths: dict[str, str]):
        """
        Executa o pipeline completo de vincúlos.

        Args:
            filepaths (dict[str, str]): Dicionário com caminho dos arquivos vinculos,\
                cnae e municipios
        """
        try:
            df_final = self.processor.get_dataframe(
                filepaths=filepaths, columns=self.columns
            )

            with self.engine.connect() as conn:
                save_dataframe_polars(
                    df=df_final,
                    table_name=self.table_name,
                    dtype=self.dtype,
                    connection=conn,
                    batch_size=500_000,
                    indexes=["denom_classe", "municipio"],
                )

        except Exception as e:
            raise RuntimeError(f"Erro ao executar pipeline ETL polars: {e}")
