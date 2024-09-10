import ast
import sys

import folium as folium
import requests

import env_main
from env_main import SEGMENT_SPEED_URL

sys.path.insert(0, 'home/ubuntu/websites/pis_v2/modules')
sys.path.insert(0, '/home/ubuntu/apps/pis_v2/modules')
# sys.path.insert(0, '/Users/andhi/Documents/ChartrNew/pis_v2')

import datetime
import math
import time
from ast import literal_eval
from collections import defaultdict, OrderedDict

import numpy as np
import pandas as pd
from geopy.distance import distance
from sqlalchemy import select, and_

from modules.db_models import static_frequency_table, engine_static, engine_realtime, route_stops_details_table, \
    route_stops_distances_table, stop_route_map_table, routes_table, bus_details_table, bus_eta_table, stops_table, \
    engine_static_ro, engine_realtime_ro, pb_data_table, engine_pb
from modules.db_operations import insert_into_table, execute_query, upsert_bus_details_table
from modules.logger_main import logger, make_vehicle_log_from_exception

all_fleet_df = pd.read_csv('./data/static/all_fleet.csv')
drop_time = env_main.DROP_TIME
max_eta = env_main.MAX_ETA
min_eta = env_main.MIN_ETA
# segment_speed_routes = [2018, 2095, 5732, 371, 5678, 5686, 5759, 5639, 2127]
segment_speeds_dict = {}


def get_current_time(epoch=False):
    if epoch:
        return int(datetime.datetime.now().strftime("%s"))
    else:
        return datetime.datetime.now().time()


def read_static_files(gtfs_dir):
    routes = pd.read_csv(gtfs_dir + 'routes.txt')
    trips = pd.read_csv(gtfs_dir + 'trips.txt')
    stops = pd.read_csv(gtfs_dir + 'stops.txt')
    stop_times = pd.read_csv(gtfs_dir + 'stop_times.txt')
    logger.info("read static GTFS files.")
    return routes, trips, stops, stop_times


def insert_static_frequency_data(frequency_file):
    start = time.time()
    static_frequencies_list = list()
    for idx, frequency_row in frequency_file.iterrows():
        if frequency_row['time_category'] == 'non_peak_1':
            start_time = '00:00:00'
            end_time = '07:59:59'
        elif frequency_row['time_category'] == 'peak_1':
            start_time = '08:00:00'
            end_time = '11:59:59'
        elif frequency_row['time_category'] == 'non_peak_2':
            start_time = '12:00:00'
            end_time = '16:59:59'
        elif frequency_row['time_category'] == 'peak_2':
            start_time = '17:00:00'
            end_time = '20:59:59'
        elif frequency_row['time_category'] == 'non_peak_3':
            start_time = '21:00:00'
            end_time = '23:59:59'
        else:
            continue

        static_frequency_row = {
            "frequency": int(frequency_row["frequency"]),
            "route_long_name": frequency_row["route_long_name"],
            "route_id": frequency_row["route_id"],
            "agency": frequency_row["agency"],
            "start_time": start_time,
            "end_time": end_time
        }
        static_frequencies_list.append(static_frequency_row)
    insert_into_table(engine_static, static_frequency_table, static_frequencies_list)
    logger.info(f"inserted route frequency data in {time.time() - start}")


def insert_routes(routes_df):
    start = time.time()
    routes_list = list()
    for idx, route_row in routes_df.iterrows():
        route_id = route_row.route_id
        route_long_name = route_row.route_long_name
        agency_id = route_row.agency_id
        route_short_name = route_row.route_short_name

        routes_table_row = {
            "route_id": route_id,
            "route_long_name": route_long_name,
            "agency_id": agency_id,
            "route_short_name": route_short_name
        }
        routes_list.append(routes_table_row)
    insert_into_table(engine_static, routes_table, routes_list)
    logger.info(f"insert routes in {time.time() - start}")


def get_next_stop(routes, trips, stops, stop_times):
    start = time.time()
    stops_dict = defaultdict(list)
    for i in range(len(routes)):
        try:
            r_id = routes.route_id[i]
            trip_id = trips[trips.route_id == r_id].trip_id.values[0]
            stops_list = stop_times[stop_times.trip_id == trip_id].stop_id.values
            stop_names = stops.set_index("stop_id").loc[stops_list]['stop_name'].values
            if len(stops_list) != 0:
                for j in range(len(stops_list) - 1):
                    if stops_list[j] in stops_dict:
                        stops_dict[stops_list[j]].append(stop_names[j + 1])
                    else:
                        stops_dict[stops_list[j]] = [stop_names[j + 1]]
        except Exception as e:
            pass

    stops_id = []
    stop_name = []
    count_dict = {}
    new_dict = {}

    for k, v in stops_dict.items():
        new_dict[int(k)] = v

    for k, v in new_dict.items():
        for i in range(len(list(set(v)))):
            count_dict[k] = {v[i]: v.count(v[i])}

    for k, v in count_dict.items():
        stops_id.append(k)
        for x, y in v.items():
            stop_name.append(x)

    all_stops = stops.stop_id.to_list()
    for i in range(len(all_stops)):
        if all_stops[i] not in stops_id:
            stops_id.append(all_stops[i])
            stop_name.append('Terminal')

    next_stop_df = pd.DataFrame(stops_id, columns=['stop_id'])
    next_stop_df.insert(1, 'next_stop', stop_name)
    next_stop_df.to_csv('./data/static/next_stop.txt', index=False)
    logger.info(f"made next stops txt in {time.time() - start}")


