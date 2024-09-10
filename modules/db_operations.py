from sqlalchemy import and_
from sqlalchemy.exc import IntegrityError


def insert_into_table(engine, table_obj, values_list):
    connection = engine.connect()
    connection.execute(table_obj.delete())
    # connection.commit()
    transaction = connection.begin()
    # for value_dict in values_list:
    #     connection.execute(table_obj.insert().values(value_dict))

    connection.execute(table_obj.insert(), values_list)

    transaction.commit()
    connection.close()


def execute_query(engine, query, all_flag=False):
    connection = engine.connect()
    if all_flag:
        query_cur = connection.execute(query).all()
        keys = connection.execute(query).keys()
        keys = [str(k) for k in keys]
        query_cur = [dict(zip(keys, x)) for x in query_cur]
    else:
        query_cur = connection.execute(query).first()
    connection.close()
    return query_cur


def upsert_bus_details_table(connection, bus_details_table, insert_dict):
    for val in insert_dict:
        query = bus_details_table.delete().where(and_(bus_details_table.c.vehicle_id == val["vehicle_id"],
                                                      bus_details_table.c.route_id == val['route_id']))
        connection.execute(query)
    try:
        connection.execute(bus_details_table.insert(), insert_dict)
    except IntegrityError:
        print(f"Unique constraint violated on table {bus_details_table} with key {insert_dict[0]['vehicle_id']}")
