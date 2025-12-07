import sqlite3
import uuid
import json
from datetime import datetime
from config import Config

def get_db_connection():
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. tasks table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            task_id TEXT PRIMARY KEY,
            filename TEXT,
            status TEXT,
            created_at TIMESTAMP,
            updated_at TIMESTAMP
        )
    ''')

    # 2. frames table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS frames (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT,
            frame_number INTEGER,
            timestamp_ms INTEGER,
            ocr_text TEXT,
            ocr_snippet TEXT,
            confidence REAL,
            bbox_json TEXT,
            processed_at TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks (task_id)
        )
    ''')

    # 3. segments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT,
            start_ts INTEGER,
            end_ts INTEGER,
            text TEXT,
            confidence REAL,
            created_at TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks (task_id)
        )
    ''')
    
    conn.commit()
    conn.close()

def create_task(filename: str) -> str:
    task_id = str(uuid.uuid4())
    now = datetime.now()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO tasks (task_id, filename, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?)',
        (task_id, filename, 'processing', now, now)
    )
    conn.commit()
    conn.close()
    return task_id

def update_task_status(task_id: str, status: str):
    now = datetime.now()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'UPDATE tasks SET status = ?, updated_at = ? WHERE task_id = ?',
        (status, now, task_id)
    )
    conn.commit()
    conn.close()

def insert_frame(task_id, frame_number, timestamp_ms, ocr_text, ocr_snippet, confidence, bbox_json):
    now = datetime.now()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO frames (task_id, frame_number, timestamp_ms, ocr_text, ocr_snippet, confidence, bbox_json, processed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (task_id, frame_number, timestamp_ms, ocr_text, ocr_snippet, confidence, bbox_json, now))
    conn.commit()
    conn.close()

def insert_segment(task_id, start_ts, end_ts, text, confidence):
    now = datetime.now()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO segments (task_id, start_ts, end_ts, text, confidence, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (task_id, start_ts, end_ts, text, confidence, now))
    conn.commit()
    conn.close()

def get_task_status(task_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT task_id, filename, status FROM tasks WHERE task_id = ?', (task_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_frames(task_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM frames WHERE task_id = ? ORDER BY timestamp_ms ASC', (task_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_segments(task_id: str, q=None, start_ts=None, end_ts=None, limit=100, offset=0):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = 'SELECT * FROM segments WHERE task_id = ?'
    params = [task_id]
    
    if q:
        query += ' AND text LIKE ?'
        params.append(f'%{q}%')
    
    if start_ts is not None:
        query += ' AND start_ts >= ?'
        params.append(start_ts)
        
    if end_ts is not None:
        query += ' AND end_ts <= ?'
        params.append(end_ts)
        
    query += ' ORDER BY start_ts ASC'
    
    if limit is not None:
        query += ' LIMIT ? OFFSET ?'
        params.extend([limit, offset])
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_task_summary(task_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total frames
    cursor.execute('SELECT COUNT(*) FROM frames WHERE task_id = ?', (task_id,))
    total_frames = cursor.fetchone()[0]
    
    # Total segments
    cursor.execute('SELECT COUNT(*) FROM segments WHERE task_id = ?', (task_id,))
    total_segments = cursor.fetchone()[0]
    
    # Avg confidence (from segments)
    cursor.execute('SELECT AVG(confidence) FROM segments WHERE task_id = ?', (task_id,))
    avg_conf = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_frames": total_frames,
        "total_segments": total_segments,
        "avg_confidence": avg_conf if avg_conf else 0.0
    }