def insert_stops(stops_df):
    start = time.time()
    stops_list = list()
    next_stop_df = pd.read_csv('./data/static/next_stop.txt')
    next_stop_name_dict = pd.Series(data=next_stop_df.next_stop.values, index=next_stop_df.stop_id).to_dict()
    for idx, stop_row in stops_df.iterrows():
        stop_id = stop_row.stop_id
        stop_name = stop_row.stop_name
        stop_code = stop_row.stop_code
        stop_lat = stop_row.stop_lat
        stop_lon = stop_row.stop_lon
        next_stop_name = next_stop_name_dict[stop_id]

        stops_table_row = {
            "stop_id": stop_id,
            "stop_name": stop_name,
            "stop_code": stop_code,
            "stop_lat": stop_lat,
            "stop_lon": stop_lon,
            "next_stop_name": next_stop_name,
        }
        stops_list.append(stops_table_row)
    insert_into_table(engine_static, stops_table, stops_list)
    logger.info(f"insert stops in {time.time() - start}")


def get_route_stops_details(route_id, trips, stops, stop_times):
    r_trip_id = trips[trips.route_id == route_id].trip_id.tolist()[0]
    stops_data = stop_times[stop_times.trip_id == r_trip_id].stop_id.tolist()
    route_stops_details = str(stops.set_index('stop_id', drop=False).loc[stops_data][
                                  ['stop_id', 'stop_name', 'stop_lat', 'stop_lon']].values.tolist())
    return route_stops_details


def insert_route_stops_details(routes, trips, stops, stop_times):
    start = time.time()
    route_stops_details_list = list()
    for idx, route_row in routes.iterrows():
        route_id = route_row.route_id
        try:
            route_stops_details = get_route_stops_details(route_id, trips, stops, stop_times)
            route_stops_details_row = {
                "route_id": route_id,
                "stop_details": route_stops_details
            }
            route_stops_details_list.append(route_stops_details_row)
        except Exception as e:
            print(e)
    insert_into_table(engine_static, route_stops_details_table, route_stops_details_list)
    logger.info(f"inserted route stops details in {time.time() - start}")


def insert_route_stops_distances(routes, trips, stops, stop_times):
    start = time.time()
    route_stops_distances_list = list()
    for idx, route_row in routes.iterrows():
        route_id = route_row.route_id
        # print(route_id)
        try:
            r_trip_id = trips[trips.route_id == route_id].trip_id.tolist()[0]
            stops_data = stop_times[stop_times.trip_id == r_trip_id].stop_id.tolist()
            if len(stops_data) != 0:
                route_stops_df = stops.set_index('stop_id').loc[stops_data][['stop_lat', 'stop_lon']]
                route_stops_df['next_stop_lat'] = route_stops_df.stop_lat.shift(-1)
                route_stops_df['next_stop_lon'] = route_stops_df.stop_lon.shift(-1)
                route_stops_df = route_stops_df.dropna(subset=['next_stop_lat'])
                route_stops_df['stop_distance'] = route_stops_df.apply(
                    lambda x: distance((x.stop_lat, x.stop_lon), (x.next_stop_lat, x.next_stop_lon)).km, axis=1)
                r_distances_list = str(route_stops_df.stop_distance.tolist())

                route_stops_distances_row = {
                    "route_id": route_id,
                    "stop_distances": r_distances_list
                }
                route_stops_distances_list.append(route_stops_distances_row)
        except Exception as e:
            print(e)
    insert_into_table(engine_static, route_stops_distances_table, route_stops_distances_list)
    logger.info(f"inserted route stops distances in {time.time() - start}")


def insert_stops_route_map(trips, stop_times_df):
    start = time.time()
    g = stop_times_df.groupby('stop_id')
    stop_routes_list = list()
    for stop_id, s in g:
        stop_trips = s.trip_id.values
        stop_routes = str(trips[trips.trip_id.isin(stop_trips)]['route_id'].tolist())
        stop_route_map_row = {
            "stop_id": stop_id,
            "routes": stop_routes
        }
        stop_routes_list.append(stop_route_map_row)
    insert_into_table(engine_static, stop_route_map_table, stop_routes_list)
    logger.info(f"inserted stop routes map in {time.time() - start}")


def get_routes_all():
    # global routes_df
    query = routes_table.select()
    routes = execute_query(engine_static_ro, query, True)
    return pd.DataFrame(routes)


def get_route_long_name(route_id, routes_df):
    # global routes_df
    # query = routes_table.select().where(routes_table.c.route_id == route_id)
    # route_long_name = execute_query(engine_static_ro, query).route_long_name
    return routes_df[routes_df.route_id == route_id].route_long_name.squeeze()
    # return route_long_name


def get_route_id(route_long_name, agency, routes_df):
    try:
        val = routes_df[routes_df.route_long_name == route_long_name][routes_df.agency_id == agency.upper()]
        if len(val) == 0:
            val = routes_df[routes_df.route_long_name == route_long_name]
        return int(val.route_id.squeeze())
    except Exception as e:
        return None


def get_route_stops_all():
    query = route_stops_details_table.select()
    stop_details = execute_query(engine_static_ro, query, True)
    return pd.DataFrame(stop_details)


def get_route_stops(route_id, stop_details_df):
    # query = route_stops_details_table.select().where(route_stops_details_table.c.route_id == route_id)
    # stop_details = execute_query(engine_static_ro, query).stop_details
    return literal_eval(stop_details_df[stop_details_df.route_id == route_id].stop_details.squeeze())
    # return literal_eval(stop_details)


