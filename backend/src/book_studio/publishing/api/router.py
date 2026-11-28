from fastapi import APIRouter, Response

from book_studio.publishing.api.schemas import (
    BlockOut,
    ChangeKindIn,
    CreateBlockIn,
    CreatePageIn,
    CreatePublicationIn,
    CreateSectionIn,
    DocumentIn,
    PageOut,
    PublicationOut,
    PublicationSummaryOut,
    PublicationTreeOut,
    SectionOut,
    StageIn,
    UpdateBlockIn,
    UpdatePublicationIn,
)
from book_studio.web.deps import PublicationsDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(tags=["publishing"], responses=ERROR_RESPONSES)


@router.get(
    "/publications", response_model=list[PublicationSummaryOut], operation_id="listPublications"
)
def list_publications(ws: WorkspaceDep, svc: PublicationsDep) -> list[PublicationSummaryOut]:
    return [PublicationSummaryOut.of_summary(s) for s in svc.summaries(ws)]


@router.post(
    "/publications",
    response_model=PublicationTreeOut,
    status_code=201,
    operation_id="createPublication",
)
def create_publication(
    body: CreatePublicationIn, ws: WorkspaceDep, svc: PublicationsDep
) -> PublicationTreeOut:
    return PublicationTreeOut.of_tree(
        svc.create(ws, body.kind, body.title, body.language, body.briefing)
    )


@router.get(
    "/publications/{publication_id}",
    response_model=PublicationTreeOut,
    operation_id="getPublication",
)
def get_publication(
    publication_id: str, ws: WorkspaceDep, svc: PublicationsDep
) -> PublicationTreeOut:
    out = PublicationTreeOut.of_tree(svc.tree(ws, publication_id))
    out.kind_locked_reason = svc.kind_change_blocker(ws, publication_id)
    return out


@router.put(
    "/publications/{publication_id}/kind",
    response_model=PublicationTreeOut,
    operation_id="changePublicationKind",
)
def change_kind(
    publication_id: str, body: ChangeKindIn, ws: WorkspaceDep, svc: PublicationsDep
) -> PublicationTreeOut:
    """Switches a still-empty publication to another Kind."""
    return PublicationTreeOut.of_tree(svc.change_kind(ws, publication_id, body.kind))


@router.patch(
    "/publications/{publication_id}",
    response_model=PublicationOut,
    operation_id="updatePublication",
)
def update_publication(
    publication_id: str, body: UpdatePublicationIn, ws: WorkspaceDep, svc: PublicationsDep
) -> PublicationOut:
    return PublicationOut.of(
        svc.update(ws, publication_id, title=body.title, language=body.language, status=body.status)
    )


@router.put(
    "/publications/{publication_id}/briefing",
    response_model=PublicationOut,
    operation_id="setBriefing",
)
def set_briefing(
    publication_id: str, body: DocumentIn, ws: WorkspaceDep, svc: PublicationsDep
) -> PublicationOut:
    return PublicationOut.of(svc.set_briefing(ws, publication_id, body.data))


@router.put(
    "/publications/{publication_id}/settings",
    response_model=PublicationOut,
    operation_id="setSettings",
)
def set_settings(
    publication_id: str, body: DocumentIn, ws: WorkspaceDep, svc: PublicationsDep
) -> PublicationOut:
    return PublicationOut.of(svc.set_settings(ws, publication_id, body.data))


@router.put(
    "/publications/{publication_id}/stage", response_model=PublicationOut, operation_id="setStage"
)
def set_stage(
    publication_id: str, body: StageIn, ws: WorkspaceDep, svc: PublicationsDep
) -> PublicationOut:
    return PublicationOut.of(svc.set_stage(ws, publication_id, body.stage))


@router.delete("/publications/{publication_id}", status_code=204, operation_id="deletePublication")
def delete_publication(publication_id: str, ws: WorkspaceDep, svc: PublicationsDep) -> Response:
    svc.delete(ws, publication_id)
    return Response(status_code=204)


@router.post(
    "/publications/{publication_id}/sections",
    response_model=SectionOut,
    status_code=201,
    operation_id="createSection",
)
def create_section(
    publication_id: str, body: CreateSectionIn, ws: WorkspaceDep, svc: PublicationsDep
) -> SectionOut:
    return SectionOut.of(svc.add_section(ws, publication_id, body.role, body.title, body.kind))


@router.delete("/sections/{section_id}", status_code=204, operation_id="deleteSection")
def delete_section(section_id: str, ws: WorkspaceDep, svc: PublicationsDep) -> Response:
    svc.delete_section(ws, section_id)
    return Response(status_code=204)


@router.post(
    "/sections/{section_id}/pages",
    response_model=PageOut,
    status_code=201,
    operation_id="createPage",
)
def create_page(
    section_id: str, body: CreatePageIn, ws: WorkspaceDep, svc: PublicationsDep
) -> PageOut:
    return PageOut.of(svc.add_page(ws, section_id, body.template, body.data))


@router.delete("/pages/{page_id}", status_code=204, operation_id="deletePage")
def delete_page(page_id: str, ws: WorkspaceDep, svc: PublicationsDep) -> Response:
    svc.delete_page(ws, page_id)
    return Response(status_code=204)


@router.post(
    "/pages/{page_id}/blocks", response_model=BlockOut, status_code=201, operation_id="createBlock"
)
def create_block(
    page_id: str, body: CreateBlockIn, ws: WorkspaceDep, svc: PublicationsDep
) -> BlockOut:
    return BlockOut.of(svc.add_block(ws, page_id, body.type, body.data, body.revision_id))


@router.patch("/blocks/{block_id}", response_model=BlockOut, operation_id="updateBlock")
def update_block(
    block_id: str, body: UpdateBlockIn, ws: WorkspaceDep, svc: PublicationsDep
) -> BlockOut:
    return BlockOut.of(svc.update_block(ws, block_id, data=body.data, revision_id=body.revision_id))


@router.delete("/blocks/{block_id}", status_code=204, operation_id="deleteBlock")
def delete_block(block_id: str, ws: WorkspaceDep, svc: PublicationsDep) -> Response:
    svc.delete_block(ws, block_id)
    return Response(status_code=204)
