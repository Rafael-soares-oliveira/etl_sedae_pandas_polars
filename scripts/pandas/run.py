from scripts.pandas.transform import IndiceProcessor
from scripts.pandas.load import save_dataframe
from sqlalchemy.types import String, Date, Numeric
from sqlalchemy import create_engine
from scripts.utils import DatabaseConfig


class IndiceETL:
    def __init__(self) -> None:
        # Mapeamentos e Configurações
        self.uf_map = {"São Paulo": "sp", "Brasil": "br"}
        self.dtype = {
            "date": Date(),
            "segmento": String(100),
            "indice_sem_ajuste_sazonal": Numeric(10, 2),
            "indice_com_ajuste_sazonal": Numeric(10, 2),
            "crescimento_pct_sem_ajuste_sazonal": Numeric(10, 2),
            "crescimento_pct_com_ajuste_sazonal": Numeric(10, 2),
        }

        # Conexões e Processadores
        self.config = DatabaseConfig.from_env()
        self.engine = create_engine(url=self.config.to_url())
        self.processor = IndiceProcessor()

    def run(self, files_to_process):
        """Executa o pipeline principal."""
        try:
            with self.engine.begin() as conn:
                for filepath, indice_type in files_to_process:
                    self._process_file(conn, filepath, indice_type)
        except Exception as e:
            raise RuntimeError(f"Erro ao executar pipeline ETL: {e}")

    def _process_file(self, conn, filepath, indice_type):
        """Processa um único arquivo e salva suas variações no banco."""
        dfs = self.processor.get_dataframes(
            filepath=filepath, indice=indice_type, ufs=list(self.uf_map.keys())
        )

        for uf_name, df in dfs.items():
            suffix = self.uf_map.get(uf_name)
            table_name = f"indice_{indice_type}_{suffix}"

            save_dataframe(df=df, table_name=table_name, dtype=self.dtype, conn=conn)
