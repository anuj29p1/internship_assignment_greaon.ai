# OCR-on-Video Project

A full-stack web application designed to extract text from video files using Optical Character Recognition (OCR). This tool allows users to upload videos, process them to extract text frames, view interactive transcripts, and export detailed reports to Excel.

## 🚀 Key Features

*   **Video Upload**: Support for common video formats (MP4, AVI, etc.) for processing.
*   **Automated OCR**: Utilizes **Tesseract 4/5** via `pytesseract` to extract text from video frames with high accuracy.
*   **Smart Aggregation**: Groups continuous frames with similar text into time-based transcript segments.
*   **Interactive Transcript**:
    *   Click on any transcript line to seek the video to that exact timestamp.
    *   Real-time search to filter transcript segments.
    *   "View Full Text" modal for reading complete captured text blocks.
*   **Excel Export**: Download a comprehensive `.xlsx` report containing all segments, timestamps, confidence scores, and raw text.
*   **Visual Debugging**: View the exact frame image associated with each text segment.

## 🏗️ Architecture Overview

The application follows a simple but robust monolithic architecture:

*   **Backend**: Built with **Flask** (Python). It handles file uploads, orchestrates the OCR pipeline, manages the **SQLite** database, and serves REST API endpoints.
*   **Database**: **SQLite** is used for persistence, storing:
    *   `Tasks`: Video processing jobs/status.
    *   `Frames`: Raw OCR data for every processed frame.
    *   `Segments`: Aggregated text blocks (the "transcript").
*   **Frontend**: Built with **HTML5, CSS3, and Vanilla JavaScript**. It communicates with the backend via REST API to poll status, display results, and handle user interactions.

## 🛠️ Tech Stack

*   **Language**: Python 3.8+
*   **Web Framework**: Flask
*   **Computer Vision**: OpenCV (`cv2`)
*   **OCR Engine**: Tesseract OCR (via `pytesseract` wrapper)
*   **Data Processing**: Pandas, OpenPyXL
*   **Database**: SQLite (via `sqlite3` standard library)
*   **Testing**: Pytest

## 📋 Prerequisites

Before running the application, ensure you have the following installed:

1.  **Python 3.8** or higher.
2.  **Tesseract OCR** executable installed on your system.
    *   **Windows**: [Download Installer](https://github.com/UB-Mannheim/tesseract/wiki)
    *   **Linux**: `sudo apt-get install tesseract-ocr`
    *   **macOS**: `brew install tesseract`

> [!IMPORTANT]
> **Tesseract Path Configuration**:
> If Tesseract is not in your system's PATH, you **must** configure the path manually.
> Open `services/ocr.py` and update line 7:
> ```python
> # Example for Windows
> pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
> ```

## ⚙️ Installation & Setup

1.  **Clone the repository** (or download source):
    ```bash
    git clone <repository-url>
    cd ocr-on-video
    ```

2.  **Create a Virtual Environment**:
    ```bash
    # Windows
    python -m venv venv
    venv\Scripts\activate

    # macOS/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install Python Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Verify Configuration**:
    *   Check `config.py` for database settings.
    *   Ensure `uploads/` directory will be created (handled automatically by `app.py`).

## 🚀 Running the Application

1.  **Start the Flask Server**:
    ```bash
    python app.py
    ```
    You should see output indicating the server is running on `http://127.0.0.1:5000`.

2.  **Access the Interface**:
    Open your web browser and navigate to:
    [http://localhost:5000](http://localhost:5000)

## 📖 Usage Guide

1.  **Upload Video**:
    *   Click the **"Choose File"** button.
    *   Select a video file (short clips recommended for testing).
    *   Click **"Start Processing"**.
2.  **Monitor Status**:
    *   The status indicator will show "Processing...".
    *   Wait for it to change to "Completed".
3.  **Explore Transcript**:
    *   The transcript table will populate automatically.
    *   **Click** a row to jump the video player to that moment.
    *   **Search** for specific keywords using the search bar.
    *   **View Full Text** to see all text captured in that segment.
4.  **Export Data**:
    *   Click the **"Download Excel Report"** button to get a full spreadsheet of the results.

## 🔌 API Documentation

The backend exposes the following REST endpoints:

*   `GET /api/health`: Health check. Returns `{"status": "ok"}`.
*   `POST /api/process`: Upload a video file.
    *   **Form Data**: `file` (Video file)
    *   **Returns**: `{"task_id": "...", "status": "completed"}`
*   `GET /api/status/<task_id>`: Get processing status.
*   `GET /api/transcript/<task_id>`: Fetch aggregated text segments.
    *   **Params**: `q` (search), `start_ts`, `end_ts`
*   `GET /api/frames/<task_id>?frame=<n>`: Get the raw JPEG image of a specific frame.
*   `GET /api/report/excel?task_id=<id>`: Download the generated Excel report.

## 📂 Project Structure

```text
.
├── app.py                  # Main Flask application entry point
├── config.py               # Configuration constants
├── db.py                   # Database connection and schema management
├── requirements.txt        # Python dependencies
├── ocr_video.db            # SQLite database file (generated)
├── uploads/                # Directory for uploaded videos
├── reports/                # Directory for generated Excel reports
├── services/               # Core business logic
│   ├── ocr.py              # Tesseract OCR wrapper functions
│   ├── reporting.py        # Logic to generate Excel reports
│   └── video_processing.py # Video pipeline and frame extraction
├── static/                 # Frontend assets
│   ├── styles.css          # Application styling
│   └── main.js             # Frontend logic (API calls, UI updates)
├── templates/
│   └── index.html          # Main HTML structure
└── tests/                  # Unit and integration tests
    ├── test_reporting.py
    └── ...
```

## 🧪 Testing

The project includes a suite of tests in the `tests/` directory.

To run the tests:
```bash
pytest
```
*Note: Some tests may require the actual database or video files. Check individual test files for details.*
