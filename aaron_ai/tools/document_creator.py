# -*- coding: utf-8 -*-
"""Универсальный генератор документов (.docx, .pdf, .xlsx/.xls, .csv, .html, .rtf, .md, .txt)."""
from __future__ import annotations

from datetime import datetime
import html
from pathlib import Path
from typing import List
import zipfile

from aaron_ai.config.logger import get_logger

logger = get_logger("tools.document_creator")


class UniversalDocumentCreator:
    """Генератор офисных документов с автономным fallback без внешних зависимостей."""

    @classmethod
    def save_document(cls, filepath: Path, content: str, title: str = "Aaron AI Document") -> Path:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        ext = filepath.suffix.lower()
        if ext == ".docx":
            return cls.create_docx(filepath, content, title)
        if ext in (".xls", ".xlsx", ".csv"):
            return cls.create_excel_or_csv(filepath, content, title)
        if ext == ".html":
            return cls.create_html(filepath, content, title)
        filepath.write_text(content, encoding="utf-8")
        return filepath

    @classmethod
    def create_excel_or_csv(cls, filepath: Path, content: str, title: str = "Aaron AI Table") -> Path:
        """
        Создаёт таблицу Excel (.xls / .xlsx через совместимую HTML-таблицу Office)
        или файл CSV с разделителем `;`.
        """
        filepath.parent.mkdir(parents=True, exist_ok=True)
        ext = filepath.suffix.lower()
        rows: List[List[str]] = []

        for line in (content or "").splitlines():
            s = line.strip()
            if not s or s.startswith("```"):
                continue
            if "|" in s:
                cells = [c.strip() for c in s.strip("|").split("|")]
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                rows.append(cells)
            elif ";" in s:
                rows.append([c.strip() for c in s.split(";")])
            elif "\t" in s:
                rows.append([c.strip() for c in s.split("\t")])
            else:
                rows.append([s])

        if ext in (".xls", ".xlsx"):
            tr_html: List[str] = []
            for row in rows:
                tds = "".join(
                    f"<td style='border:1px solid #cbd5e1;padding:6px;'>{html.escape(cell)}</td>"
                    for cell in row
                )
                tr_html.append(f"<tr>{tds}</tr>")
            xls_doc = (
                "<html xmlns:o='urn:schemas-microsoft-com:office:office' "
                "xmlns:x='urn:schemas-microsoft-com:office:excel' "
                "xmlns='http://www.w3.org/TR/REC-html40'>"
                f"<head><meta charset='utf-8'/><title>{html.escape(title)}</title></head>"
                f"<body><table>{''.join(tr_html)}</table></body></html>"
            )
            filepath.write_text(xls_doc, encoding="utf-8-sig")
            logger.info("Сохранена таблица Excel (%s): %s", ext, filepath)
            return filepath

        csv_lines = [";".join('"' + c.replace('"', '""') + '"' for c in row) for row in rows]
        filepath.write_text("\n".join(csv_lines) + "\n", encoding="utf-8-sig")
        logger.info("Сохранён CSV-документ: %s", filepath)
        return filepath

    @classmethod
    def create_docx(cls, filepath: Path, content: str, title: str = "Aaron AI Document") -> Path:
        """Создаёт валидный документ Word `.docx` (через python-docx или автономный OpenXML ZIP)."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        try:
            import docx  # type: ignore

            doc = docx.Document()
            doc.add_heading(title, level=0)
            for line in content.splitlines():
                stripped = line.strip()
                if stripped.startswith("# "):
                    doc.add_heading(stripped[2:], level=1)
                elif stripped.startswith("## "):
                    doc.add_heading(stripped[3:], level=2)
                else:
                    doc.add_paragraph(line)
            doc.save(str(filepath))
            return filepath
        except ImportError:
            pass

        paragraphs_xml = [
            f"<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>{html.escape(title)}</w:t></w:r></w:p>"
        ]
        for line in content.splitlines():
            paragraphs_xml.append(
                f"<w:p><w:r><w:t xml:space='preserve'>{html.escape(line)}</w:t></w:r></w:p>"
            )
        document_xml = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'>"
            f"<w:body>{''.join(paragraphs_xml)}</w:body></w:document>"
        )
        content_types_xml = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
            "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
            "<Default Extension='xml' ContentType='application/xml'/>"
            "<Override PartName='/word/document.xml' "
            "ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'/>"
            "</Types>"
        )
        rels_xml = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
            "<Relationship Id='rId1' "
            "Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' "
            "Target='word/document.xml'/></Relationships>"
        )
        with zipfile.ZipFile(filepath, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", document_xml)
        return filepath

    @classmethod
    def create_html(cls, filepath: Path, content: str, title: str = "Aaron AI Report") -> Path:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%d.%m.%Y %H:%M")
        body_html = "<br/>".join(html.escape(line) for line in content.splitlines())
        doc = (
            f"<!DOCTYPE html><html><head><meta charset='utf-8'/><title>{html.escape(title)}</title>"
            "<style>body{font-family:'Segoe UI',sans-serif;max-width:860px;margin:36px auto;line-height:1.65;color:#0f172a;}</style>"
            f"</head><body><h1>{html.escape(title)}</h1><small>{stamp}</small><hr/><div>{body_html}</div></body></html>"
        )
        filepath.write_text(doc, encoding="utf-8")
        return filepath
