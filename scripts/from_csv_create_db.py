import sqlite3
from sqlite3 import Error

from modules.slug_db_methods import URL_SLUG_TABLE_NAME, sql_connection


def sql_table(rows):
    conn = sql_connection()
    cursorObj = conn.cursor()
    # Create the table

    cursorObj.execute(f"DROP TABLE IF EXISTS {URL_SLUG_TABLE_NAME};")
    cursorObj.execute(f"CREATE TABLE {URL_SLUG_TABLE_NAME}(slug CHAR(150), stop_id INT);")
    try:
        sqlite_insert_query = f"""INSERT INTO {URL_SLUG_TABLE_NAME}
                          (slug, stop_id) 
                          VALUES (?, ?);"""
        cursorObj.executemany(sqlite_insert_query, rows)
        conn.commit()
    except Exception as e:
        print(e)
        raise

    cursor = cursorObj.execute(f'select * from {URL_SLUG_TABLE_NAME};')
    print(f"Number of records after inserting rows: {len(cursor.fetchall())}")

    if (conn):
        conn.close()
        print("The SQLite connection is closed.")
