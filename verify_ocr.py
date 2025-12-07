import os
import sys
import logging
import cv2

# Add project root to path
sys.path.append(os.getcwd())

# Mock the logger
logging.basicConfig(level=logging.INFO)

from db import init_db, create_task, get_frames, get_segments, get_task_status
from services.video_processing import process_video_file
from services.reporting import generate_excel_report

def verify_pipeline():
    print("1. Initializing DB...")
    init_db()
    
    # 2. Find sample video
    # We found 'bca16f41-8dae-421d-bae4-4b9125b875d9_vd.mp4' in uploads
    # Ideally we should copy it to a new filename so we don't mess up if there's logic dependent on task_id prefix
    original_video = "uploads/bca16f41-8dae-421d-bae4-4b9125b875d9_vd.mp4"
    if not os.path.exists(original_video):
        print(f"Error: Video not found at {original_video}")
        return
        
    print(f"2. Creating task for {original_video}...")
    # Create task
    task_id = create_task("verification_video.mp4")
    print(f"   Task ID: {task_id}")
    
    # Prepare filepath expected by logic
    # app.py logic: save_filename = f"{task_id}_{filename}"
    # But video_processing.py just takes a path.
    # So we can pass the path directly, but for consistency lets copy it or just pass it.
    # Since process_video_file takes video_path, we can just pass the existing one?
    # No, let's follow the app's pattern to be safe, or just pass the file.
    # Let's just pass the existing file path.
    
    print("3. Running process_video_file...")
    try:
        process_video_file(original_video, task_id)
    except Exception as e:
        print(f"   Error during processing: {e}")
        import traceback
        traceback.print_exc()
        return

    print("4. Verifying DB results...")
    status = get_task_status(task_id)
    print(f"   Task Status: {status['status']}")
    
    frames = get_frames(task_id)
    print(f"   Frames extracted: {len(frames)}")
    if len(frames) > 0:
        print(f"   First frame text (conf={frames[0]['confidence']}): {frames[0]['ocr_text'][:50]}...")
    else:
        print("   WARNING: No frames extracted!")
        
    segments = get_segments(task_id)
    print(f"   Segments created: {len(segments)}")
    if len(segments) > 0:
        print(f"   First segment: {segments[0]['text'][:50]}...")
        
    print("5. Generating Excel Report...")
    try:
        report_path = generate_excel_report(task_id)
        print(f"   Report generated at: {report_path}")
        if os.path.exists(report_path):
             print("   SUCCESS: Report file exists.")
        else:
             print("   FAILURE: Report file missing.")
    except Exception as e:
        print(f"   Error generating report: {e}")

if __name__ == "__main__":
    verify_pipeline()
