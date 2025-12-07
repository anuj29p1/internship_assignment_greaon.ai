import pytesseract
import cv2
import json
import logging

# If tesseract is not in PATH, you might need to set it here:
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def run_ocr_on_frame(image):
    """
    Runs Tesseract OCR on a preprocessed image.
    Returns a dict with 'text', 'snippet', 'confidence', and 'bbox_json'.
    """
    try:
        # Run OCR
        # Output: dict with 'text', 'conf', 'left', 'top', 'width', 'height'
        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        
        text_parts = []
        confidences = []
        bboxes = []
        
        n_boxes = len(data['text'])
        for i in range(n_boxes):
            # conf is -1 if no text found in block
            if int(data['conf'][i]) > 0:
                text = data['text'][i].strip()
                if text:
                    text_parts.append(text)
                    confidences.append(int(data['conf'][i]))
                    bboxes.append({
                        'x': data['left'][i],
                        'y': data['top'][i],
                        'w': data['width'][i],
                        'h': data['height'][i],
                        'text': text
                    })
                    
        full_text = " ".join(text_parts)
        avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Create snippet (first 200 chars)
        snippet = full_text[:200]
        
        return {
            'text': full_text,
            'snippet': snippet,
            'confidence': avg_conf,
            'bbox_json': json.dumps(bboxes)
        }
    except Exception as e:
        logging.error(f"OCR Error: {e}")
        return {
            'text': "",
            'snippet': "",
            'confidence': 0.0,
            'bbox_json': "[]"
        }