def get_route_distance_all():
    query = route_stops_distances_table.select()
    routes = execute_query(engine_static_ro, query, True)
    return pd.DataFrame(routes)


def get_route_stops_distances(route_id, stop_distances_df):
    # query = route_stops_distances_table.select().where(route_stops_distances_table.c.route_id == route_id)
    # stop_distances = execute_query(engine_static_ro, query).stop_distances
    # return literal_eval(stop_distances)
    return literal_eval(stop_distances_df[stop_distances_df.route_id == route_id].stop_distances.squeeze())


def get_stop_details(stop_id):
    query = stops_table.select().where(stops_table.c.stop_id == stop_id)
    stop_details = execute_query(engine_static_ro, query)
    return stop_details


def get_vehicle_details(vehicle_id):
    query = bus_details_table.select().where(bus_details_table.c.vehicle_id == vehicle_id)
    vehicle_details = execute_query(engine_realtime_ro, query, True)
    return vehicle_details


def get_vehicle_details_on_a_route(route_long_name, call_from_bot=False, seconds=None, eta=False):
    if seconds is None:
        query = bus_details_table.select().where(bus_details_table.c.route_long_name == route_long_name)
    else:
        current_time = int(time.time())
        time_threshold = current_time - int(seconds)
        query = bus_details_table.select().where(bus_details_table.c.route_long_name == route_long_name) \
            .where(bus_details_table.c.timestamp >= time_threshold)
    vehicle_details = execute_query(engine_realtime_ro, query, True)
    try:
        route_id = vehicle_details[0]['route_id']
    except:
        route_id = None
    if eta:
        vehicle_ids = [x['vehicle_id'] for x in vehicle_details]
        query = (
            select([bus_eta_table.c.upcoming_stop_idx, bus_eta_table.c.upcoming_stop_id, bus_eta_table.c.eta,
                    bus_eta_table.c.route_id])
            .where(bus_eta_table.c.vehicle_id.in_(vehicle_ids))
            .where(bus_eta_table.c.eta >= 0)
            .where(bus_eta_table.c.eta <= 60)
            .where(bus_eta_table.c.route_id == route_id)
        )
        dets = execute_query(engine_realtime_ro, query, True)
        print(dets)
        result_dict = {}

        for entry in dets:
            stop_idx = entry['upcoming_stop_idx']
            stop_id = entry['upcoming_stop_id']
            eta = entry['eta']

            result_dict.setdefault(stop_id, []).append(eta)
        result_dict_sorted = {stop_id: sorted(etas) for stop_id, etas in result_dict.items()}
        return [{get_stop_details(k)[2]: v} for k, v in result_dict_sorted.items()]
    else:
        if call_from_bot:
            vehicle_details = [{'next_stop_name': get_stop_details(entry['next_stop_id'])[2], **entry} for entry in
                               vehicle_details]
    return vehicle_details


def get_vehicle_details_on_a_route_v2(route_long_name, call_from_bot=False, seconds=None, eta=False):
    response = {}

    current_time = int(time.time()) if seconds is not None else None
    time_threshold = current_time - int(seconds) if seconds is not None else None

    query = bus_details_table.select().where(bus_details_table.c.route_long_name == route_long_name)
    if time_threshold:
        query = query.where(bus_details_table.c.timestamp >= time_threshold)

    vehicle_details = execute_query(engine_realtime_ro, query, True)

    route_id = vehicle_details[0].get('route_id') if vehicle_details else None

    if route_id:
        try:
            stop_details_df = get_route_stops_all()
            stops_sequence_raw = get_route_stops(route_id, stop_details_df)
            stops_sequence_dict = {idx: stop[1] for idx, stop in enumerate(stops_sequence_raw)}
            response = [{value: []} for value in stops_sequence_dict.values()]
        except Exception as e:
            print(e)
            return

    if eta:
        vehicle_ids = [detail['vehicle_id'] for detail in vehicle_details]
        eta_query = select([bus_eta_table.c.upcoming_stop_idx, bus_eta_table.c.eta]) \
            .where(bus_eta_table.c.vehicle_id.in_(vehicle_ids)) \
            .where(bus_eta_table.c.eta >= 0) \
            .where(bus_eta_table.c.eta <= 60) \
            .where(bus_eta_table.c.route_id == route_id)

        etas = execute_query(engine_realtime_ro, eta_query, True)
        result_dict = {}
        for entry in etas:
            stop_idx = entry['upcoming_stop_idx']
            result_dict.setdefault(stop_idx, []).append(entry['eta'])
        result_dict_sorted = {stop_idx: sorted(etas) for stop_idx, etas in result_dict.items()}

        for k, v in result_dict_sorted.items():
            response_key = list(response[k].keys())[0]
            response[k][response_key] = v

        return response

    if call_from_bot:
        vehicle_details = [{'next_stop_name': get_stop_details(entry['next_stop_id'])[2], **entry} for entry in
                           vehicle_details]
    return vehicle_details


