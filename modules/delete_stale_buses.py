import sys

sys.path.insert(0, 'home/ubuntu/websites/pis_v2/modules')
sys.path.insert(0, '/home/ubuntu/apps/pis_v2/modules')

from modules.utils import *


def delete_stale_buses():
    current_time = get_current_time(True)
    start = time.time()
    query = bus_details_table.select().where(current_time - bus_details_table.c.timestamp > drop_time)
    try:
        vehicle_ids = list(set([x['vehicle_id'] for x in execute_query(engine_realtime_ro, query, True)]))
        e = {'vehicle_id': '',
             'comment': f'deleted stale buses at {datetime.datetime.now()}, list of buses {vehicle_ids}'}
        make_vehicle_log_from_exception(e)
        logger.info(f"selected {len(vehicle_ids)} vehicle_ids in {time.time() - start}")
        connection = engine_realtime.connect()
        connection_pb = engine_pb.connect()
        connection.execute(bus_details_table.delete().where(bus_details_table.c.vehicle_id.in_(vehicle_ids))
                           .execution_options(autocommit=True))
        connection.execute(bus_eta_table.delete().where(bus_eta_table.c.vehicle_id.in_(vehicle_ids))
                           .execution_options(autocommit=True))
        connection_pb.execute(pb_data_table.delete().where(pb_data_table.c.vehicle_id.in_(vehicle_ids))
                              .execution_options(autocommit=True))
        connection.close()
        connection_pb.close()
        logger.info(f"deleted bus etas in {time.time() - start}")
    except Exception as e:
        logger.exception(f'Exception in delete_stale_buses. {e}')
    print('delete_stale_buses Completed')


def driver_code():
    delete_stale_buses()


if __name__ == '__main__':
    driver_code()
    time.sleep(300)
