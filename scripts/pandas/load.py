import pandas as pd
from sqlalchemy.engine import Connection


def save_dataframe(df: pd.DataFrame, table_name: str, dtype: dict, conn: Connection):
    df.to_sql(
        name=table_name,
        con=conn,
        if_exists="replace",
        index=False,
        dtype=dtype,
    )
