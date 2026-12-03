"""Document endpoints: upload, status, file download and deletion."""

from __future__ import annotations

import logging
import os
import re
import time
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse

from app.deps import get_services, validate_document_id
from app.models import DocumentStatus, UploadResponse
from app.services.cleanup import delete_document
from app.services.container import Services
from app.services.indexer import index_document

logger = logging.getLogger(__name__)

router = APIRouter(tags=["documents"])

CHUNK_BYTES = 1024 * 1024
PDF_MAGIC = b"%PDF-"
MAX_FILENAME_LEN = 120
MULTIPART_OVERHEAD = 1024 * 1024  # allowance for multipart boundaries and headers


def safe_display_name(raw: str | None) -> str:
    """Reduce a client-supplied filename to a harmless display label. It is never used as a path."""
    if not raw:
        return "document.pdf"
    base = os.path.basename(raw.replace("\\", "/"))
    cleaned = re.sub(r"[^A-Za-z0-9 ._()-]", "_", base).strip(" .")
    return cleaned[:MAX_FILENAME_LEN] or "document.pdf"


@router.post("/upload", status_code=202, response_model=UploadResponse)
async def upload_pdf(
    request: Request,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    services: Services = Depends(get_services),
) -> UploadResponse:
    """Store an uploaded PDF.

    The size cap is enforced twice: first from Content-Length, then while streaming to disk. The file
    must start with the PDF magic bytes. The client filename is never used as a path.
    """
    settings = services.settings
    max_bytes = settings.max_upload_bytes

    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > max_bytes + MULTIPART_OVERHEAD:
        raise HTTPException(status_code=413, detail=f"File is larger than {settings.max_upload_mb} MB.")

    doc_id = str(uuid.uuid4())
    settings.pdf_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = settings.pdf_dir / f"{doc_id}.part"
    final_path = settings.pdf_dir / f"{doc_id}.pdf"

    written = 0
    header = b""
    try:
        with tmp_path.open("wb") as handle:
            while chunk := await file.read(CHUNK_BYTES):
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(status_code=413, detail=f"File is larger than {settings.max_upload_mb} MB.")
                if len(header) < 1024:
                    header += chunk[: 1024 - len(header)]
                handle.write(chunk)

        if written == 0 or PDF_MAGIC not in header:
            raise HTTPException(status_code=415, detail="Only PDF files are accepted.")
        os.replace(tmp_path, final_path)
    except HTTPException:
        tmp_path.unlink(missing_ok=True)
        raise
    except OSError:
        tmp_path.unlink(missing_ok=True)
        logger.exception("Could not store upload")
        raise HTTPException(status_code=500, detail="Could not store the file.") from None
    finally:
        await file.close()

    services.registry.create(
        {
            "id": doc_id,
            "filename": safe_display_name(file.filename),
            "created_at": time.time(),
            "status": "processing",
            "stage": "Queued",
            "progress": 0.0,
            "page_count": None,
            "summary": "",
            "starter_questions": [],
            "error_code": None,
            "error_message": None,
        }
    )
    background.add_task(index_document, doc_id, services)
    return UploadResponse(document_id=doc_id, status="processing")


@router.get("/documents/{document_id}/status", response_model=DocumentStatus)
def get_status(document_id: str, services: Services = Depends(get_services)) -> DocumentStatus:
    """Return indexing progress and, once ready, the summary and starter questions."""
    doc_id = validate_document_id(document_id)
    record = services.registry.get(doc_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentStatus(
        document_id=doc_id,
        filename=record["filename"],
        status=record["status"],
        stage=record["stage"],
        progress=record["progress"],
        page_count=record["page_count"],
        summary=record["summary"],
        starter_questions=record["starter_questions"],
        error_code=record["error_code"],
        error_message=record["error_message"],
    )


@router.get("/documents/{document_id}/file")
def get_file(document_id: str, services: Services = Depends(get_services)) -> FileResponse:
    """Serve the stored PDF for the in-browser viewer."""
    doc_id = validate_document_id(document_id)
    path = services.settings.pdf_dir / f"{doc_id}.pdf"
    if services.registry.get(doc_id) is None or not path.exists():
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(path, media_type="application/pdf", headers={"X-Content-Type-Options": "nosniff"})


@router.delete("/documents/{document_id}", status_code=204)
def remove_document(document_id: str, services: Services = Depends(get_services)) -> Response:
    """Delete the PDF, its vectors and its registry entry."""
    doc_id = validate_document_id(document_id)
    if services.registry.get(doc_id) is None:
        raise HTTPException(status_code=404, detail="Document not found")
    delete_document(services, doc_id)
    return Response(status_code=204)
