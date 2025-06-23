import unittest
from app import create_app

class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_home_page(self):
        """Test that the home page loads correctly."""
        response = self.client.get('/home')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'ETA Calculator', response.data) # Assuming 'ETA Calculator' is in the template

    def test_favicon(self):
        """Test that the favicon is accessible."""
        response = self.client.get('/favicon.ico')
        self.assertEqual(response.status_code, 200)

if __name__ == '__main__':
    unittest.main()
