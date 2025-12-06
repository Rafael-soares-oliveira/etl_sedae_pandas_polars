import os
from dataclasses import dataclass
from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()


@dataclass
class DatabaseConfig:
    drivername: str
    username: str
    password: str
    host: str
    port: int
    database: str

    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        return cls(
            drivername=os.getenv("DB_DRIVER", "postgresql+psycopg"),
            username=os.getenv("POSTGRES_USER", ""),
            password=os.getenv("POSTGRES_PASSWORD", ""),
            host=os.getenv("DB_HOST", "db"),
            port=int(os.getenv("POSTGRES_PORT", 5432)),
            database=os.getenv("POSTGRES_DB", "sedae_db"),
        )

    def to_url(self) -> URL:
        return URL.create(
            drivername=self.drivername,
            username=self.username,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.database,
        )


def detect_encoding(filepath: str) -> str:
    """Detecta automaticamente o encoding do arquivo

    Returns:
        str: encoding correto do arquivo

    Raises:
        ValueError: Erro quando não conseguir encontrar o encoding
    """
    import chardet

    with open(filepath, "rb") as f:
        result = chardet.detect(f.read(50000))
        encoding = result["encoding"]

    if encoding is None:
        raise ValueError("Não foi possível detectar o encoding correto.")

    return encoding


def detect_delimiter(filepath: str, encoding: str | None = None) -> str:
    """Detecta automaticamente o delimitador do arquivo

    Returns:
        str: delimitador correto do arquivo

    Raises:
        ValueError: Erro quando não conseguir encontrar o delimitador
    """
    import csv

    with open(filepath, "r", encoding=encoding) as f:
        sample = f.read(2048)
        sniffer = csv.Sniffer()
        dialect = sniffer.sniff(sample)
        delimiter = dialect.delimiter

    if delimiter is None:
        raise ValueError("Não foi possível detectar o delimitador correto.")
    return delimiter
