import sys

sys.path.insert(0, '/home/ubuntu/websites/pis_v2')
sys.path.insert(0, '/home/ubuntu/apps/pis_v2')

import requests
from google.transit import gtfs_realtime_pb2

from modules.utils import *
from env_main import *

error = {}


def read_pb(pb_url_merged):
    # reads protobuffer and returns vehicle data
    feed = gtfs_realtime_pb2.FeedMessage()
    try:
        response = requests.get(pb_url_merged)
        feed.ParseFromString(response.content)
    except TimeoutError:
        logger.error('URL Timeout')
    except requests.exceptions.ConnectionError:
        logger.error('Max retries exceeded')
    except Exception as e:
        logger.error('Decode error : {}'.format(e))
    return feed


def get_pb_entity_data(entity):
    # given an entity object from pb returns lat, lng, timestamp, route, vehicle_id
    vehicle_id = entity.vehicle.vehicle.id
    e = {'vehicle_id': vehicle_id, 'comment': f'found in pb at {datetime.datetime.now()}'}
    make_vehicle_log_from_exception(e)
    vehicle_lat = entity.vehicle.position.latitude
    vehicle_lon = entity.vehicle.position.longitude
    try:
        vehicle_route_id = str(int(float(entity.vehicle.trip.route_id)))
    except Exception as e:
        print(vehicle_id, entity.vehicle.trip.route_id)
        logger.exception("Exception occurred : {}".format(e))
        vehicle_route_id = None
    vehicle_timestamp = entity.vehicle.timestamp
    return vehicle_id, vehicle_lat, vehicle_lon, vehicle_route_id, vehicle_timestamp


def process_pb():
    start = time.time()
    pb_feed = read_pb(PB_URL)
    pb_buses = list()
    pb_table_list = list()
    pb_time = get_current_time(True)
    for entity in pb_feed.entity:
        try:
            vehicle_id, vehicle_lat, vehicle_lon, vehicle_route_id, vehicle_timestamp = get_pb_entity_data(entity)
            if vehicle_id in pb_buses:
                e = {'vehicle_id': vehicle_id, 'comment': f'duplicate vehicle_id in pb found at {datetime.datetime.now()}'}
                make_vehicle_log_from_exception(e)
                continue

            if vehicle_id is None or vehicle_id == '' or vehicle_route_id is None or vehicle_route_id == '':
                e = {'vehicle_id': vehicle_id, 'comment': f'found blank entry again in pb at {datetime.datetime.now()}'}
                make_vehicle_log_from_exception(e)
                continue

            # if vehicle_id == '' or vehicle_route_id is None:
            #     e = {'vehicle_id': vehicle_id, 'comment': f'found blank entry again in pb at {datetime.datetime.now()}'}
            #     make_vehicle_log_from_exception(e)
            #     continue

            pb_row = make_pb_row_dict(vehicle_id, vehicle_lat, vehicle_lon, vehicle_route_id, vehicle_timestamp, pb_time)

            e = {'vehicle_id': vehicle_id, 'comment': f'added in db at {datetime.datetime.now()}'}
            make_vehicle_log_from_exception(e)
            pb_buses.append(vehicle_id)
            pb_table_list.append(pb_row)

        except Exception as e:
            logger.error(f"some error occurred in processing pb {e}")
    logger.info(f"processed pb for {len(pb_feed.entity)} buses in {time.time() - start}")
    return pb_buses, pb_table_list


def insert_data_in_db(pb_table_list, pb_buses):
    insert_pb_table(pb_buses, pb_table_list)


def driver_code():
    # idx = 0
    # logger.info(f'iteration process_pb #{idx}')
    pb_buses, pb_table_list = process_pb()
    insert_data_in_db(pb_table_list, pb_buses)
    # idx += 1


if __name__ == '__main__':
    idx = 0
    while True:
        logger.info(f'iteration process_pb #{idx}')
        pb_buses, pb_table_list = process_pb()
        insert_data_in_db(pb_table_list, pb_buses)
        idx += 1
        time.sleep(10)