def get_vehicle_etas(vehicle_id, with_stops=True):
    query = bus_details_table.select().where(bus_details_table.c.vehicle_id == vehicle_id)
    vehicle_details = execute_query(engine_realtime_ro, query, True)
    # route_id = [x['route_id'] for x in vehicle_details if x['location_next_stop_idx'] > 0][0]
    route_id = vehicle_details[0]['route_id']
    query = bus_eta_table.select().where(bus_eta_table.c.vehicle_id == vehicle_id).where(
        bus_eta_table.c.route_id == route_id)
    vehicle_etas = execute_query(engine_realtime_ro, query, True)
    for v in vehicle_etas:
        if with_stops:
            v['upcoming_stop_name'] = get_stop_details(v['upcoming_stop_id'])[2]
        v['route_long_name'] = get_route_long_name(v['route_id'], get_routes_all())
        v['vehicle_timestamp'] = int(vehicle_details[0]['timestamp'])
    return vehicle_etas


def get_ac_from_color(color):
    if color == 'red' or color == 'blue' or color == 'light_blue':
        return 'ac'
    else:
        return 'nac'


def get_only_route_name(route_long_name):
    return route_long_name.upper().replace('UP', '').replace('DOWN', '').replace('DN', '')


def get_route_terminal_stop(route_id):
    query = route_stops_details_table.select().where(route_stops_details_table.c.route_id == route_id)
    details = execute_query(engine_static_ro, query)
    return literal_eval(details[-1])[-1][1]


def get_route_starting_stop(route_id):
    query = route_stops_details_table.select().where(route_stops_details_table.c.route_id == route_id)
    details = execute_query(engine_static_ro, query)
    return literal_eval(details[-1])[0][1]


def get_all_routes_on_a_stop(stop_id):
    query = stop_route_map_table.select().where(stop_route_map_table.c.stop_id == stop_id)
    stop_details = execute_query(engine_static_ro, query)
    return stop_details


def get_all_routes_given_partial_name(route):
    # route_query = select([routes_table]).where(routes_table.c.route_long_name.like(f'{route}%'))
    route_query = select(routes_table).where(routes_table.c.route_long_name.like(f'{route}%'))
    routes_details = execute_query(engine_static_ro, route_query, True)

    route_name = {row['route_id']: row['route_long_name'] for row in routes_details}
    route_ids = [row['route_id'] for row in routes_details]

    # stops_query = select([route_stops_details_table]).where(route_stops_details_table.c.route_id.in_(route_ids))
    stops_query = select(route_stops_details_table).where(route_stops_details_table.c.route_id.in_(route_ids))
    stop_details = execute_query(engine_static_ro, stops_query, True)

    stops_list = {route['route_id']: ast.literal_eval(route['stop_details']) for route in stop_details}
    terminal_stops_list = {k: v[-1][1] for k, v in stops_list.items()}
    response = []
    # for idx, x in enumerate(stops_list):
    for rid, stops in stops_list.items():
        all_stops = [{'stop_name': y[1], 'stop_id': y[0], 'stop_idx': idx} for idx, y in enumerate(stops)]
        route_info = {'id': rid, 'short_name': route_name[rid],
                      'long_name': f'{get_only_route_name(route_name[rid])} towards {terminal_stops_list[rid]}',
                      'stops': all_stops}
        response.append(route_info)

    return response


def get_frequency_of_routes(route_ids):
    current_time = get_current_time(False)
    query = static_frequency_table.select().where(and_(static_frequency_table.c.route_id.in_(route_ids),
                                                       static_frequency_table.c.start_time <= current_time,
                                                       static_frequency_table.c.end_time > current_time))
    # query = static_frequency_table.select().where(static_frequency_table.c.route_id.in_(route_ids))
    frequency = execute_query(engine_static_ro, query, True)
    return frequency


def get_table_data(table_name):
    table_obj = bus_details_table if table_name == "bus_details" else bus_eta_table
    query = table_obj.select()
    table_data_res = execute_query(engine_realtime_ro, query, all_flag=True)
    return table_data_res


def make_pb_row_dict(vehicle_id, vehicle_lat, vehicle_lon, vehicle_route_id, vehicle_timestamp, pb_timestamp):
    row = {
        "vehicle_id": vehicle_id,
        "vehicle_lat": vehicle_lat,
        "vehicle_lon": vehicle_lon,
        "vehicle_route_id": vehicle_route_id,
        "vehicle_timestamp": vehicle_timestamp,
        "pb_timestamp": pb_timestamp
    }
    return row


def make_bus_details_row_dict(vehicle_id, color, route_id, route_long_name, timestamp, next_stop_idx, next_stop_id,
                              agency, route_len, bus_lat, bus_lon, location_next_stop_idx):
    row = {
        "vehicle_id": vehicle_id,
        "route_id": route_id,
        "route_long_name": route_long_name,
        "timestamp": timestamp,
        "updated_at": get_current_time(True),
        "next_stop_idx": next_stop_idx,
        "next_stop_id": next_stop_id,
        "agency": agency,
        "color": color,
        "route_len": route_len,
        "bus_lat": bus_lat,
        "bus_lon": bus_lon,
        "location_next_stop_idx": location_next_stop_idx
    }
    return row


def make_bus_etas_row_dict(vehicle_id, route_id, upcoming_stop_id, upcoming_stop_idx, stops_in_btw, eta):
    row = {
        "vehicle_id": vehicle_id,
        "route_id": route_id,
        "upcoming_stop_id": upcoming_stop_id,
        "upcoming_stop_idx": upcoming_stop_idx,
        "stops_in_btw": stops_in_btw,
        "eta": eta
    }
    return row


