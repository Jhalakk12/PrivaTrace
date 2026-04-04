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
    # Handled natively to avoid MarkItDown markdown noise that breaks NER
    NATIVE_EXTENSIONS = {".pptx", ".docx", ".xlsx"}

    @staticmethod
    def extract_text_from_file(file_path: str) -> str:
        """
        Extract text based on file type. Fallback to OCR for images/scanned PDFs.
        """
        ext = os.path.splitext(file_path)[1].lower()

        if ext in ExtractionService.TEXT_EXTENSIONS:
            return ExtractionService.extract_text_file(file_path, ext)

        # Use native libraries for Office formats — MarkItDown wraps these in markdown
        # formatting (**, ##, | tables |) which corrupts NER and regex PII patterns.
        if ext == ".pptx":
            return ExtractionService.extract_pptx(file_path)
        if ext == ".docx":
            return ExtractionService.extract_docx(file_path)
        if ext == ".xlsx":
            return ExtractionService.extract_xlsx(file_path)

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
    def extract_pptx(file_path: str) -> str:
        """
        Extract plain text from PPTX using python-pptx directly.
        Yields clean Label: Value lines that match PII regex patterns,
        unlike MarkItDown which wraps content in **bold** / ## headers.
        """
        try:
            from pptx import Presentation
            prs = Presentation(file_path)
            lines = []
            for slide_num, slide in enumerate(prs.slides, 1):
                lines.append(f"--- Slide {slide_num} ---")
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            text = para.text.strip()
                            if text:
                                lines.append(text)
                    if shape.has_table:
                        for row in shape.table.rows:
                            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                            if cells:
                                lines.append("\t".join(cells))
            return "\n".join(lines)
        except Exception as e:
            return f"Error extracting PPTX: {str(e)}"

    @staticmethod
    def extract_docx(file_path: str) -> str:
        """
        Extract plain text from DOCX using python-docx directly.
        Preserves paragraph structure and table cell content as plain lines.
        """
        try:
            from docx import Document
            doc = Document(file_path)
            lines = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    lines.append(text)
            for table in doc.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        lines.append("\t".join(cells))
            return "\n".join(lines)
        except Exception as e:
            return f"Error extracting DOCX: {str(e)}"

    @staticmethod
    def extract_xlsx(file_path: str) -> str:
        """
        Extract plain text from XLSX using openpyxl directly.
        Each sheet is a section; rows are tab-separated lines.
        """
        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            lines = []
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                lines.append(f"--- Sheet: {sheet_name} ---")
                for row in ws.iter_rows(values_only=True):
                    cells = [str(c).strip() for c in row if c is not None and str(c).strip()]
                    if cells:
                        lines.append("\t".join(cells))
            return "\n".join(lines)
        except Exception as e:
            return f"Error extracting XLSX: {str(e)}"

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
