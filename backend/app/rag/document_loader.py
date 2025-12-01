"""Document loader for various file formats (PDF, TXT, DOCX, MD, CSV, XLSX, and code files)."""
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple

import docx
from pypdf import PdfReader


class DocumentLoader:
    """Load and extract text from various document formats."""

    # Supported extensions
    SUPPORTED_EXTENSIONS = {
        # Documents
        ".pdf", ".txt", ".docx", ".md",
        # Spreadsheets
        ".csv", ".xlsx",
        # Code files
        ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".cpp", ".c", ".h", ".hpp",
        ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".scala",
        ".html", ".htm", ".css", ".scss", ".sass", ".xml", ".json", ".yaml", ".yml",
        ".sql", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
        ".r", ".m", ".matlab", ".jl", ".clj", ".hs", ".lua", ".pl", ".pm",
        ".vue", ".svelte", ".dart", ".elm", ".ex", ".exs", ".ml", ".fs", ".fsx",
    }

    @classmethod
    def is_supported(cls, filename: str) -> bool:
        return Path(filename).suffix.lower() in cls.SUPPORTED_EXTENSIONS

    @classmethod
    def load_document(cls, file_path: str) -> Tuple[str, Dict]:
        """
        Load document and extract text content with metadata.

        Returns:
            Tuple of (text_content, metadata_dict)
        """
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext == ".pdf":
            return cls._load_pdf(file_path)
        elif ext == ".txt":
            return cls._load_txt(file_path)
        elif ext == ".docx":
            return cls._load_docx(file_path)
        elif ext == ".md":
            return cls._load_md(file_path)
        elif ext == ".csv":
            return cls._load_csv(file_path)
        elif ext == ".xlsx":
            return cls._load_xlsx(file_path)
        elif ext in cls._get_code_extensions():
            return cls._load_code_file(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
    @classmethod
    def _get_code_extensions(cls) -> set:
        """Get set of code file extensions."""
        return {
            ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".cpp", ".c", ".h", ".hpp",
            ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".scala",
            ".html", ".htm", ".css", ".scss", ".sass", ".xml", ".json", ".yaml", ".yml",
            ".sql", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
            ".r", ".m", ".matlab", ".jl", ".clj", ".hs", ".lua", ".pl", ".pm",
            ".vue", ".svelte", ".dart", ".elm", ".ex", ".exs", ".ml", ".fs", ".fsx",
        }

    @classmethod
    def _load_pdf(cls, file_path: str) -> Tuple[str, Dict]:
        """Load PDF file."""
        reader = PdfReader(file_path)
        text_parts = []
        for page in reader.pages:
            text_parts.append(page.extract_text())
        text = "\n\n".join(text_parts)

        metadata = {
            "filename": Path(file_path).name,
            "file_type": "pdf",
            "num_pages": len(reader.pages),
            "file_size": os.path.getsize(file_path),
            "upload_date": datetime.now().isoformat(),
        }
        return text, metadata

    @classmethod
    def _load_txt(cls, file_path: str) -> Tuple[str, Dict]:
        """Load plain text file."""
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()

        metadata = {
            "filename": Path(file_path).name,
            "file_type": "txt",
            "file_size": os.path.getsize(file_path),
            "upload_date": datetime.now().isoformat(),
        }
        return text, metadata

    @classmethod
    def _load_docx(cls, file_path: str) -> Tuple[str, Dict]:
        """Load DOCX file."""
        doc = docx.Document(file_path)
        text_parts = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)

        text = "\n\n".join(text_parts)

        metadata = {
            "filename": Path(file_path).name,
            "file_type": "docx",
            "file_size": os.path.getsize(file_path),
            "upload_date": datetime.now().isoformat(),
        }
        return text, metadata

    @classmethod
    def _load_md(cls, file_path: str) -> Tuple[str, Dict]:
        """Load Markdown file."""
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()

        metadata = {
            "filename": Path(file_path).name,
            "file_type": "md",
            "file_size": os.path.getsize(file_path),
            "upload_date": datetime.now().isoformat(),
        }
        return text, metadata
    
    @classmethod
    def _load_csv(cls, file_path: str) -> Tuple[str, Dict]:
        """Load CSV file."""
        try:
            import pandas as pd
            df = pd.read_csv(file_path, encoding="utf-8", errors="ignore")
            
            # Convert DataFrame to text representation
            text_parts = []
            # Add column names
            text_parts.append(f"Columns: {', '.join(df.columns.tolist())}")
            text_parts.append("\n")
            # Add data rows
            for idx, row in df.iterrows():
                row_text = " | ".join([f"{col}: {str(val)}" for col, val in row.items()])
                text_parts.append(f"Row {idx + 1}: {row_text}")
            
            text = "\n".join(text_parts)
        except ImportError:
            # Fallback: read as plain text if pandas not available
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except Exception as e:
            # If pandas fails, try plain text
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()

        metadata = {
            "filename": Path(file_path).name,
            "file_type": "csv",
            "file_size": os.path.getsize(file_path),
            "upload_date": datetime.now().isoformat(),
            "num_rows": len(df) if 'df' in locals() else None,
        }
        return text, metadata
    
    @classmethod
    def _load_xlsx(cls, file_path: str) -> Tuple[str, Dict]:
        """Load XLSX (Excel) file."""
        try:
            import pandas as pd
            # Read all sheets
            excel_file = pd.ExcelFile(file_path)
            text_parts = []
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                text_parts.append(f"=== Sheet: {sheet_name} ===")
                text_parts.append(f"Columns: {', '.join(df.columns.tolist())}")
                text_parts.append("")
                
                # Add data rows (limit to first 1000 rows to avoid huge files)
                max_rows = min(1000, len(df))
                for idx, row in df.head(max_rows).iterrows():
                    row_text = " | ".join([f"{col}: {str(val)}" for col, val in row.items()])
                    text_parts.append(f"Row {idx + 1}: {row_text}")
                
                if len(df) > max_rows:
                    text_parts.append(f"\n... ({len(df) - max_rows} more rows not shown)")
                text_parts.append("\n")
            
            text = "\n".join(text_parts)
            num_sheets = len(excel_file.sheet_names)
        except ImportError:
            raise ValueError("pandas and openpyxl are required for XLSX files. Install with: pip install pandas openpyxl")
        except Exception as e:
            raise ValueError(f"Error reading XLSX file: {str(e)}")

        metadata = {
            "filename": Path(file_path).name,
            "file_type": "xlsx",
            "file_size": os.path.getsize(file_path),
            "upload_date": datetime.now().isoformat(),
            "num_sheets": num_sheets if 'num_sheets' in locals() else None,
        }
        return text, metadata
    
    @classmethod
    def _load_code_file(cls, file_path: str) -> Tuple[str, Dict]:
        """Load code file (any programming language)."""
        # Try UTF-8 first, then fallback to other encodings
        encodings = ["utf-8", "latin-1", "cp1252"]
        text = None
        
        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding, errors="ignore") as f:
                    text = f.read()
                break
            except UnicodeDecodeError:
                continue
        
        if text is None:
            # Last resort: read as binary and decode with errors='ignore'
            with open(file_path, "rb") as f:
                text = f.read().decode("utf-8", errors="ignore")
        
        # Add file path as context
        path = Path(file_path)
        language = cls._detect_language(path.suffix)
        text_with_context = f"File: {path.name}\nLanguage: {language}\n\n{text}"

        metadata = {
            "filename": Path(file_path).name,
            "file_type": path.suffix[1:] if path.suffix else "code",  # Remove leading dot
            "file_size": os.path.getsize(file_path),
            "upload_date": datetime.now().isoformat(),
            "language": language,
        }
        return text_with_context, metadata
    
    @classmethod
    def _detect_language(cls, extension: str) -> str:
        """Detect programming language from file extension."""
        lang_map = {
            ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript (React)",
            ".ts": "TypeScript", ".tsx": "TypeScript (React)", ".java": "Java",
            ".cpp": "C++", ".c": "C", ".h": "C/C++ Header", ".hpp": "C++ Header",
            ".cs": "C#", ".go": "Go", ".rs": "Rust", ".rb": "Ruby",
            ".php": "PHP", ".swift": "Swift", ".kt": "Kotlin", ".scala": "Scala",
            ".html": "HTML", ".htm": "HTML", ".css": "CSS",
            ".scss": "SCSS", ".sass": "Sass", ".xml": "XML",
            ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
            ".sql": "SQL", ".sh": "Shell", ".bash": "Bash",
            ".zsh": "Zsh", ".ps1": "PowerShell", ".bat": "Batch", ".cmd": "CMD",
            ".r": "R", ".m": "MATLAB", ".matlab": "MATLAB",
            ".jl": "Julia", ".clj": "Clojure", ".hs": "Haskell",
            ".lua": "Lua", ".pl": "Perl", ".pm": "Perl Module",
            ".vue": "Vue", ".svelte": "Svelte", ".dart": "Dart",
            ".elm": "Elm", ".ex": "Elixir", ".exs": "Elixir Script",
            ".ml": "OCaml", ".fs": "F#", ".fsx": "F# Script",
        }
        return lang_map.get(extension.lower(), "Unknown")

