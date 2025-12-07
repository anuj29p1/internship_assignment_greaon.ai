import unittest
import sys
import os
import pandas as pd
import shutil

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.reporting import generate_excel_report
from db import init_db, create_task, insert_frame, insert_segment, update_task_status
from config import Config

class TestReportingIntegration(unittest.TestCase):
    
    def setUp(self):
        Config.DATABASE_PATH = "test_reporting.db"
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)
        init_db()
        
        # Create reports dir if not exists (it should be created by service)
        if os.path.exists('reports'):
            # shutil.rmtree('reports') # Don't delete if it contains other stuff, but for test env it's fine
            pass

    def tearDown(self):
        if os.path.exists(Config.DATABASE_PATH):
            os.remove(Config.DATABASE_PATH)
        # Clean up generated reports?
        # For now leave them or clean specific one

    def test_generate_report_real(self):
        # 1. Setup Data
        task_id = create_task("test_video.mp4")
        update_task_status(task_id, "completed")
        
        insert_segment(task_id, 1000, 2000, "Hello World", 0.95)
        insert_segment(task_id, 2000, 3000, "Next Segment", 0.85)
        
        # 2. Generate Report
        output_path = generate_excel_report(task_id)
        
        # 3. Verify
        print(f"Report generated at: {output_path}")
        self.assertTrue(os.path.exists(output_path))
        
        # Read back to verify content
        df = pd.read_excel(output_path, sheet_name='transcript')
        self.assertEqual(len(df), 2)
        self.assertEqual(df.iloc[0]['text'], "Hello World")
        
        df_summary = pd.read_excel(output_path, sheet_name='summary')
        self.assertEqual(df_summary.iloc[0]['video_filename'], "test_video.mp4")
        
        # Cleanup
        if os.path.exists(output_path):
            os.remove(output_path)

if __name__ == '__main__':
    unittest.main()
