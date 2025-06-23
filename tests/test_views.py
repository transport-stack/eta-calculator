import unittest
import json
from unittest.mock import patch, MagicMock
from app import create_app

class ViewsV1TestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        # Mock the X_API_KEY for tests
        self.patcher = patch('views.v1.X_API_KEY', ['test-key'])
        self.mock_api_key = self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

    @patch('views.v1.get_stops')
    def test_home_route(self, mock_get_stops):
        """Test the home route that lists all stops."""
        mock_get_stops.return_value = [{'stop_id': 1, 'stop_name': 'Stop A'}]
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Stop A', response.data)

    @patch('views.v1.get_all_buses_coming_on_given_stop')
    @patch('views.v1.get_stop_details')
    @patch('views.v1.make_buses_response')
    @patch('views.v1.make_static_response')
    def test_get_buses_arriving_at_stop(self, mock_static, mock_buses, mock_stop_details, mock_get_buses):
        """Test getting buses for a specific stop."""
        mock_get_buses.return_value = []
        mock_stop_details.return_value = MagicMock(stop_name='Test Stop', next_stop_name='Next Stop')
        mock_buses.return_value = []
        mock_static.return_value = {}
        response = self.client.get('/get_buses_arriving_at_stop?stopid=1')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Stop', response.data)

    @patch('views.v1.get_table_data')
    def test_all_rt_buses(self, mock_get_table_data):
        """Test the all_rt_buses endpoint."""
        mock_get_table_data.return_value = [{'bus_id': '123'}]
        response = self.client.get('/all_rt_buses')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.data), [{'bus_id': '123'}])

    @patch('views.v1.get_vehicle_details')
    def test_get_bus_data_new(self, mock_get_vehicle_details):
        """Test the get_bus_data_new endpoint."""
        mock_get_vehicle_details.return_value = {'vehicle_id': 'DL123'}
        response = self.client.get('/get_bus_data_new?vehicle_id=DL123')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.data), {'vehicle_id': 'DL123'})

    @patch('views.v1.get_merged_data')
    def test_all_rt_buses_data(self, mock_get_merged_data):
        """Test the all_rt_buses_data endpoint."""
        mock_get_merged_data.return_value = [{'vehicle_id': 'DL123'}]
        response = self.client.get('/all_rt_buses_data')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.data), [{'vehicle_id': 'DL123'}])

    @patch('views.v1.get_vehicle_etas')
    def test_get_bus_eta_success(self, mock_get_vehicle_etas):
        """Test successful bus ETA retrieval."""
        mock_get_vehicle_etas.return_value = [{'stop_id': 1, 'eta': 5}]
        response = self.client.get(
            '/api/v1/bus/etas?vehicle_id=DL123',
            headers={'x-api-key': 'test-key'}
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'success')
        self.assertEqual(data['data'], [{'stop_id': 1, 'eta': 5}])

    def test_get_bus_eta_unauthorized(self):
        """Test bus ETA retrieval with invalid API key."""
        response = self.client.get(
            '/api/v1/bus/etas?vehicle_id=DL123',
            headers={'x-api-key': 'wrong-key'}
        )
        self.assertEqual(response.status_code, 401)

    @patch('views.v1.get_all_buses_coming_on_given_stop')
    @patch('views.v1.get_stop_details')
    @patch('views.v1.make_buses_response')
    def test_get_stop_eta_success(self, mock_make_buses, mock_get_stop, mock_get_buses):
        """Test successful stop ETA retrieval."""
        mock_get_buses.return_value = []
        mock_get_stop.return_value = MagicMock(stop_name='Test Stop', next_stop_name='Next Stop')
        mock_make_buses.return_value = []
        response = self.client.get(
            '/api/v1/stop/etas?stop_id=1',
            headers={'x-api-key': 'test-key'}
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'success')
        self.assertEqual(data['stop']['name'], 'Test Stop')
