import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import pandas as pd

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.reporting import generate_excel_report

class TestReporting(unittest.TestCase):
    
    @patch('services.reporting.get_segments')
    @patch('services.reporting.get_task_summary')
    @patch('services.reporting.get_task_status')
    @patch('services.reporting.pd.ExcelWriter')
    def test_generate_report(self, mock_writer, mock_status, mock_summary, mock_segments):
        # Mock Data
        mock_segments.return_value = [
            {'start_ts': 1000, 'end_ts': 2000, 'text': 'Hello', 'confidence': 0.9}
        ]
        mock_summary.return_value = {
            'total_frames': 100,
            'total_segments': 1,
            'avg_confidence': 0.9
        }
        mock_status.return_value = {
            'filename': 'test.mp4',
            'status': 'completed'
        }
        
        # Mock ExcelWriter context manager
        mock_writer_instance = MagicMock()
        mock_writer.return_value.__enter__.return_value = mock_writer_instance
        
        # Mock sheets access
        mock_writer_instance.sheets = {
            'transcript': MagicMock(),
            'summary': MagicMock()
        }
        mock_writer_instance.book = MagicMock()
        
        # Run
        output_path = generate_excel_report('task_123')
        
        # Verify
        self.assertTrue(output_path.endswith('.xlsx'))
        self.assertTrue('reports' in output_path)
        
        # Verify calls
        mock_segments.assert_called_with('task_123', limit=None)
        
        # Verify DataFrame to_excel called (twice, once for each sheet)
        # We can't easily check the DataFrame content passed to to_excel with simple mocks 
        # without more complex setup, but we can check if to_excel was called on the mock writer.
        # Actually, to_excel is called on the DataFrame object, not the writer. 
        # But we didn't mock pd.DataFrame.
        # So we can just check if the function ran without error and returned a path.

if __name__ == '__main__':
    unittest.main()
