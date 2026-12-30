"""Knowledge document routes."""

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.knowledge import (
    KnowledgeDocumentCreateRequest,
    KnowledgeDocumentCreateResponse,
)
from app.services.embedding_service import OllamaEmbeddingError
from app.services.knowledge_ingestion_service import (
    DocumentContentChangedError,
    ingest_document,
)


router = APIRouter(prefix="/knowledge", tags=["Knowledge"])


@router.post(
    "/documents",
    response_model=KnowledgeDocumentCreateResponse,
    status_code=201,
    description=(
        "Creates a knowledge document through the ingestion service. "
        "Authentication is not implemented; this endpoint is not production-ready "
        "until authentication is added."
    ),
)
def create_knowledge_document(
    request: KnowledgeDocumentCreateRequest,
    response: Response,
    session: Session = Depends(get_db),
) -> KnowledgeDocumentCreateResponse:
    """Create a new document and its chunks using the ingestion service."""
    try:
        result = ingest_document(
            session,
            source_type=request.source_type,
            source_identifier=request.source_identifier,
            title=request.title,
            content=request.content,
            source_url=request.source_url,
        )
    except DocumentContentChangedError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except OllamaEmbeddingError:
        raise HTTPException(
            status_code=503,
            detail="Knowledge embedding is temporarily unavailable.",
        ) from None
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="The knowledge database is temporarily unavailable.",
        ) from None

    response.status_code = 201 if result.status == "created" else 200
    return KnowledgeDocumentCreateResponse(
        document_id=result.document_id,
        chunks_created=result.chunks_created,
        status=result.status,
    )
