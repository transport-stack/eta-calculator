import sys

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

app = Flask(__name__)
app.register_blueprint(views_v1)
app.register_blueprint(delhi_views_v1, url_prefix='/delhi')
app.register_blueprint(delhi_apis_v2, url_prefix='/v2')


@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static'),
                               'favicon.png', mimetype='image/vnd.microsoft.icon')


@app.route('/home')
def home():
    return render_template('views/pis_index.html')


if __name__ == '__main__':
    app.run(host='159.65.153.87', port=5050)
