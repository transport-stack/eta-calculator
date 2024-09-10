import shutil
import sys

from db_models import engine_pb_ro

sys.path.insert(0, '/home/ubuntu/websites/pis_v2/')
sys.path.insert(0, '/home/ubuntu/apps/pis_v2/')

from utils import *
from env_main import DB_PATH_REALTIME, DB_PATH_REALTIME_TEMP, NEXT_TRIP_URL, CALCULATE_NEXT_TRIP

error = {}


def get_next_trip_data():
    # next_trips_list = requests.get(NEXT_TRIP_URL).json()
    try:
        next_trips_list = [x for x in requests.get(NEXT_TRIP_URL).json() if x['route_id'] is not None]
    except Exception as e:
        next_trips_list = []
        print(e)
    print('Found next_trips')
    return next_trips_list


def get_pb_data():
    query = pb_data_table.select()
    data = []
    while len(data) == 0:  # when db locked
        data = execute_query(engine_pb_ro, query, True)
        time.sleep(0.1)
    return data


def find_upcoming_stops(route_stops, curr_stop_index):
    # finds the next + upcoming stops for a bus
    # also returns ETAs for these stops
    return route_stops[curr_stop_index:]


def process_proto_buffer_entity(entity, current_time, vehicle_next_route_name, routes_df, stop_details_df,
                                stop_distances_df, route_segment_speeds_dict, ):
    try:
        vehicle_id, vehicle_lat, vehicle_lon, vehicle_route_id, vehicle_timestamp, pb_time = \
            entity['vehicle_id'], entity['vehicle_lat'], entity['vehicle_lon'], entity['vehicle_route_id'], \
                entity['vehicle_timestamp'], entity['pb_timestamp']

        if vehicle_id is None or vehicle_route_id is None or isinstance(vehicle_id, bytes):
            return

        vehicle_route_long_name = get_route_long_name(vehicle_route_id, routes_df)
        vehicle_route_stops = get_route_stops(vehicle_route_id, stop_details_df)
        vehicle_route_len = len(vehicle_route_stops)
        vehicle_route_stops_distances = get_route_stops_distances(vehicle_route_id, stop_distances_df)

        vehicle_agency, vehicle_color = get_vehicle_agency(vehicle_id), get_vehicle_color(vehicle_id)

        vehicle_closest_stop_idx, vehicle_closest_stop_distance = find_closest_stop_in_route(
            (vehicle_lat, vehicle_lon),
            vehicle_route_stops)
        vehicle_upcoming_stops = find_upcoming_stops(vehicle_route_stops, vehicle_closest_stop_idx)
        vehicle_next_stop_id = vehicle_upcoming_stops[0][0]
        vehicle_upcoming_stops_distances = find_upcoming_stops(vehicle_route_stops_distances,
                                                               vehicle_closest_stop_idx)
        vehicle_upcoming_stops_distances.insert(0, vehicle_closest_stop_distance)

        segment_speeds = get_route_segment_speeds(vehicle_route_id, vehicle_closest_stop_idx,
                                                  len(vehicle_upcoming_stops_distances), route_segment_speeds_dict)
        upcoming_stops_etas = find_eta(vehicle_upcoming_stops_distances, segment_speeds, vehicle_timestamp)

        bus_details_row = [make_bus_details_row_dict(vehicle_id, vehicle_color, vehicle_route_id,
                                                     vehicle_route_long_name, vehicle_timestamp,
                                                     vehicle_closest_stop_idx, vehicle_next_stop_id,
                                                     vehicle_agency, vehicle_route_len, vehicle_lat,
                                                     vehicle_lon, vehicle_closest_stop_idx)]

        vehicle_etas_table_list = get_vehicle_upcoming_stops_etas_rows(vehicle_id, vehicle_route_id,
                                                                       vehicle_closest_stop_idx,
                                                                       vehicle_upcoming_stops,
                                                                       upcoming_stops_etas, vehicle_timestamp,
                                                                       current_time)
        e = {'vehicle_id': vehicle_id,
             'comment': f'added for insertion at {datetime.datetime.now()} with route {vehicle_route_long_name} and'
                        f' pb_time {pb_time}'}
        make_vehicle_log_from_exception(e)

        if CALCULATE_NEXT_TRIP:
            logger.info('Calculating for next trip')
            try:
                # vehicle_next_route_name = get_vehicle_next_trip(vehicle_id, vehicle_route_long_name)
                if vehicle_next_route_name is not None:  # For Next Trip
                    print(vehicle_id, vehicle_next_route_name)
                    if len(upcoming_stops_etas) > 0:
                        vehicle_current_stop_terminal_stop_eta = upcoming_stops_etas[
                            -1]  # TODO : This list is empty, hence exception
                    else:
                        vehicle_current_stop_terminal_stop_eta = []

                    vehicle_next_route_bus_details_row, vehicle_next_route_etas_table_list = \
                        get_vehicle_next_trip_details(
                            vehicle_id, vehicle_timestamp, vehicle_next_route_name, vehicle_agency, vehicle_lat,
                            vehicle_lon, vehicle_color, vehicle_current_stop_terminal_stop_eta, routes_df,
                            stop_details_df, stop_distances_df)

                    if vehicle_next_route_bus_details_row is not None:
                        bus_details_row.append(vehicle_next_route_bus_details_row)
                        vehicle_etas_table_list.extend(vehicle_next_route_etas_table_list)

            except Exception as e:
                # raise
                logger.error(f'some error in next trip code {e}')

        return [bus_details_row, vehicle_etas_table_list, vehicle_id]

    except Exception as e:
        # raise
        logger.error(f"some error occurred in processing pb {e}")
    return None