def get_vehicle_upcoming_stops_etas_rows(vehicle_id, vehicle_route_id, vehicle_closest_stop_idx, vehicle_upcoming_stops,
                                         upcoming_stops_etas, vehicle_timestamp, current_time):
    res_list = list()
    # This is changing the eta with vehicle time change
    upcoming_stops_etas = [x - math.floor((current_time - vehicle_timestamp) / 60) for x in upcoming_stops_etas]
    for idx, (upcoming_stop, upcoming_stop_eta) in enumerate(zip(vehicle_upcoming_stops, upcoming_stops_etas)):
        upcoming_stop_id = upcoming_stop[0]
        upcoming_stop_name = upcoming_stop[1]
        stops_in_btw = idx
        upcoming_stop_idx = vehicle_closest_stop_idx + idx

        vehicle_eta_row = make_bus_etas_row_dict(vehicle_id, vehicle_route_id, upcoming_stop_id, upcoming_stop_idx,
                                                 stops_in_btw, upcoming_stop_eta)
        res_list.append(vehicle_eta_row)
    return res_list


def get_vehicle_agency(vehicle_id):
    try:
        return all_fleet_df[all_fleet_df.vehicle_id == vehicle_id].agency.values[0]
    except Exception as e:
        logger.exception(f"Exception in get_vehicle_agency {vehicle_id} : {e}")
        return ''


def get_vehicle_color(vehicle_id):
    try:
        if 'GD' in vehicle_id or 'EV' in vehicle_id:
            return 'light_blue'
        else:
            bus_details = all_fleet_df[all_fleet_df.vehicle_id == vehicle_id].to_dict('records')[0]
            if bus_details['agency'] == 'dimts':
                if bus_details['ac'] == 'ac':
                    return 'blue'
                else:
                    return 'orange'
            else:
                if bus_details['ac'] == 'ac':
                    return 'red'
                else:
                    return 'green'
    except Exception as e:
        logger.exception(f'Exception in get_vehicle_color on {vehicle_id} : {e}')
        return None


def get_vehicle_next_trip(vehicle_id, route_name):
    if route_name.__contains__("CBD"):
        return route_name
    elif route_name.__contains__("UP"):
        return route_name.replace("UP", "DOWN")
    elif route_name.__contains__("DOWN"):
        return route_name.replace("DOWN", "UP")
    return None


def get_vehicle_next_trip_details(vehicle_id, vehicle_timestamp, vehicle_next_route_name, vehicle_agency,
                                  vehicle_lat, vehicle_lon, vehicle_color, vehicle_current_stop_terminal_stop_eta,
                                  routes_df, stop_details_df, stop_distances_df):
    try:
        current_time = get_current_time(True)
        vehicle_next_route_id = get_route_id(vehicle_next_route_name, vehicle_agency, routes_df)
        vehicle_next_route_closest_stop_idx = 0
        vehicle_next_route_stops = get_route_stops(vehicle_next_route_id, stop_details_df)
        vehicle_next_route_len = len(vehicle_next_route_stops)
        vehicle_next_route_next_stop_id = vehicle_next_route_stops[0][0]

        vehicle_upcoming_stops_distances = get_route_stops_distances(vehicle_next_route_id, stop_distances_df)

        vehicle_next_route_upcoming_stops = vehicle_next_route_stops
        vehicle_switchover_constant = vehicle_current_stop_terminal_stop_eta + 10

        vehicle_next_route_segment_speeds = get_route_segment_speeds(vehicle_next_route_id,
                                                                     vehicle_next_route_closest_stop_idx,
                                                                     len(vehicle_upcoming_stops_distances))
        upcoming_next_route_stops_etas = find_eta(vehicle_upcoming_stops_distances,
                                                  vehicle_next_route_segment_speeds, vehicle_timestamp,
                                                  eta_constant=vehicle_switchover_constant)
        vehicle_next_route_bus_details_row = make_bus_details_row_dict(vehicle_id, vehicle_color, vehicle_next_route_id,
                                                                       vehicle_next_route_name,
                                                                       vehicle_timestamp,
                                                                       vehicle_next_route_closest_stop_idx,
                                                                       vehicle_next_route_next_stop_id,
                                                                       vehicle_agency,
                                                                       vehicle_next_route_len, vehicle_lat,
                                                                       vehicle_lon,
                                                                       vehicle_next_route_closest_stop_idx)

        vehicle_next_route_etas_table_list = get_vehicle_upcoming_stops_etas_rows(vehicle_id,
                                                                                  vehicle_next_route_id,
                                                                                  vehicle_next_route_closest_stop_idx,
                                                                                  vehicle_next_route_upcoming_stops,
                                                                                  upcoming_next_route_stops_etas,
                                                                                  vehicle_timestamp, current_time)
        return vehicle_next_route_bus_details_row, vehicle_next_route_etas_table_list
    except Exception as e:
        logger.exception(f'{e} : {vehicle_id}, {vehicle_next_route_id}')
        return None, None


def get_route_segment_speeds_from_api():
    global segment_speeds_dict
    try:
        speed = requests.get(SEGMENT_SPEED_URL).json()
        # segment_speeds_dict = {int(k['route_id']): k['speed_array'] for k in speed}
        segment_speeds_dict = {int(k): v['speed_array'] for k, v in speed.items()}
        return segment_speeds_dict
    except:
        segment_speeds_dict = {}
        return segment_speeds_dict


