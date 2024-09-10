import ast
import json

from flask import Blueprint, request

from modules.utils import get_vehicle_details_on_a_route_v2, get_nearby_stop_bus, get_merged_data

blueprint = Blueprint('api_v2', __name__, template_folder='templates')


@blueprint.route("/get_stops_near_to_location", methods=["GET"])
def get_stops_near_to_location():
    if request.method == 'GET':
        args = request.args
        coordinates = ast.literal_eval(args['coordinates'])
        stops = get_nearby_stop_bus(coordinates)
        return json.dumps(stops), 200, {'ContentType': 'application/json'}
    else:
        return json.dumps({'message': "method not allowed"}), 405, {'ContentType': 'application/json'}


@blueprint.route("/get_buses_on_route_with_eta", methods=["GET"])
def get_buses_on_route_with_eta():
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
        vehicles = get_vehicle_details_on_a_route_v2(route_long_name, utm_src != '', seconds, True)
        return json.dumps(vehicles), 200, {'ContentType': 'application/json'}
    else:
        return json.dumps({'message': "method not allowed"}), 405, {'ContentType': 'application/json'}


@blueprint.route("/get_buses_next_stop_eta", methods=["GET"])
def get_buses_next_stop_eta():
    if request.method == 'GET':
        vehicles = get_merged_data(True)
        return json.dumps(vehicles), 200, {'ContentType': 'application/json'}
    else:
        return json.dumps({'message': "method not allowed"}), 405, {'ContentType': 'application/json'}
