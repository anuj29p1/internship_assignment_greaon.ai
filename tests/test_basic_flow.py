import unittest
import os
import sys
import json
from io import BytesIO

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from db import init_db
from config import Config

class BasicFlowTest(unittest.TestCase):
    
    def setUp(self):
        Config.DATABASE_PATH = "test_basic_flow.db"
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)
        init_db()
        self.app = app.test_client()
        self.app.testing = True

    def tearDown(self):
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)

    def test_health_check(self):
        response = self.app.get('/api/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})

    def test_index_route(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'OCR-on-Video Demo', response.data)

    def test_process_no_file(self):
        response = self.app.post('/api/process')
        self.assertEqual(response.status_code, 400)
        self.assertIn(b'No file uploaded', response.data)

if __name__ == '__main__':
    unittest.main()
