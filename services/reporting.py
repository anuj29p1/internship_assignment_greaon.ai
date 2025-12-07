import pandas as pd
import os
from db import get_segments, get_task_summary, get_task_status

def generate_excel_report(task_id):
    """
    Generates a detailed Excel report for the given task_id.
    Returns the absolute path to the generated file.
    """
    # 1. Fetch Data
    # Fetch ALL segments (limit=None)
    segments = get_segments(task_id, limit=None)
    summary_stats = get_task_summary(task_id)
    task_info = get_task_status(task_id)
    
    # 2. Build Transcript DataFrame
    if segments:
        df_transcript = pd.DataFrame(segments)
        
        # Calculate duration
        df_transcript['duration_ms'] = df_transcript['end_ts'] - df_transcript['start_ts']
        
        # Select and order columns
        cols = ['start_ts', 'end_ts', 'duration_ms', 'text', 'confidence']
        # Ensure columns exist
        cols = [c for c in cols if c in df_transcript.columns]
        df_transcript = df_transcript[cols]
    else:
        df_transcript = pd.DataFrame(columns=['start_ts', 'end_ts', 'duration_ms', 'text', 'confidence'])
        
    # 3. Build Summary DataFrame
    summary_data = {
        'task_id': task_id,
        'video_filename': task_info['filename'] if task_info else 'Unknown',
        'status': task_info['status'] if task_info else 'Unknown',
        'total_frames_processed': summary_stats['total_frames'],
        'total_segments': summary_stats['total_segments'],
        'avg_confidence': summary_stats['avg_confidence'],
        'processing_time_ms': 0 # Placeholder as we don't track this yet
    }
    df_summary = pd.DataFrame([summary_data])
    
    # 4. Define Output Path
    reports_dir = os.path.join(os.getcwd(), 'reports')
    if not os.path.exists(reports_dir):
        os.makedirs(reports_dir)
        
    filename = f"report_{task_id}.xlsx"
    output_path = os.path.join(reports_dir, filename)
    
    # 5. Write to Excel with Formatting
    # Use xlsxwriter for better formatting support if available, else openpyxl
    # The requirement mentions openpyxl or xlsxwriter. I'll use openpyxl as it's in requirements.txt (implied by previous steps)
    # Actually, let's check requirements.txt. It has openpyxl.
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Write sheets
        df_transcript.to_excel(writer, sheet_name='transcript', index=False)
        df_summary.to_excel(writer, sheet_name='summary', index=False)
        
        # Access workbook and sheets for formatting
        workbook = writer.book
        ws_transcript = writer.sheets['transcript']
        ws_summary = writer.sheets['summary']
        
        # Format Transcript Sheet
        # Freeze top row
        ws_transcript.freeze_panes = 'A2'
        
        # Set column widths
        ws_transcript.column_dimensions['A'].width = 15 # start_ts
        ws_transcript.column_dimensions['B'].width = 15 # end_ts
        ws_transcript.column_dimensions['C'].width = 15 # duration
        ws_transcript.column_dimensions['D'].width = 60 # text
        ws_transcript.column_dimensions['E'].width = 12 # confidence
        
        # Wrap text for 'text' column (Column D is 4th, index 4 in 1-based openpyxl? No, A=1, D=4)
        from openpyxl.styles import Alignment
        for row in ws_transcript.iter_rows(min_row=2, min_col=4, max_col=4):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
                
        # Format Summary Sheet
        ws_summary.column_dimensions['A'].width = 40 # task_id
        ws_summary.column_dimensions['B'].width = 30 # filename
        ws_summary.column_dimensions['C'].width = 15 # status
        
    return output_path
