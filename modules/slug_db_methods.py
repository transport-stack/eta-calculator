import sqlite3

URL_SLUG_TABLE_NAME = "url_slugs"


def sql_connection():
    try:
        conn = sqlite3.connect('data/url_slugs.db')
        return conn
    except Exception as e:
        print(e)


def select_stop_id_by_slug(slug):
    """
    Query slug table in url_slugs by slug
    :param conn: the Connection object
    :param slug:
    :return: row
    """
    conn = sql_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {URL_SLUG_TABLE_NAME} WHERE slug=?", (slug,))

    slug, stop_id = cur.fetchone()

    return stop_id


def select_slug_by_stop_id(stop_id):
    try:
        assert type(stop_id) == int
    except AssertionError as e:
        raise AssertionError("stop_id should be int")
    conn = sql_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {URL_SLUG_TABLE_NAME} WHERE stop_id=?", (stop_id,))

    slug, stop_id = cur.fetchone()

    return slug


if __name__ == "__main__":
    print(select_stop_id_by_slug("munim-ji-ka-bagh-11"))
    print(select_slug_by_stop_id(11))