def get_route_segment_speeds(route_id, nearest_stop_idx, stops_count, segment_speeds_dict):
    # global segment_speeds_dict
    # given route, next_stop_idx and stops_count
    # fetches segment speeds
    # return stopwise speed
    if route_id in segment_speeds_dict:
        return segment_speeds_dict[route_id][nearest_stop_idx:]
    else:
        return [21 for _ in range(stops_count)]


def calc_eta(distance, avg_bus_ms):
    # m_dist = distance * 1000
    eta = round((distance / avg_bus_ms) * 60)
    print(eta, distance, avg_bus_ms)
    return max(1, eta)


def find_eta(upcoming_stops_distances, segment_speeds, data_timestamp, eta_constant=0):
    upcoming_stops_etas = list()
    stop_eta = 0
    cumulative_distance = 0
    for stop_distance, speed in zip(upcoming_stops_distances, segment_speeds):
        cumulative_distance = (stop_distance + 0.1 * stop_distance)
        stop_eta += eta_constant + calc_eta(cumulative_distance, speed)
        upcoming_stops_etas.append(stop_eta)
    return upcoming_stops_etas


def update_eta(data_timestamp, last_processing_timestamp):
    cur_time = time.time()
    t1 = (cur_time - last_processing_timestamp)
    t2 = (cur_time - data_timestamp)
    updated_time = math.floor((t1 + t2) / 60)
    return updated_time


def find_closest_stop_in_route(bus_coords, vehicle_route_stop_list):
    v_lat = bus_coords[0]
    v_lng = bus_coords[1]

    stops_lats = list()
    stops_lngs = list()

    for i in range(len(vehicle_route_stop_list)):
        stops_lats.append(vehicle_route_stop_list[i][2])
        stops_lngs.append(vehicle_route_stop_list[i][3])

    stst = 6367 * 2 * np.arcsin(np.sqrt(
        np.sin((np.radians(stops_lats) - math.radians(v_lat)) / 2) ** 2 + math.cos(
            math.radians(v_lat)) * np.cos(np.radians(stops_lats)) * np.sin(
            (np.radians(stops_lngs) - math.radians(v_lng)) / 2) ** 2))
    sorted_indices = np.argsort(stst)
    first_closest_stop = sorted_indices[0]
    second_closest_stop = sorted_indices[1]
    closest_stop_idx = first_closest_stop if first_closest_stop > second_closest_stop else second_closest_stop
    return int(closest_stop_idx), float(stst[closest_stop_idx])


def set_init():
    gtfs_dir = "./data/gtfs/"
    routes, trips, stops, stop_times = read_static_files(gtfs_dir)
    insert_routes(routes_df=routes)
    frequency_file = pd.read_csv('data/static/frequency_routewise_w_route_ids.csv')
    insert_static_frequency_data(frequency_file)
    # insert_routes(routes_df=routes)
    insert_route_stops_details(routes, trips, stops, stop_times)
    insert_route_stops_distances(routes, trips, stops, stop_times)
    insert_stops_route_map(trips, stop_times)
    get_next_stop(routes, trips, stops, stop_times)
    insert_stops(stops)


def empty_bus_details():
    start = time.time()
    connection = engine_realtime.connect()
    connection.execute(bus_details_table.delete())
    connection.close()
    logger.info(f"emptied bus details in {time.time() - start}")


def empty_bus_etas():
    start = time.time()
    connection = engine_realtime.connect()
    connection.execute(bus_eta_table.delete())
    connection.close()
    logger.info(f"emptied bus etas in {time.time() - start}")


def insert_into_bus_details(bus_details_list):
    start = time.time()
    connection = engine_realtime.connect()
    transaction = connection.begin()
    for bus_details_dict in bus_details_list:
        upsert_bus_details_table(connection, bus_details_table, bus_details_dict)
    transaction.commit()
    connection.close()


def insert_bus_etas_table(buses, bus_etas_list):
    start = time.time()
    connection = engine_realtime.connect()
    connection.execute(bus_eta_table.delete().where(bus_eta_table.c.vehicle_id.in_(buses)))
    connection.close()
    logger.info(f"deleted bus etas in {time.time() - start}")
    insert_into_table(engine_realtime, bus_eta_table, bus_etas_list)
    logger.info(f"inserted bus etas in {time.time() - start}")


def insert_pb_table(buses, pb_table_list):
    start = time.time()
    connection = engine_pb.connect()
    connection.execute(pb_data_table.delete().where(pb_data_table.c.vehicle_id.in_(buses)))
    connection.close()
    logger.info(f"deleted from pb db in {time.time() - start}")
    connection = engine_pb.connect()
    try:
        connection.execute(pb_data_table.insert(), pb_table_list)
    except Exception as e:
        logger.exception(f'Exception in insert_pb : {e}')
    connection.close()
    logger.info(f"inserted in pb db in {time.time() - start}")


# TODO : Bug in this function - No bugs here
def get_upcoming_buses_on_a_stop(all_buses_raw_data, current_time, stop_id):
    upcoming_buses = OrderedDict()
    df = pd.DataFrame(all_buses_raw_data)
    logger.info(f'timestamp received - {current_time}')
    try:
        logger.info(f'Received {len(df)} in time comparison')
        df = df[current_time - df.timestamp <= drop_time]
        logger.info(f'Dropped and left with {len(df)}')
    except Exception as e:
        logger.exception(f'Empty df {e} in get_upcoming_buses_on_a_stop for {stop_id}')
        return {}
    # time_diff = current_time - b['timestamp']
    try:
        df.drop(df[df.eta > max_eta].index, inplace=True)
        df.drop(df[df.eta < min_eta].index, inplace=True)
        df = df.sort_values('eta')
        g = df.groupby('route_long_name', sort=False)
        for route, buses in g:
            # logger.info(f'Received {len(buses)} buses in group')
            # logger.info(f'Dropped buses and left with {len(buses)}')
            sorted_values = buses.sort_values('eta').to_dict('records')
            if len(buses) > 0:
                # upcoming_buses[get_route_long_name(route)] = sorted_values
                upcoming_buses[route] = sorted_values
        del df
        logger.info(f'returning {len(upcoming_buses)} buses')
        return upcoming_buses
    except Exception as e:
        logger.exception(f'exception in get_upcoming_buses_on_a_stop, {e}')
        return {}


