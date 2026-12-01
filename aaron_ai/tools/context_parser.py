# -*- coding: utf-8 -*-
"""Парсер контекста документов (.pdf, .docx, исходный код) для прикрепления в чат."""
from __future__ import annotations

from pathlib import Path

from aaron_ai.config.logger import get_logger

logger = get_logger("tools.context_parser")

MAX_FILE_CHARS = 120_000


class ContextParser:
    """Извлекает текстовое содержимое из пользовательских файлов и папок."""

    @classmethod
    def extract_text(cls, filepath: Path) -> str:
        if not filepath.is_file():
            return ""
        ext = filepath.suffix.lower()
        try:
            if ext == ".docx":
                import docx  # type: ignore

                d = docx.Document(str(filepath))
                parts = [p.text for p in d.paragraphs if p.text.strip()]
                for table in getattr(d, "tables", []):
                    for row in table.rows:
                        parts.append(" | ".join(c.text.strip() for c in row.cells))
                return "\n".join(parts)[:MAX_FILE_CHARS]
            if ext == ".pdf":
                import fitz  # type: ignore

                doc = fitz.open(str(filepath))
                pages = [page.get_text() for page in doc]
                return "\n".join(pages)[:MAX_FILE_CHARS]
            if ext in (".xlsx", ".xlsm"):
                import openpyxl  # type: ignore

                wb = openpyxl.load_workbook(str(filepath), read_only=True, data_only=True)
                lines = []
                for ws in wb.worksheets:
                    lines.append(f"### Лист: {ws.title}")
                    for row in ws.iter_rows(values_only=True):
                        vals = [str(c) for c in row if c is not None and str(c).strip()]
                        if vals:
                            lines.append(" | ".join(vals))
                try:
                    wb.close()
                except Exception:
                    pass
                return "\n".join(lines)[:MAX_FILE_CHARS]
            if ext == ".xls":
                import xlrd  # type: ignore

                book = xlrd.open_workbook(str(filepath))
                lines = []
                for sheet in book.sheets():
                    lines.append(f"### Лист: {sheet.name}")
                    for row_idx in range(sheet.nrows):
                        vals = [str(v) for v in sheet.row_values(row_idx) if str(v).strip()]
                        if vals:
                            lines.append(" | ".join(vals))
                return "\n".join(lines)[:MAX_FILE_CHARS]
        except Exception as exc:
            logger.warning("Специализированный парсер для %s недоступен (%s), чтение как текст.", filepath.name, exc)

        try:
            return filepath.read_text(encoding="utf-8", errors="ignore")[:MAX_FILE_CHARS]
        except Exception as exc:
            logger.error("Не удалось прочитать файл %s: %s", filepath, exc)
            return ""
