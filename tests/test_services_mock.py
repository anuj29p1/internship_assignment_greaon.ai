import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import json

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ocr import extract_text_from_frame
from services.video_processing import process_video_task
from db import init_db, create_task, get_task_status, get_segments

class TestServices(unittest.TestCase):
    
    def setUp(self):
        # Use test DB
        from config import Config
        Config.DATABASE_PATH = "test_services.db"
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)
        init_db()

    def tearDown(self):
        from config import Config
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)

    @patch('services.ocr.cv2.cvtColor')
    @patch('services.ocr.pytesseract.image_to_data')
    def test_ocr_extraction(self, mock_ocr, mock_cvt):
        # Mock cvtColor
        mock_cvt.return_value = MagicMock()

        # Mock OCR output
        mock_ocr.return_value = {
            'text': ['Hello', 'World', ''],
            'conf': [90, 80, -1],
            'left': [10, 50, 0],
            'top': [10, 10, 0],
            'width': [30, 30, 0],
            'height': [10, 10, 0]
        }
        
        frame = MagicMock() # Mock frame object
        result = extract_text_from_frame(frame)
        
        self.assertEqual(result['text'], "Hello World")
        self.assertEqual(result['confidence'], 85.0)
        self.assertTrue('bbox_json' in result)

    @patch('services.video_processing.cv2.VideoCapture')
    @patch('services.video_processing.extract_text_from_frame')
    def test_video_processing(self, mock_extract, mock_cap):
        # Mock VideoCapture
        cap_instance = MagicMock()
        mock_cap.return_value = cap_instance
        cap_instance.isOpened.return_value = True
        cap_instance.get.side_effect = lambda prop: 30.0 if prop == 5 else 0.0 # FPS=30
        
        # Mock reading frames: 2 frames then stop
        cap_instance.read.side_effect = [(True, "frame1"), (True, "frame2"), (False, None)]
        
        # Mock OCR
        mock_extract.side_effect = [
            {'text': 'Hello', 'confidence': 90, 'bbox_json': '[]'},
            {'text': 'Hello', 'confidence': 90, 'bbox_json': '[]'}
        ]
        
        # Create task
        task_id = create_task("test.mp4")
        
        # Run processing
        process_video_task(task_id, "test.mp4")
        
        # Verify status
        status = get_task_status(task_id)
        self.assertEqual(status['status'], 'completed')
        
        # Verify segments (should be merged into one)
        segments = get_segments(task_id)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0]['text'], 'Hello')

if __name__ == '__main__':
    unittest.main()
