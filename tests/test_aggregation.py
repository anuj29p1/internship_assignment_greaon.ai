import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import json

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.video_processing import build_segments_for_task
from db import init_db, create_task, insert_frame, get_segments

class TestAggregation(unittest.TestCase):
    
    def setUp(self):
        from config import Config
        Config.DATABASE_PATH = "test_aggregation.db"
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)
        init_db()

    def tearDown(self):
        from config import Config
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)

    def test_segment_aggregation(self):
        task_id = create_task("test.mp4")
        
        # Insert frames with similar text
        insert_frame(task_id, 1, 1000, "Hello World", "", 0.9, "[]")
        insert_frame(task_id, 2, 2000, "Hello World", "", 0.9, "[]")
        insert_frame(task_id, 3, 3000, "Hello World", "", 0.9, "[]")
        
        # Insert frame with different text after a gap
        insert_frame(task_id, 10, 10000, "New Scene", "", 0.8, "[]")
        
        # Run aggregation
        build_segments_for_task(task_id)
        
        segments = get_segments(task_id)
        
        # Should have 2 segments
        self.assertEqual(len(segments), 2)
        
        # First segment: Hello World, 1000-3000
        self.assertEqual(segments[0]['text'], "Hello World")
        self.assertEqual(segments[0]['start_ts'], 1000)
        self.assertEqual(segments[0]['end_ts'], 3000)
        
        # Second segment: New Scene, 10000-10000
        self.assertEqual(segments[1]['text'], "New Scene")
        self.assertEqual(segments[1]['start_ts'], 10000)

if __name__ == '__main__':
    unittest.main()
