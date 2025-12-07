import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import init_db, create_task, update_task_status, insert_frame, insert_segment, get_task_status, get_segments, get_task_summary
from config import Config

def test_db_functions():
    # Use a test database
    Config.DATABASE_PATH = "test_ocr_video.db"
    if os.path.exists(Config.DATABASE_PATH):
        os.remove(Config.DATABASE_PATH)
        
    init_db()
    print("DB Initialized")
    
    # Test create_task
    task_id = create_task("test_video.mp4")
    print(f"Task created: {task_id}")
    
    status = get_task_status(task_id)
    assert status['status'] == 'processing'
    print("Task status verified")
    
    # Test update_task_status
    update_task_status(task_id, "completed")
    status = get_task_status(task_id)
    assert status['status'] == 'completed'
    print("Task status update verified")
    
    # Test insert_frame
    insert_frame(task_id, 1, 1000, "Hello World", "snippet", 0.95, "{}")
    print("Frame inserted")
    
    # Test insert_segment
    insert_segment(task_id, 1000, 2000, "Hello World", 0.95)
    print("Segment inserted")
    
    # Test get_segments
    segments = get_segments(task_id)
    assert len(segments) == 1
    assert segments[0]['text'] == "Hello World"
    print("Segments retrieval verified")
    
    # Test get_task_summary
    summary = get_task_summary(task_id)
    assert summary['total_frames'] == 1
    assert summary['total_segments'] == 1
    print("Task summary verified")
    
    # Clean up
    if os.path.exists(Config.DATABASE_PATH):
        os.remove(Config.DATABASE_PATH)
    print("Test passed!")

if __name__ == "__main__":
    test_db_functions()
