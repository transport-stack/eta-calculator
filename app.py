import sys

from elasticapm.contrib.flask import ElasticAPM

sys.path.insert(0, 'home/ubuntu/websites/pis_v2/modules')
sys.path.insert(0, 'home/ubuntu/apps/pis_v2/modules')
sys.path.insert(0, 'home/ubuntu/websites/pis_v2/views')
sys.path.insert(0, 'home/ubuntu/apps/pis_v2/views')

from flask import render_template

import os

from flask import Flask
from flask import send_from_directory

from views.v1 import blueprint as views_v1
from views.delhi.v1 import blueprint as delhi_views_v1
from api.v2 import blueprint as delhi_apis_v2


def create_app():
    app = Flask(__name__)

    ELK_SECRET_TOKEN = str(os.getenv("ELK_SECRET_TOKEN"))
    ELK_SERVER_URL = str(os.getenv("ELK_SERVER_URL"))
    ELASTIC_APM_ENABLED = False
    try:
        ELASTIC_APM_ENABLED = os.getenv("ELASTIC_APM_ENABLED")
        if ELASTIC_APM_ENABLED.lower() == "true":
            ELASTIC_APM_ENABLED = True
        else:
            ELASTIC_APM_ENABLED = False
    except Exception:
        print("ELASTIC_APM_ENABLED .env read error")

    app.config['ELASTIC_APM'] = {
        'SERVICE_NAME': 'eta-calculator',
        'SERVER_URL': f'{ELK_SERVER_URL}',
        'SECRET_TOKEN': f'{ELK_SECRET_TOKEN}',
        'SERVER_TIMEOUT': '5s',
        # 'LOG_LEVEL': 'trace',
        'CLOUD_PROVIDER': False,
        'DEBUG': True,
        'ELASTIC_APM_ENABLED': ELASTIC_APM_ENABLED
    }

    # register_extensions(app)

    app.register_blueprint(views_v1)
    app.register_blueprint(delhi_views_v1, url_prefix='/delhi')
    app.register_blueprint(delhi_apis_v2, url_prefix='/v2')

    return app

app = create_app()

apm = ElasticAPM(app)

@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static'),
                               'favicon.png', mimetype='image/vnd.microsoft.icon')


@app.route('/home')
def home():
    return render_template('views/pis_index.html')


if __name__ == '__main__':
    app.run(host='159.65.153.87', port=5050)