def get_all_buses_coming_on_given_stop(stop_id):
    start = time.time()
    join_criteria = bus_eta_table.join(bus_details_table,
                                       (bus_eta_table.c.vehicle_id == bus_details_table.c.vehicle_id) & (
                                               bus_eta_table.c.route_id == bus_details_table.c.route_id))
    # query = bus_eta_table.select([bus_eta_table, bus_details_table]).select_from(join_criteria).where(bus_eta_table.c.upcoming_stop_id == stop_id)
    query = select([bus_eta_table, bus_details_table.c.color, bus_details_table.c.agency,
                    bus_details_table.c.route_long_name, bus_details_table.c.timestamp]).select_from(join_criteria). \
        where(bus_eta_table.c.upcoming_stop_id == stop_id)
    upcoming_buses = list()
    idx = 0
    while len(upcoming_buses) == 0:
        all_buses_raw_data = execute_query(engine_realtime_ro, query, True)
        logger.info(f"got data in {time.time() - start}")
        upcoming_buses = get_upcoming_buses_on_a_stop(all_buses_raw_data, get_current_time(True), stop_id)
        logger.info(f"got data in {time.time() - start}")
        if idx == 5:
            return {}
        time.sleep(0.1)
        idx += 1
    return upcoming_buses


def get_merged_data(only_next_stop=False):
    start = time.time()
    join_criteria = bus_eta_table.join(bus_details_table,
                                       (bus_eta_table.c.vehicle_id == bus_details_table.c.vehicle_id) & (
                                               bus_eta_table.c.route_id == bus_details_table.c.route_id))
    if not only_next_stop:
        query = select(
            [bus_eta_table.c.vehicle_id, bus_eta_table.c.route_id, bus_eta_table.c.eta,
             bus_eta_table.c.upcoming_stop_id,
             bus_eta_table.c.upcoming_stop_idx, bus_details_table.c.route_len,
             bus_details_table.c.route_long_name]).select_from(join_criteria)
    else:
        query = (select(
            [bus_eta_table.c.vehicle_id, bus_eta_table.c.route_id, bus_eta_table.c.eta,
             bus_eta_table.c.upcoming_stop_id, bus_eta_table.c.upcoming_stop_idx,
             bus_details_table.c.route_len, bus_details_table.c.bus_lat, bus_details_table.c.bus_lon,
             bus_details_table.c.route_long_name, bus_details_table.c.timestamp, bus_details_table.c.updated_at])
                 .select_from(join_criteria))
    upcoming_buses = list()
    idx = 0
    while len(upcoming_buses) == 0:
        all_buses_raw_data = execute_query(engine_realtime_ro, query, True)
        logger.info(f"got data in {time.time() - start}")
        if only_next_stop:
            upcoming_buses_dict = {}
            for bus in all_buses_raw_data:
                if bus['vehicle_id'] not in upcoming_buses_dict:
                    upcoming_buses_dict[bus['vehicle_id']] = bus
            upcoming_buses = pd.DataFrame(upcoming_buses_dict).T.to_dict('records')
        else:
            upcoming_buses = pd.DataFrame(all_buses_raw_data).to_dict('records')
        logger.info(f"got data in {time.time() - start}")
        if idx == 5:
            return {}
        time.sleep(0.1)
        idx += 1
    return upcoming_buses


def get_all_buses_coming_on_given_stops(stop_id):
    start = time.time()
    join_criteria = bus_eta_table.join(bus_details_table,
                                       (bus_eta_table.c.vehicle_id == bus_details_table.c.vehicle_id) & (
                                               bus_eta_table.c.route_id == bus_details_table.c.route_id))
    query = select([bus_eta_table, bus_details_table.c.color, bus_details_table.c.agency,
                    bus_details_table.c.route_long_name, bus_details_table.c.timestamp]).select_from(join_criteria). \
        where(bus_eta_table.c.upcoming_stop_id.in_(stop_id))
    # print(query)
    upcoming_buses = list()
    idx = 0
    while len(upcoming_buses) == 0:
        all_buses_raw_data = execute_query(engine_realtime_ro, query, True)
        logger.info(f"got data in {time.time() - start}")
        upcoming_buses = get_upcoming_buses_on_a_stop(all_buses_raw_data, get_current_time(True), stop_id)
        logger.info(f"got data in {time.time() - start}")
        if idx == 5:
            return {}
        time.sleep(0.1)
        idx += 1
    return upcoming_buses


def get_stops():
    query = stops_table.select()
    stops = execute_query(engine_static_ro, query, True)
    return stops


def convert_epoch_to_readable(epoch):
    return datetime.datetime.fromtimestamp(epoch).strftime('%H:%M:%S')


