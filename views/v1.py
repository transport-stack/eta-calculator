import json
import logging
from datetime import timedelta, datetime

from flask import Blueprint, request, render_template, jsonify, make_response
from flask_restx import Api, Resource, fields

from env_main import X_API_KEY
from modules.logger_main import make_vehicle_log_from_exception
from modules.utils import get_all_buses_coming_on_given_stop, get_stop_details, make_buses_response, \
    make_static_response, get_stops, get_map, get_vehicle_details, get_table_data, get_vehicle_etas, \
    get_vehicle_details_on_a_route, get_all_buses_coming_on_given_stops, get_merged_data, \
    get_all_routes_given_partial_name, get_current_time

blueprint = Blueprint('views_v1', __name__, template_folder='templates')

api = Api(blueprint, doc='/swagger-ui', title="ETA calculator", version="1.0", description="ETA calculator endpoints")

ns = api.namespace('api', description='ETA calculator end points for bus and stops')

stop_ids_mapping = {
    2449: (2449, 1295, 4296),
    1295: (2449, 1295, 4296),
    4296: (2449, 1295, 4296),
    134: (134, 3066),
    3066: (134, 3066),
    1406: (1406, 1407, 16991),
    1407: (1406, 1407, 16991),
    16991: (1406, 1407, 16991),
    16838: (16838, 16837, 15604, 16995, 1710, 1709),
    1710: (16838, 16837, 15604, 16995, 1710, 1709),
    1709: (16838, 16837, 15604, 16995, 1710, 1709),
    16837: (16838, 16837, 15604, 16995, 1710, 1709),
    15604: (16838, 16837, 15604, 16995, 1710, 1709),
    16995: (16838, 16837, 15604, 16995, 1710, 1709)
}


@blueprint.route('/', methods=['GET'])
def home():
    all_stops = get_stops()
    return render_template('views/all_stops.html', stops=all_stops)


@blueprint.route('/get_buses_arriving_at_stop', methods=['GET'])
def get_buses_arriving_at_stop():
    args = request.args
    stop_id = args['stopid']
    if int(stop_id) in stop_ids_mapping:
        buses = get_all_buses_coming_on_given_stops(stop_ids_mapping[int(stop_id)])
    else:
        buses = get_all_buses_coming_on_given_stop(stop_id)
    stop_details = get_stop_details(stop_id)
    stop_name = stop_details.stop_name
    next_stop_name = stop_details.next_stop_name
    refresh_time = 30 if len(buses) > 0 else 2
    update_time = (datetime.utcnow() + timedelta(hours=5, minutes=30)).time().strftime('%I:%M %p')
    stops_resp = {
        'name': stop_name,
        'next_stop': 'Towards ' + next_stop_name,
        'updated_at': update_time,
        'refresh_time': refresh_time,
        'coming_show_start': 6,
        'coming_show_end': -2,
        'max_bus_count': 2,
        'update_time': update_time
    }

    buses_ = make_buses_response(buses)
    resp = {
        "message": '',
        "description": '',
        "stop": stops_resp,
        "buses": buses_,
        "static": make_static_response(stop_id, [{x['route_id']: x['route_long_name']} for x in buses_])
    }

    e = {'vehicle_id': '',
         'comment': f'get_buses_arriving_at_stop sent at {datetime.now()}, buses {buses_}'}
    make_vehicle_log_from_exception(e)

    return render_template('views/pis_index.html', response=resp, stop_id=stop_id)


@blueprint.route('/all_rt_buses', methods=['GET'])
def all_rt_buses():
    vehicle_details = get_table_data('bus_details')
    return json.dumps(vehicle_details), 200, {'ContentType': 'application/json'}


@blueprint.route('/get_bus_data_new', methods=['GET'])
def get_bus_data_new():
    if request.method == 'GET':
        args = request.args
        vehicle_id = args['vehicle_id']
        vehicle_details = get_vehicle_details(vehicle_id)
        return json.dumps(vehicle_details), 200, {'ContentType': 'application/json'}
    else:
        return json.dumps({'message': 'method not allowed'}), 405


@blueprint.route('/all_rt_buses_data', methods=['GET'])
def all_rt_buses_data():
    # vehicle_details = get_table_data('bus_eta')
    vehicle_details = get_merged_data()
    return json.dumps(vehicle_details), 200, {'ContentType': 'application/json'}