from multiprocessing import Pool, cpu_count

# n_processors = cpu_count() - 1
n_processors = 1
print(f'Number of CPUs using: {n_processors}')


def process_pb(routes_df, stop_details_df, stop_distances_df):
    # iterates over proto buffer for calculating ETAs
    start = time.time()
    pb_feed = get_pb_data()
    bus_details_table_list = list()
    bus_etas_table_list = list()
    pb_buses = list()
    current_time = get_current_time(True)
    route_segment_speeds_dict = get_route_segment_speeds_from_api()
    # start multiprocessing here
    results = []
    args_for_process_protobuffer_entity = [(entity, current_time,
                                            get_vehicle_next_trip(entity['vehicle_id'], next_trips_list,), routes_df,
                                            stop_details_df, stop_distances_df, route_segment_speeds_dict,) for
                                           entity in pb_feed]
    with Pool(n_processors) as p:
        results = p.starmap(process_proto_buffer_entity, args_for_process_protobuffer_entity)
    # results = [process_protobuffer_entity(*arg) for arg in args_for_process_protobuffer_entity]

    for result in results:
        try:
            bus_details_table_list.append(result[0])
            bus_etas_table_list.extend(result[1])
            pb_buses.append(result[2])
        except Exception as e:
            print(f'Exception in process_pb : {e}')

    logger.error(f"processed pb for {len(pb_feed)} buses in {time.time() - start}")
    return pb_buses, bus_details_table_list, bus_etas_table_list


# schedule.every(5).minutes.do(delete_stale_buses)


def get_vehicle_next_trip(vehicle_id, next_trips_list):
    try:
        if vehicle_id in [x['id'] for x in next_trips_list]:
            return [x['route_name'] for x in next_trips_list if x['id'] == vehicle_id][0]
        else:
            return None
    except:
        return None


def replace_db():
    shutil.copyfile(DB_PATH_REALTIME_TEMP, DB_PATH_REALTIME)


if __name__ == '__main__':
    # for i in range(10):
    #     logger.info(str(i))
    empty_bus_details()
    empty_bus_etas()
    routes_df = get_routes_all()
    stop_details_df = get_route_stops_all()
    stop_distances_df = get_route_distance_all()
    idx = 0
    while True:
        # schedule.run_pending()
        time.sleep(1)
        logger.info(f'iteration dump_db #{idx}')
        if CALCULATE_NEXT_TRIP:
            next_trips_list = get_next_trip_data()
        else:
            next_trips_list = []
        updated_buses, bus_details, bus_etas = process_pb(routes_df, stop_details_df, stop_distances_df)
        insert_into_bus_details(bus_details)
        insert_bus_etas_table(updated_buses, bus_etas)
        replace_db()
        idx += 1
        # break
