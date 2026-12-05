import logging
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.models.complaint import Complaint
from app.schemas.complaint import (
    ComplaintAnalyzeRequest,
    ComplaintAnalyzeResponse,
    ComplaintDraftRequest,
    ComplaintDraftResponse,
    ComplaintUploadResponse,
    FSSAIPortalGuidance,
    UploadedEvidenceFile,
)
from app.services.complaint_service import CATEGORY_DISPLAY_MAP, ComplaintService
from app.services.gemini_service import AIServiceConfigError, AIServiceError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/complaints", tags=["FSSAI Complaint Assistance"])

_ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}


@router.post("/analyze", response_model=ComplaintAnalyzeResponse)
async def analyze_complaint(
    request: ComplaintAnalyzeRequest,
    db: Optional[AsyncSession] = Depends(get_db),
) -> ComplaintAnalyzeResponse:
    """
    Analyze a food safety incident description, classify category, extract structured details,
    identify missing fields, and generate follow-up questions.
    """
    service = ComplaintService()
    try:
        category, details, missing, questions, lang_code, mock_mode = (
            await service.analyze_complaint(request)
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    complaint_id: Optional[str] = None
    persisted = False
    if db is not None:
        try:
            record = Complaint(
                category=category,
                product_name=details.product_name,
                description=details.incident_description,
                location=details.location,
                purchase_date=details.purchase_date,
                extracted_details=details.model_dump(),
                status="analyzed",
            )
            db.add(record)
            await db.commit()
            await db.refresh(record)
            complaint_id = str(record.id)
            persisted = True
        except Exception as exc:
            logger.warning("Could not persist analyzed complaint: %s", exc)
            await db.rollback()

    return ComplaintAnalyzeResponse(
        complaint_id=complaint_id,
        persisted=persisted,
        category=category,
        category_display=CATEGORY_DISPLAY_MAP[category],
        extracted_details=details,
        missing_fields=missing,
        follow_up_questions=questions,
        language_used=lang_code,
        fssai_portal_guidance=FSSAIPortalGuidance(),
        mock_mode=mock_mode,
    )


@router.post("/draft", response_model=ComplaintDraftResponse)
async def draft_complaint(
    request: ComplaintDraftRequest,
    db: Optional[AsyncSession] = Depends(get_db),
) -> ComplaintDraftResponse:
    """
    Generate a structured FSSAI complaint draft for user review.
    Does NOT submit to FSSAI; includes official Food Safety Connect submission guidance.
    """
    service = ComplaintService()
    try:
        category, details, subject, draft_text, missing, lang_code, mock_mode = (
            await service.generate_draft(request)
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    complaint_id = request.complaint_id
    persisted = False

    if db is not None:
        try:
            record: Optional[Complaint] = None
            if complaint_id:
                try:
                    cid = uuid.UUID(complaint_id)
                    res = await db.execute(select(Complaint).where(Complaint.id == cid))
                    record = res.scalar_one_or_none()
                except ValueError:
                    record = None

            if record is not None:
                existing_extra = dict(record.extracted_details or {})
                merged_extra = {**existing_extra, **details.model_dump()}
                record.category = category
                record.product_name = details.product_name
                record.description = details.incident_description
                record.location = details.location
                record.purchase_date = details.purchase_date
                record.extracted_details = merged_extra
                record.complaint_draft = draft_text
                record.status = "draft_ready_for_user_review"
            else:
                record = Complaint(
                    category=category,
                    product_name=details.product_name,
                    description=details.incident_description,
                    location=details.location,
                    purchase_date=details.purchase_date,
                    extracted_details=details.model_dump(),
                    complaint_draft=draft_text,
                    status="draft_ready_for_user_review",
                )
                db.add(record)

            await db.commit()
            await db.refresh(record)
            complaint_id = str(record.id)
            persisted = True
        except Exception as exc:
            logger.warning("Could not persist complaint draft: %s", exc)
            await db.rollback()

    checklist = [
        "Verify product name, brand/manufacturer, and batch/lot number against the physical packaging.",
        "Confirm purchase date, shop/platform name, and full address/city.",
        "Attach clear photos of the defect/contamination, expiry date, FSSAI license number, and purchase receipt.",
        "Submit the reviewed draft directly on the official FSSAI portal (https://foscos.fssai.gov.in/consumergrievance/).",
    ]

    return ComplaintDraftResponse(
        complaint_id=complaint_id,
        persisted=persisted,
        status="draft_ready_for_user_review",
        category=category,
        category_display=CATEGORY_DISPLAY_MAP[category],
        extracted_details=details,
        subject_line=subject,
        complaint_draft=draft_text,
        missing_fields=missing,
        user_review_checklist=checklist,
        fssai_portal_guidance=FSSAIPortalGuidance(),
        language_used=lang_code,
        mock_mode=mock_mode,
    )


@router.post("/upload", response_model=ComplaintUploadResponse)
async def upload_complaint_evidence(
    files: List[UploadFile] = File(..., description="Supporting product images or purchase bills (JPG, PNG, WEBP, PDF)"),
    complaint_id: Optional[str] = Form(default=None),
    db: Optional[AsyncSession] = Depends(get_db),
) -> ComplaintUploadResponse:
    """Upload supporting photos or purchase bills to attach to a complaint draft."""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided for upload.")

    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    safe_folder = "general"
    parsed_uuid: Optional[uuid.UUID] = None
    if complaint_id and complaint_id.strip():
        try:
            parsed_uuid = uuid.UUID(complaint_id.strip())
            safe_folder = str(parsed_uuid)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="complaint_id must be a valid UUID.") from exc

    target_dir = settings.upload_path / "complaints" / safe_folder
    target_dir.mkdir(parents=True, exist_ok=True)

    saved_files: List[UploadedEvidenceFile] = []

    for upload in files:
        orig_name = Path(upload.filename or "evidence").name
        ext = Path(orig_name).suffix.lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}' for '{orig_name}'. Allowed: {', '.join(sorted(_ALLOWED_EXTENSIONS))}",
            )

        content = await upload.read()
        if not content:
            raise HTTPException(status_code=400, detail=f"Uploaded file '{orig_name}' is empty.")
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File '{orig_name}' exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB size limit.",
            )

        file_id = str(uuid.uuid4())
        stored_name = f"{file_id}{ext}"
        dest = target_dir / stored_name
        dest.write_bytes(content)

        saved_files.append(
            UploadedEvidenceFile(
                file_id=file_id,
                original_filename=orig_name,
                stored_filename=stored_name,
                content_type=upload.content_type or "application/octet-stream",
                size_bytes=len(content),
                relative_path=f"complaints/{safe_folder}/{stored_name}",
            )
        )

    attached = False
    if db is not None and parsed_uuid is not None:
        try:
            res = await db.execute(select(Complaint).where(Complaint.id == parsed_uuid))
            record = res.scalar_one_or_none()
            if record is not None:
                details = dict(record.extracted_details or {})
                existing_evidence = list(details.get("evidence_files") or [])
                existing_evidence.extend([f.model_dump() for f in saved_files])
                details["evidence_files"] = existing_evidence
                record.extracted_details = details
                await db.commit()
                attached = True
        except Exception as exc:
            logger.warning("Could not attach evidence metadata to complaint %s: %s", parsed_uuid, exc)
            await db.rollback()

    return ComplaintUploadResponse(
        complaint_id=str(parsed_uuid) if parsed_uuid else None,
        uploaded_count=len(saved_files),
        files=saved_files,
        attached_to_complaint_record=attached,
        note=(
            "Files stored for complaint preparation. Please upload these same photos/bills when "
            "submitting your complaint on the official FSSAI Food Safety Connect portal."
        ),
    )