def make_etas_resp(buses, current_time):
    etas = []
    for b in buses:
        time_diff = current_time - b['timestamp']
        if time_diff < drop_time:
            etas.append(
                {'ac': get_ac_from_color(b['color']), 'agency': b['agency'], 'color': b['color'], 'eta': b['eta'],
                 'vehicle_id': b['vehicle_id'], 'timestamp': b['timestamp']})
        else:
            logger.info(f'dropped {b}')
    return etas


def make_buses_response(buses):
    buses_ = []
    current_time = get_current_time(True)
    for route, buses in buses.items():
        etas = make_etas_resp(buses, current_time)
        if len(etas) > 0:
            buses_.append(
                {'etas': make_etas_resp(buses, current_time), 'route_id': buses[0]['route_id'],
                 'route_desc': get_only_route_name(route),
                 'route_long_name': route,
                 'terminal_stop': get_route_terminal_stop(buses[0]['route_id']),
                 'starting_stop': get_route_starting_stop(buses[0]['route_id'])})
        # print(route, buses)
    return buses_


def make_static_response(stop_id, current_routes):
    route_long_name = [v for x in current_routes for k, v in x.items()]
    try:
        all_routes = literal_eval(get_all_routes_on_a_stop(stop_id)[2])
    except Exception as e:
        all_routes = []
    routes_not_in_current = list(set(all_routes).difference(set([k for x in current_routes for k, v in x.items()])))
    static_frequency = get_frequency_of_routes(routes_not_in_current)
    static_frequency = sorted(static_frequency, key=lambda k: k['frequency'])
    return [{'route_long_name': get_only_route_name(x['route_long_name']), 'frequency': x['frequency'],
             'terminal_stop': get_route_terminal_stop(x['route_id']), 'agency': x['agency']} for x in static_frequency
            if x['route_long_name'] not in route_long_name]


def get_map(vehicle_details, stop_details, pis_route):
    m = folium.Map(location=[stop_details[4], stop_details[5]], zoom_start=14, tiles="Cartodb Positron")
    folium.Marker([stop_details[4], stop_details[5]], popup=stop_details[2], icon=folium.Icon(color='red')).add_to(m)
    folium.Marker([vehicle_details['bus_lat'], vehicle_details['bus_lon']],
                  popup=f"{vehicle_details['vehicle_id']}\n{vehicle_details['route_long_name']}\n{get_current_time(True) - vehicle_details['timestamp']} sec\n\nPIS : \n{pis_route}\n",
                  icon=folium.Icon(vehicle_details['color'])).add_to(m)
    return m._repr_html_()


def get_nearby_stop_bus(query_coords):
    smaller_radius = 100  # in metre
    bus_stops_df = pd.DataFrame(get_stops())
    stops = []
    try:
        q_lat = float(query_coords[0])
        q_lng = float(query_coords[1])

        vehicle_lats = bus_stops_df['stop_lat'].values.astype(float)
        vehicle_lngs = bus_stops_df['stop_lon'].values.astype(float)

        stst = 6367000 * 2 * np.arcsin(np.sqrt(
            np.sin((np.radians(vehicle_lats) - math.radians(q_lat)) / 2) ** 2 + math.cos(
                math.radians(q_lat)) * np.cos(np.radians(vehicle_lats)) * np.sin(
                (np.radians(vehicle_lngs) - math.radians(q_lng)) / 2) ** 2))

        bus_record_indices_within_radius = []
        while len(bus_record_indices_within_radius) < 1:
            bus_record_indices_within_radius = np.where(stst <= smaller_radius)[0]
            smaller_radius = 2 * smaller_radius

        distances_within_radius = stst[bus_record_indices_within_radius]

        res = bus_stops_df.iloc[bus_record_indices_within_radius]

        for row, distance in zip(res.itertuples(index=False), distances_within_radius):
            stops.append({
                'id': row.stop_id,
                'name': row.stop_name,
                'next_stop': row.next_stop_name,
                'distance': round(distance, 2)
            })
        stops.sort(key=lambda x: x['distance'])
        return stops
    except Exception as e:
        print(e)
        return stops, 400


if __name__ == '__main__':
    # pass
    # get_all_routes_given_partial_name('x')
    set_init()
    # get_from_table(engine_static, stop_route_map_table, filter_dict={"stop_id": "0"})
    # print(get_route_stops_distances(1))
    # get_all_buses_coming_on_given_stop(469)
    # get_vehicle_agency('DL1PC5335')
    # get_vehicle_color('DL1PC5335')

# emptied bus details in 0.0008401870727539062
# logger_main - 12-Jan-23 14:51:28 - INFO - emptied bus etas in 0.0005600452423095703

# With INDEX
# processed pb for 3264 buses in 42.415589809417725
# logger_main - 12-Jan-23 14:52:16 - INFO - inserted bus details in 5.930917024612427
# logger_main - 12-Jan-23 14:52:17 - INFO - deleted bus etas in 0.5743489265441895
# logger_main - 12-Jan-23 14:52:19 - INFO - inserted bus etas in 2.510442018508911
# Page loading - ~287 ms


# Without INDEX
# processed pb for 3212 buses in 32.27326583862305
# logger_main - 12-Jan-23 15:52:01 - INFO - inserted bus details in 3.6805880069732666
# logger_main - 12-Jan-23 15:52:02 - INFO - deleted bus etas in 0.6009998321533203
# logger_main - 12-Jan-23 15:52:03 - INFO - inserted bus etas in 1.852660894393921
# Page loading - ~370 ms
