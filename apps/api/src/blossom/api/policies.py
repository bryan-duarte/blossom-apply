from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Request, UploadFile

from blossom.api.actor import StaffActor, SupervisorActor
from blossom.api.deps import container_of
from blossom.api.rate_limit import SENSITIVE_RATE, limiter
from blossom.container import Container
from blossom.modules.policies.contract import PolicyDocumentView, RuleSet, RuleSetsView, SaveRuleSet

router = APIRouter(prefix="/policies", tags=["policies"])

UPLOAD_READ_LIMIT = 2 * 1024 * 1024 + 1
# The form is read before the session check runs, so the body limit is what stops a huge upload.
MULTIPART_OVERHEAD_BYTES = 64 * 1024
MAX_UPLOAD_BODY_BYTES = UPLOAD_READ_LIMIT + MULTIPART_OVERHEAD_BYTES

AppContainer = Annotated[Container, Depends(container_of)]


@router.get("/rules")
async def get_rules(_: StaffActor, container: AppContainer) -> RuleSetsView:
    return await container.policies.rule_sets()


@router.put("/rules")
@limiter.limit(SENSITIVE_RATE)
async def save_rules(
    request: Request, command: SaveRuleSet, actor: SupervisorActor, container: AppContainer
) -> RuleSet:
    return await container.policies.save_rule_set(actor, command)


@router.get("/documents")
async def list_documents(_: StaffActor, container: AppContainer) -> list[PolicyDocumentView]:
    return await container.policies.documents()


@router.post("/documents", status_code=201, max_body_size=MAX_UPLOAD_BODY_BYTES)
@limiter.limit(SENSITIVE_RATE)
async def add_document(
    request: Request,
    file: UploadFile,
    actor: SupervisorActor,
    container: AppContainer,
    background_tasks: BackgroundTasks,
) -> PolicyDocumentView:
    content = await file.read(UPLOAD_READ_LIMIT)
    document = await container.policies.add_document(actor, file.filename or "", content)
    background_tasks.add_task(container.policies.ingest, document.id, content, document.file_type)
    return document


@router.put("/documents/{document_id}/approve")
@limiter.limit(SENSITIVE_RATE)
async def approve_document(
    request: Request, document_id: UUID, actor: SupervisorActor, container: AppContainer
) -> PolicyDocumentView:
    return await container.policies.approve_document(actor, document_id)
