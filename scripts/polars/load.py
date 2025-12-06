from typing import Any
import math
import polars as pl
from sqlalchemy import Column, MetaData, Table, Index
from sqlalchemy.engine import Connection


def save_dataframe_polars(
    df: pl.DataFrame,
    table_name: str,
    dtype: dict[str, Any],
    connection: Connection,
    batch_size: int = 500_000,
    indexes: list[str] | None = None,
):
    """Salva DataFrame Polars usando ADBC para alta performance."""

    # Preparar conexões
    db_url = connection.engine.url
    base_uri = db_url.render_as_string(hide_password=False)
    # adbc não aceita `postgresql+psycopg` apenas `postgresql`
    uri_adbc = base_uri.replace("postgresql+psycopg://", "postgresql://")

    # 2. Recriar Tabela (DDL) (Igual ao anterior)
    metadata = MetaData()
    columns = [Column(name, sql_type) for name, sql_type in dtype.items()]
    table = Table(table_name, metadata, *columns)

    table.drop(connection, checkfirst=True)
    table.create(connection)
    connection.commit()  # Commit do DDL

    # 3. Inserção em Lotes (Batching)
    total_rows = df.height
    total_batches = math.ceil(total_rows / batch_size)

    try:
        for i in range(total_batches):
            offset = i * batch_size

            # Fatia o DataFrame (sem copiar memória, é zero-copy no Polars)
            # .slice(offset, length)
            df_chunk = df.slice(offset, batch_size)

            df_chunk.write_database(
                table_name=table_name,
                connection=uri_adbc,
                if_table_exists="append",  # Sempre append nos chunks
                engine="adbc",
            )

        if indexes:
            for col_name in indexes:
                index_name = f"idx_{table_name}_{col_name}"

                # Criação do objeto Index do SQLAlchemy
                # Index(nome, coluna_tabela)
                idx = Index(index_name, table.c[col_name])
                idx.create(connection)

            connection.commit()

    except Exception as e:
        # Rollback Manual
        try:
            table.drop(connection, checkfirst=True)
            connection.commit()
        except Exception as drop_error:
            raise RuntimeError(f"Erro no rollback: {drop_error}") from e

        raise e
