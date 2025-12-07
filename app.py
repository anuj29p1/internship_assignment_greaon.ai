import os
import cv2
from flask import Flask, render_template, jsonify, request, send_file, Response
from config import Config
from db import init_db, create_task, get_task_status, get_segments, get_task_summary
from services.video_processing import process_video_file
from services.reporting import generate_excel_report

init_db()

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload directory exists
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

@app.route('/api/health')
def health_check():
    return jsonify({"status": "ok"})

@app.route('/api/process', methods=['POST'])
def process_video():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    video = request.files['file']
    if video.filename == '':
        return jsonify({"error": "No selected file"}), 400
        
    # Save file
    filename = video.filename
    # Create task first to get ID
    task_id = create_task(filename)
    
    # Save with task_id prefix to avoid collisions
    save_filename = f"{task_id}_{filename}"
    save_path = os.path.join(UPLOAD_FOLDER, save_filename)
    video.save(save_path)
    
    # Run processing SYNCHRONOUSLY
    try:
        process_video_file(save_path, task_id)
        # Check status (it should be completed or failed)
        status = get_task_status(task_id)
        if status and status['status'] == 'completed':
            return jsonify({"task_id": task_id, "status": "completed"})
        else:
            return jsonify({"error": "Processing failed"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/status/<task_id>')
def task_status(task_id):
    status = get_task_status(task_id)
    if not status:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(status)

@app.route('/api/transcript/<task_id>')
def get_transcript(task_id):
    # Optional query params
    q = request.args.get('q')
    start_ts = request.args.get('start_ts', type=int)
    end_ts = request.args.get('end_ts', type=int)
    limit = request.args.get('limit', default=100, type=int)
    offset = request.args.get('offset', default=0, type=int)
    
    segments = get_segments(task_id, q, start_ts, end_ts, limit, offset)
    return jsonify({"task_id": task_id, "segments": segments})

@app.route('/api/report/excel')
def download_excel():
    task_id = request.args.get('task_id')
    if not task_id:
        return jsonify({"error": "task_id is required"}), 400
        
    try:
        # Generate report
        report_path = generate_excel_report(task_id)
        
        # Return file
        filename = os.path.basename(report_path)
        return send_file(
            report_path, 
            as_attachment=True, 
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/frames/<task_id>')
def get_frame_image(task_id):
    # Extract frame on-the-fly from the video file
    frame_number = request.args.get('frame')
    if not frame_number:
        return jsonify({"error": "Missing frame number"}), 400
    
    try:
        frame_number = int(frame_number)
    except ValueError:
        return jsonify({"error": "Invalid frame number"}), 400
        
    status = get_task_status(task_id)
    if not status:
        return jsonify({"error": "Task not found"}), 404
        
    filename = status['filename']
    # We saved it as {task_id}_{filename} in the POST handler above
    # But wait, create_task stores just the original filename.
    # I need to reconstruct the saved path.
    # In POST /api/process: save_filename = f"{task_id}_{filename}"
    
    saved_filename = f"{task_id}_{filename}"
    video_path = os.path.join(UPLOAD_FOLDER, saved_filename)
    
    if not os.path.exists(video_path):
        # Fallback to try original filename if it was from a previous step/test
        video_path = os.path.join(UPLOAD_FOLDER, filename)
        if not os.path.exists(video_path):
             return jsonify({"error": "Video file not found"}), 404
        
    try:
        cap = cv2.VideoCapture(video_path)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return jsonify({"error": "Frame not found"}), 404
            
        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            return jsonify({"error": "Could not encode frame"}), 500
            
        return Response(buffer.tobytes(), mimetype='image/jpeg')
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/')
def index():
    return render_template('index.html')

if __name__ == "__main__":
    app.run(debug=True)
