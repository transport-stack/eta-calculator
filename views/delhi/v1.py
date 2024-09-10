import json

from flask import Blueprint, abort, redirect

from modules.logger_main import logger
from modules.slug_db_methods import select_stop_id_by_slug, select_slug_by_stop_id

blueprint = Blueprint('delhi_views_v1', __name__, template_folder='templates')


@blueprint.route('/<stop_name_slug>', methods=['GET'])
def get_buses_arriving_at_stop(stop_name_slug):
    try:
        # TODO: get stop id from url
        assert stop_name_slug
        stop_id_int = select_stop_id_by_slug(stop_name_slug)

        # render stop view here
        return json.dumps({'success': True, 'stop_slug': stop_name_slug, 'stop_id': stop_id_int}), 200, {
            'ContentType': 'application/json'}
    except Exception as e:
        logger.error(e)
        abort(500)


@blueprint.route('/s/<stop_id>', methods=['GET'])
def s_redirect(stop_id):
    try:
        # TODO: get stop id from url
        assert stop_id
        stop_id = int(stop_id)
        stop_name_slug = select_slug_by_stop_id(stop_id)

        # render stop view here
        return redirect(f"/delhi/{stop_name_slug}", code=302)
    except Exception as e:
        logger.error(e)
        abort(500)
