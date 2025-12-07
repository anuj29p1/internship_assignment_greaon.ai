import cv2
import logging
import os

from difflib import SequenceMatcher
from config import Config
from db import update_task_status, insert_frame, insert_segment, get_frames
from services.ocr import run_ocr_on_frame

def extract_frames(video_path, frame_rate):
    """
    Generator that yields (frame_number, timestamp_ms, frame_image)
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logging.error(f"Could not open video: {video_path}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0: fps = 30.0 # fallback
    
    # Calculate frame interval
    frame_interval = int(fps / frame_rate)
    if frame_interval < 1: frame_interval = 1
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_count % frame_interval == 0:
            timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
            yield frame_count, timestamp_ms, frame
            
        frame_count += 1
        
    cap.release()

def preprocess_frame(frame):
    """
    Preprocess frame for OCR: grayscale, resize, denoise, threshold.
    """
    # 1. Grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # 2. Resize (maintain aspect ratio, width=640)
    target_width = 640
    height, width = gray.shape
    scale = target_width / width
    target_height = int(height * scale)
    resized = cv2.resize(gray, (target_width, target_height))
    
    # 3. Denoise
    denoised = cv2.fastNlMeansDenoising(resized, None, 10, 7, 21)
    
    # 4. Threshold (Otsu)
    _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    return thresh

def calculate_similarity(text1, text2):
    """
    Calculates similarity between two strings (0.0 to 1.0).
    """
    if not text1 and not text2:
        return 1.0
    if not text1 or not text2:
        return 0.0
    return SequenceMatcher(None, text1, text2).ratio()

def build_segments_for_task(task_id):
    """
    Aggregates frames into segments based on text similarity and time gaps.
    """
    frames = get_frames(task_id)
    if not frames:
        return

    current_segment = None
    
    for frame in frames:
        text = frame['ocr_text']
        timestamp = frame['timestamp_ms']
        confidence = frame['confidence']
        
        # Skip empty frames for segmentation purposes (or handle them as breaks?)
        # Requirement says: "Start a new segment with the first non-empty frame text"
        # And "if BOTH (similar text + small time gap) ... extend"
        
        if not text:
            continue
            
        if current_segment is None:
            current_segment = {
                'start_ts': timestamp,
                'end_ts': timestamp,
                'text_parts': [text],
                'confidences': [confidence]
            }
            continue
            
        # Check time gap (2 seconds = 2000 ms)
        time_gap = timestamp - current_segment['end_ts']
        
        # Check similarity with the *current segment's accumulated text*? 
        # Or just the last frame?
        # "Compute text similarity between current segment text and new frame text."
        # Let's use the last added text part for comparison to avoid drift, 
        # or compare with the whole segment text if it's short.
        # Simple heuristic: compare with the last frame's text in the segment.
        last_text = current_segment['text_parts'][-1]
        similarity = calculate_similarity(last_text, text)
        
        if time_gap <= 2000 and similarity >= 0.7:
            # Extend segment
            current_segment['end_ts'] = timestamp
            # Only append text if it's significantly different? 
            # Or just keep the longest/best one?
            # Requirement: "append frame text to the segment text (with a space or newline)"
            # But if they are similar, we probably don't want to repeat them?
            # "if both are non-empty and similar enough ... treat as same segment"
            # Usually this means we found the SAME subtitle/text across multiple frames.
            # So we shouldn't append it, we should just extend the duration.
            # BUT, the requirement says "append frame text". 
            # I will follow the requirement literally but maybe add a check to avoid exact duplicates.
            if text != last_text:
                 current_segment['text_parts'].append(text)
            
            current_segment['confidences'].append(confidence)
        else:
            # Close current segment
            avg_conf = sum(current_segment['confidences']) / len(current_segment['confidences'])
            # Join text parts - maybe filter duplicates if I appended them?
            # If I didn't append duplicates above, this is fine.
            final_text = " ".join(current_segment['text_parts'])
            
            insert_segment(
                task_id,
                current_segment['start_ts'],
                current_segment['end_ts'],
                final_text,
                avg_conf
            )
            
            # Start new segment
            current_segment = {
                'start_ts': timestamp,
                'end_ts': timestamp,
                'text_parts': [text],
                'confidences': [confidence]
            }
            
    # Insert final segment
    if current_segment:
        avg_conf = sum(current_segment['confidences']) / len(current_segment['confidences'])
        final_text = " ".join(current_segment['text_parts'])
        insert_segment(
            task_id,
            current_segment['start_ts'],
            current_segment['end_ts'],
            final_text,
            avg_conf
        )

def process_video_file(video_path, task_id):
    """
    Full pipeline: extract -> preprocess -> OCR -> DB -> Aggregation
    """
    logging.info(f"Starting pipeline for task {task_id}")
    try:
        processed_count = 0
        
        for frame_num, ts, frame in extract_frames(video_path, Config.FRAME_RATE):
            # Preprocess
            processed_img = preprocess_frame(frame)
            
            # OCR
            result = run_ocr_on_frame(processed_img)
            text = result['text']
            snippet = result['snippet']
            conf = result['confidence']
            bbox_json = result['bbox_json']
            
            # DB Insert
            insert_frame(
                task_id,
                frame_num,
                ts,
                text,
                snippet,
                conf,
                bbox_json
            )
            
            processed_count += 1
            
        logging.info(f"Frames processed. Building segments for task {task_id}...")
        
        # Build Segments
        build_segments_for_task(task_id)
            
        update_task_status(task_id, 'completed')
        logging.info(f"Task {task_id} completed. Processed {processed_count} frames.")
        
    except Exception as e:
        logging.error(f"Pipeline failed for task {task_id}: {e}")
        update_task_status(task_id, 'failed')
