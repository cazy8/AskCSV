import io
import zipfile
from typing import Dict, List

import pandas as pd


MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024
MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
MAX_ROWS = 5000
MAX_COLUMNS = 200
MAX_SHEETS = 10
MIN_CSV_ROWS = 250


def _validate_xlsx_archive(content: bytes, name: str) -> None:
    """Reject oversized or highly-compressed XLSX archives before parsing them."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Could not parse Excel file {name}") from exc

    if len(entries) > 200:
        raise ValueError(f"Excel file {name} contains too many archive entries")

    total_uncompressed = sum(entry.file_size for entry in entries)
    if total_uncompressed > MAX_XLSX_UNCOMPRESSED_BYTES:
        raise ValueError(f"Excel file {name} expands beyond the supported size")

    for entry in entries:
        if entry.compress_size and entry.file_size / entry.compress_size > 100:
            raise ValueError(f"Excel file {name} has an unsafe compression ratio")


def _validate_shape(df: pd.DataFrame, label: str) -> None:
    if df.shape[0] > MAX_ROWS or df.shape[1] > MAX_COLUMNS:
        raise ValueError(f"{label} exceeds the supported limit of {MAX_ROWS} rows and {MAX_COLUMNS} columns")


def _unique_name(dataframes: Dict[str, pd.DataFrame], name: str) -> str:
    if name not in dataframes:
        return name

    suffix = 2
    while f"{name} ({suffix})" in dataframes:
        suffix += 1
    return f"{name} ({suffix})"


def load_uploaded_files(uploaded_files: List) -> Dict[str, pd.DataFrame]:
    dataframes: Dict[str, pd.DataFrame] = {}
    for uploaded_file in uploaded_files:
        name = uploaded_file.name or "uploaded_file"
        if uploaded_file.size is None or uploaded_file.size > MAX_FILE_SIZE_BYTES:
            raise ValueError(f"File {name} is too large")

        content = uploaded_file.getvalue()
        lower_name = name.lower()

        if lower_name.endswith(".csv"):
            try:
                df = pd.read_csv(io.BytesIO(content), nrows=MAX_ROWS + 1)
            except Exception as exc:
                raise ValueError(f"Could not parse CSV file {name}") from exc

            if df.shape[0] < MIN_CSV_ROWS:
                raise ValueError(f"CSV files must contain at least {MIN_CSV_ROWS} rows")
            _validate_shape(df, f"File {name}")
            dataframes[_unique_name(dataframes, name)] = df
            continue

        if lower_name.endswith((".xls", ".xlsx")):
            if lower_name.endswith(".xlsx"):
                _validate_xlsx_archive(content, name)

            try:
                excel_file = pd.ExcelFile(io.BytesIO(content))
            except Exception as exc:
                raise ValueError(f"Could not parse Excel file {name}") from exc

            if len(excel_file.sheet_names) > MAX_SHEETS:
                raise ValueError(f"Excel file {name} contains more than {MAX_SHEETS} sheets")

            for sheet_name in excel_file.sheet_names:
                try:
                    sheet_df = pd.read_excel(excel_file, sheet_name=sheet_name, nrows=MAX_ROWS + 1)
                except Exception as exc:
                    raise ValueError(f"Could not parse sheet {sheet_name} in {name}") from exc
                _validate_shape(sheet_df, f"Sheet {sheet_name}")
                key = _unique_name(dataframes, f"{name}::{sheet_name}")
                dataframes[key] = sheet_df
            continue

        raise ValueError(f"Unsupported file type: {name}")

    return dataframes
