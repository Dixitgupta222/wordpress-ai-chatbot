"""Knowledge document routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.knowledge import (
    KnowledgeDocumentCreateRequest,
    KnowledgeDocumentCreateResponse,
    KnowledgeDocumentDeleteResponse,
    KnowledgeDocumentUpdateRequest,
    KnowledgeDocumentUpdateResponse,
)
from app.services.embedding_service import OllamaEmbeddingError
from app.services.knowledge_ingestion_service import (
    DocumentContentChangedError,
    ingest_document,
)
from app.services.knowledge_update_service import (
    ConcurrentKnowledgeDocumentUpdateError,
    DocumentUpdateResult,
    KnowledgeDocumentNotFoundError,
    update_document,
)
from app.services.knowledge_deletion_service import (
    DocumentDeletionResult,
    KnowledgeDocumentDeletionNotFoundError,
    delete_document,
)
from app.repositories import KnowledgeDocumentRepository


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


@router.put(
    "/documents/{document_id}",
    response_model=KnowledgeDocumentUpdateResponse,
    description=(
        "Updates a knowledge document through the update service. "
        "Authentication is not implemented; this endpoint is not production-ready "
        "until authentication is added."
    ),
)
def update_knowledge_document(
    request: KnowledgeDocumentUpdateRequest,
    document_id: Annotated[int, Path(gt=0)],
    session: Session = Depends(get_db),
) -> KnowledgeDocumentUpdateResponse:
    """Verify document identity and delegate replacement to the update service."""
    try:
        with session.begin():
            document = KnowledgeDocumentRepository(session).get_by_id(document_id)
            if document is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Knowledge document with ID {document_id} does not exist.",
                )
            if (
                document.source_type != request.source_type
                or document.source_identifier != request.source_identifier
            ):
                raise HTTPException(
                    status_code=409,
                    detail="The supplied source identity does not match this document ID.",
                )

        result: DocumentUpdateResult = update_document(
            session,
            source_type=request.source_type,
            source_identifier=request.source_identifier,
            title=request.title,
            content=request.content,
            source_url=request.source_url,
        )
    except KnowledgeDocumentNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConcurrentKnowledgeDocumentUpdateError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except HTTPException:
        raise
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

    return KnowledgeDocumentUpdateResponse(
        document_id=result.document_id,
        chunks_created=result.chunks_created,
        status=result.status,
    )


@router.delete(
    "/documents/{document_id}",
    response_model=KnowledgeDocumentDeleteResponse,
    description=(
        "Deletes a knowledge document through the deletion service. "
        "Authentication is not implemented; this endpoint is not production-ready "
        "until authentication is added."
    ),
)
def delete_knowledge_document(
    document_id: Annotated[int, Path(gt=0)],
    session: Session = Depends(get_db),
) -> KnowledgeDocumentDeleteResponse:
    """Delete a knowledge document using the existing deletion service."""
    try:
        result: DocumentDeletionResult = delete_document(session, document_id)
    except KnowledgeDocumentDeletionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="The knowledge database is temporarily unavailable.",
        ) from None

    return KnowledgeDocumentDeleteResponse(
        document_id=result.document_id,
        status=result.status,
    )
