"""File system, upload, and Pandas CSV/Excel ingestion helpers."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Iterable, Tuple

import pandas as pd
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


def ensure_directory(path: str | Path) -> Path:
    """Create a directory (and parents) if missing and return Path."""
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def allowed_file(filename: str, allowed_extensions: Iterable[str]) -> bool:
    """Check whether filename carries an allowed extension."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower().strip()
    return ext in {item.lower().lstrip(".") for item in allowed_extensions}


def save_uploaded_file(
    file_storage: FileStorage,
    destination_dir: str | Path,
    allowed_extensions: Iterable[str],
) -> Tuple[str, str, int]:
    """Persist an uploaded file safely and return (original_name, stored_rel_name, size_bytes)."""
    if not file_storage or not file_storage.filename:
        raise ValueError("No file was selected for upload.")

    original_name = secure_filename(file_storage.filename)
    if not original_name or not allowed_file(original_name, allowed_extensions):
        exts = ", ".join(sorted(allowed_extensions))
        raise ValueError(f"Unsupported file format. Allowed formats: {exts}.")

    dest = ensure_directory(destination_dir)
    unique_name = f"{uuid.uuid4().hex[:10]}_{original_name}"
    target_path = dest / unique_name
    file_storage.save(str(target_path))
    size_bytes = target_path.stat().st_size
    return original_name, unique_name, size_bytes


def read_tabular_file(file_path_or_stream, filename: str) -> pd.DataFrame:
    """Load CSV or Excel upload into a normalized DataFrame with stripped column names."""
    ext = filename.rsplit(".", 1)[-1].lower().strip() if "." in filename else ""
    if ext == "csv":
        try:
            df = pd.read_csv(file_path_or_stream, encoding="utf-8-sig")
        except UnicodeDecodeError:
            if hasattr(file_path_or_stream, "seek"):
                file_path_or_stream.seek(0)
            df = pd.read_csv(file_path_or_stream, encoding="latin-1")
    elif ext in {"xlsx", "xls"}:
        df = pd.read_excel(file_path_or_stream)
    else:
        raise ValueError("Tabular import supports .csv and .xlsx files only.")

    df.columns = [str(col).strip().lower().replace(" ", "_") for col in df.columns]
    df = df.dropna(how="all").fillna("")
    return df
