import os
import shutil
import html
import re
from PIL import Image
from markitdown import MarkItDown
from pdf2image import convert_from_path
import pytesseract

class ExtractionService:
    OCR_LANGUAGES = os.getenv("TESSERACT_LANGUAGES", "eng+hin")
    TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".html", ".htm", ".xml"}

    @staticmethod
    def extract_text_from_file(file_path: str) -> str:
        """
        Extract text based on file type. Fallback to OCR for images/scanned PDFs.
        """
        ext = os.path.splitext(file_path)[1].lower()

        if ext in ExtractionService.TEXT_EXTENSIONS:
            return ExtractionService.extract_text_file(file_path, ext)

        md = MarkItDown()
        
        try:
            # Handle standard text/docs
            result = md.convert(file_path)
            content = result.text_content.strip()
            
            # If markitdown didn't find text, it's likely a scanned document
            if not content:
                if ext == ".pdf":
                    return ExtractionService.ocr_pdf(file_path)
                elif ext in [".jpg", ".jpeg", ".png"]:
                    return ExtractionService.ocr_image(file_path)
            
            return content
        except Exception as e:
            # Fallback to OCR directly
            if ext == ".pdf":
                return ExtractionService.ocr_pdf(file_path)
            elif ext in [".jpg", ".jpeg", ".png"]:
                return ExtractionService.ocr_image(file_path)
            return f"Error extracting text: {str(e)}"

    @staticmethod
    def extract_text_file(file_path: str, ext: str) -> str:
        """
        Read text-like files with explicit encoding fallbacks so non-English content is preserved.
        """
        last_error = None
        for encoding in ("utf-8-sig", "utf-8", "utf-16", "cp1252", "latin-1"):
            try:
                with open(file_path, "r", encoding=encoding) as file_handle:
                    content = file_handle.read().strip()
                if not content:
                    return ""
                if ext in {".html", ".htm", ".xml"}:
                    return ExtractionService.strip_markup(content)
                return content
            except UnicodeDecodeError as exc:
                last_error = exc
            except OSError as exc:
                last_error = exc
                break

        return f"Error extracting text: {last_error}" if last_error else ""

    @staticmethod
    def strip_markup(content: str) -> str:
        content = re.sub(r"(?i)<br\s*/?>", "\n", content)
        content = re.sub(r"(?i)</(?:p|div|section|article|li|tr|td|th|h[1-6])>", "\n", content)
        text_only = re.sub(r"<[^>]+>", " ", content)
        text_only = html.unescape(text_only)
        text_only = re.sub(r"[^\S\r\n]+", " ", text_only)
        text_only = re.sub(r"\n+", "\n", text_only)
        return text_only.strip()

    @staticmethod
    def ocr_pdf(file_path: str) -> dict:
        """
        Convert PDF pages to images and run high-quality OCR with coordinates.
        Returns text and word-level coordinates.
        """
        try:
            pages = convert_from_path(file_path)
            full_text = ""
            all_coords = [] # List of dicts: {text, left, top, width, height, page}
            
            for i, page in enumerate(pages):
                full_text += f"--- Page {i+1} ---\n"
                # Use DICT output for easier parsing
                data = pytesseract.image_to_data(
                    page,
                    lang=ExtractionService.OCR_LANGUAGES,
                    output_type=pytesseract.Output.DICT
                )
                
                for j in range(len(data['text'])):
                    word = data['text'][j]
                    if word.strip():
                        all_coords.append({
                            "text": word,
                            "left": data['left'][j],
                            "top": data['top'][j],
                            "width": data['width'][j],
                            "height": data['height'][j],
                            "page": i
                        })
                
                full_text += pytesseract.image_to_string(page, lang=ExtractionService.OCR_LANGUAGES) + "\n"
                
            return {"text": full_text, "coords": all_coords}
        except Exception as e:
            return {"text": f"OCR PDF Error: {str(e)}", "coords": []}

    @staticmethod
    def ocr_image(file_path: str) -> dict:
        """
        Run OCR on an image file using both English and Hindi language packs.
        Returns text and word-level coordinates.
        """
        try:
            image = Image.open(file_path)
            data = pytesseract.image_to_data(
                image,
                lang=ExtractionService.OCR_LANGUAGES,
                output_type=pytesseract.Output.DICT
            )

            coords = []
            for index, word in enumerate(data['text']):
                if word.strip():
                    coords.append({
                        "text": word,
                        "left": data['left'][index],
                        "top": data['top'][index],
                        "width": data['width'][index],
                        "height": data['height'][index],
                        "page": 0
                    })

            text = pytesseract.image_to_string(image, lang=ExtractionService.OCR_LANGUAGES)
            return {"text": text.strip(), "coords": coords}
        except Exception as e:
            return {"text": f"OCR Image Error: {str(e)}", "coords": []}