# Define the /get_bus_eta route for GET request with Swagger documentation
@ns.route('/v1/bus/etas')
class GetBusETA(Resource):
    @api.param('vehicle_id', 'The ID of the bus vehicle', required=True)
    @api.param('vehicle_id', 'The ID of the bus vehicle', example='DL1PC8355, DL1PC9500', required=True)
    @api.doc(params={'x-api-key': {'in': 'header', 'description': 'API Key', 'required': True}})
    @api.response(200, 'Success')
    @api.response(400, 'Validation Error')
    @api.response(405, 'Method Not Allowed')
    @api.response(401, 'Unauthorized')
    def get(self):
        """Fetches ETA of a specific bus vehicle"""
        api_key = request.headers.get('x-api-key')
        if api_key not in X_API_KEY:
            return make_response(jsonify({'message': 'Unauthorized: Invalid API key'}), 401)

        args = request.args
        vehicle_id = args.get('vehicle_id')
        if not vehicle_id:
            return make_response(jsonify({'message': "vehicle_id is required"}), 400, {'ContentType': 'application/json'})

        vehicle_etas = get_vehicle_etas(vehicle_id)
        if vehicle_etas:
            resp = {"data": vehicle_etas, 'message': 'success', 'description': ''}
            return make_response(jsonify(resp), 200)
        else:
            resp = {"data": [], 'message': 'success', 'description': 'vehicle_id not found'}
            return make_response(jsonify(resp), 400, {'ContentType': 'application/json'})


bus_eta_model = api.model('BusETA', {
    'stop_id': fields.Integer(required=True, description="ID of the bus stop")
})


@ns.route('/v1/stop/etas')
class GetBusesETA(Resource):
    @api.param('stop_id', 'The ID of the bus stop from GTFS.')
    @api.param('stop_id', 'The ID of the bus stop from GTFS', example='469')
    @api.doc(params={'x-api-key': {'in': 'header', 'description': 'API Key', 'required': True}})
    @api.response(200, 'Success')
    @api.response(400, 'Validation Error')
    @api.response(401, 'Unauthorized')
    def get(self):
        """Fetches ETA on a specific bus stop"""

        api_key = request.headers.get('x-api-key')
        if api_key not in X_API_KEY:
            return make_response(jsonify({'message': 'Unauthorized: Invalid API key'}), 401)

        stop_id = request.args.get('stop_id')
        buses = get_all_buses_coming_on_given_stop(stop_id)
        refresh_time = 30 * 1000 if len(buses) > 0 else 30000
        update_time = (datetime.utcnow() + timedelta(hours=5, minutes=30)).time().strftime('%I:%M %p')
        try:
            stop_details = get_stop_details(stop_id)
            stop_name = stop_details.stop_name
        except:
            print(f'Error in get_buses_eta : {stop_id} not found')
            resp = {
                "message": 'success',
                "description": 'Stop info not found.',
                "stop": {
                    'name': '',
                    'next_stop': '',
                    'updated_at': update_time,
                    'refresh_time': refresh_time,
                    'coming_show_start': 6,
                    'coming_show_end': -2,
                    'max_bus_count': 2,
                    'update_time': update_time
                },
                "buses": []
            }
            return make_response(jsonify(resp), 400, {'ContentType': 'application/json'})
        next_stop_name = stop_details.next_stop_name
        stops_resp = {
            'name': stop_name,
            'next_stop': next_stop_name,
            'updated_at': get_current_time(True),
            'refresh_time': refresh_time,
            'update_time': get_current_time(True)
        }

        buses_ = make_buses_response(buses)
        resp = {
            "message": 'success',
            "description": '',
            "stop": stops_resp,
            "buses": buses_,
        }
        return make_response(jsonify(resp), 200, {'ContentType': 'application/json'})


@blueprint.route("/get_buses_on_route", methods=["GET"])
def get_buses_on_route():
    if request.method == 'GET':
        args = request.args
        route_long_name = args['route_long_name']
        try:
            utm_src = args['utm_src']
        except:
            utm_src = ''
        try:
            seconds = args['seconds']
        except:
            seconds = None
        vehicles = get_vehicle_details_on_a_route(route_long_name, utm_src != '', seconds)
        return json.dumps(vehicles), 200, {'ContentType': 'application/json'}
    else:
        return json.dumps({'message': "method not allowed"}), 405, {'ContentType': 'application/json'}


@blueprint.route('/plot_buses', methods=['GET'])
def plot_buses():
    if request.method == 'GET':
        args = request.args
        stop_id = args['stop_id']
        vehicle_id = args['vehicle_id']
        route = args['route']
        stop_details = get_stop_details(stop_id)
        name = stop_details[2]
        vehicle_details = get_vehicle_details(vehicle_id)
        if len(vehicle_details) == 0:
            logging.warning(vehicle_details)
            folium_map = None
        else:
            folium_map = get_map(vehicle_details[0], stop_details, route)
        return render_template('views/map_view.html', map=folium_map, stop_name=name)
