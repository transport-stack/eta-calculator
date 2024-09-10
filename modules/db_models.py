import sys

sys.path.insert(0, '/home/ubuntu/websites/pis_v2/')
sys.path.insert(0, '/home/ubuntu/apps/pis_v2/')
# sys.path.insert(0, '/Users/andhi/Documents/ChartrNew/pis_v2')

import sqlalchemy as sa
from sqlalchemy import event
from env_main import DB_PATH_STATIC, DB_PATH_REALTIME, DB_PATH_REALTIME_TEMP, DB_PATH_PB_TABLE

meta_pb = sa.MetaData()
meta_static = sa.MetaData()
meta_realtime = sa.MetaData()


pb_data_table = sa.Table(
    "pb_data",
    meta_pb,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("vehicle_id", sa.String, index=True, unique=True),
    sa.Column("vehicle_lat", sa.Float),
    sa.Column("vehicle_lon", sa.Float),
    sa.Column("vehicle_route_id", sa.Integer, index=True),
    sa.Column("vehicle_timestamp", sa.Integer),
    sa.Column("pb_timestamp", sa.Integer)
)

static_frequency_table = sa.Table(
    "static_frequency",
    meta_static,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("frequency", sa.Integer),
    sa.Column("route_long_name", sa.String, index=True),
    sa.Column("route_id", sa.String, index=True),
    sa.Column("agency", sa.String, index=True),
    sa.Column("start_time", sa.String, index=True),
    sa.Column("end_time", sa.String, index=True)
)


stop_route_map_table = sa.Table(
    "stop_route_map",
    meta_static,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("stop_id", sa.String, index=True),
    sa.Column("routes", sa.String)
)


# REALTIME DB
bus_details_table = sa.Table(
    "bus_details",
    meta_realtime,
    sa.Column("vehicle_id", sa.String, primary_key=True, index=True, unique=False),
    sa.Column("color", sa.String),
    sa.Column("route_id", sa.Integer, primary_key=True),
    sa.Column("route_long_name", sa.String),
    sa.Column("timestamp", sa.Integer),
    sa.Column("updated_at", sa.String),
    sa.Column("next_stop_idx", sa.Integer, index=True),
    sa.Column("next_stop_id", sa.Integer, index=True),
    sa.Column("agency", sa.String),
    sa.Column("route_len", sa.Integer),
    sa.Column("bus_lat", sa.Float),
    sa.Column("bus_lon", sa.Float),
    sa.Column("location_next_stop_idx", sa.Integer)
)

bus_eta_table = sa.Table(
    "bus_eta",
    meta_realtime,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("vehicle_id", sa.String, index=True),
    sa.Column("route_id", sa.Integer, index=True),
    sa.Column("upcoming_stop_id", sa.Integer, index=True),
    sa.Column("upcoming_stop_idx", sa.Integer),
    sa.Column("stops_in_btw", sa.Integer),
    sa.Column("eta", sa.Integer),
)

#  STATIC DB
routes_table = sa.Table(
    "routes",
    meta_static,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("route_id", sa.Integer, index=True),
    sa.Column("route_long_name", sa.String, index=True),
    sa.Column("agency_id", sa.Integer),
    sa.Column("route_short_name", sa.String)
)

stops_table = sa.Table(
    "stops",
    meta_static,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("stop_id", sa.Integer, index=True),
    sa.Column("stop_name", sa.String, index=True),
    sa.Column("stop_code", sa.Integer),
    sa.Column("stop_lat", sa.Float),
    sa.Column("stop_lon", sa.Float),
    sa.Column("next_stop_name", sa.String)
)

route_stops_details_table = sa.Table(
    "all_routes",
    meta_static,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("route_id", sa.Integer, index=True),
    sa.Column("stop_details", sa.String, index=True),
)


route_stops_distances_table = sa.Table(
    "route_stop_distances",
    meta_static,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("route_id", sa.Integer, index=True),
    sa.Column("stop_distances", sa.String, index=True),
)


engine_static = sa.create_engine(f"sqlite:///{DB_PATH_STATIC}")
engine_static_ro = sa.create_engine(f"sqlite:///{DB_PATH_STATIC}")
engine_realtime = sa.create_engine(f"sqlite:///{DB_PATH_REALTIME_TEMP}")
engine_realtime_ro = sa.create_engine(f"sqlite:///{DB_PATH_REALTIME}")
engine_pb = sa.create_engine(f"sqlite:///{DB_PATH_PB_TABLE}")
engine_pb_ro = sa.create_engine(f"sqlite:///{DB_PATH_PB_TABLE}")
meta_pb.create_all(engine_pb)
meta_static.create_all(engine_static)
meta_realtime.create_all(engine_realtime)


@event.listens_for(engine_static, "connect")
@event.listens_for(engine_realtime, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


@event.listens_for(engine_static_ro, 'begin')
@event.listens_for(engine_realtime_ro, 'begin')
def receive_begin(conn):
    conn.execute('BEGIN SHARED')
