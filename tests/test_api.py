import unittest
import json
from unittest.mock import patch
from app import create_app

class ApiV2TestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    @patch('api.v2.get_nearby_stop_bus')
    def test_get_stops_near_to_location(self, mock_get_nearby_stops):
        """Test getting stops near a given coordinate."""
        mock_get_nearby_stops.return_value = [{'stop_id': 1, 'stop_name': 'Nearby Stop'}]
        response = self.client.get("/v2/get_stops_near_to_location?coordinates=(28.5,77.2)")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['stop_name'], 'Nearby Stop')
        mock_get_nearby_stops.assert_called_once_with((28.5, 77.2))

    @patch('api.v2.get_vehicle_details_on_a_route_v2')
    def test_get_buses_on_route_with_eta(self, mock_get_vehicles):
        """Test getting buses on a route with ETA."""
        mock_get_vehicles.return_value = [{'vehicle_id': 'DL123', 'eta': 5}]
        response = self.client.get('/v2/get_buses_on_route_with_eta?route_long_name=534')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data, [{'vehicle_id': 'DL123', 'eta': 5}])

    @patch('api.v2.get_merged_data')
    def test_get_buses_next_stop_eta(self, mock_get_merged_data):
        """Test getting next stop ETA for all buses."""
        mock_get_merged_data.return_value = [{'vehicle_id': 'DL123', 'next_stop_eta': 10}]
        response = self.client.get('/v2/get_buses_next_stop_eta')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data, [{'vehicle_id': 'DL123', 'next_stop_eta': 10}])

if __name__ == '__main__':
    unittest.main()
