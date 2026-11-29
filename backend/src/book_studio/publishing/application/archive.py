"""Export one publication (an "exemplar") to a portable ``.zip`` and import it back.

Archive layout::

    manifest.json        format, version, publication, sections/pages/blocks, identity, assets
    blobs/<revision_id>  the bytes of every asset revision (checked against its sha256)

Import never reuses ids: the publication, its structure, assets and revisions get new ones,
and every old id found anywhere in the JSON (page and block data, settings, identity) is
rewritten. So a book can be imported twice, or into the workspace it came from. The import
is one transaction: on any error nothing is kept, and blobs already written are removed.
"""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from dataclasses import dataclass
from datetime import datetime
from typing import IO, Any

from book_studio.assets.application.service import Asset, AssetRevision, AssetService, MediaType
from book_studio.identity.application.service import IdentityService
from book_studio.kinds.application.registry import KindRegistry
from book_studio.publishing.domain.model import (
    Block,
    Page,
    Publication,
    PublicationStatus,
    PublicationTree,
    Section,
    SectionRole,
    check_block_type,
    check_language,
    check_title,
)
from book_studio.publishing.domain.ports import PublicationRepository
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import DomainError, InvalidInputError, NotFoundError
from book_studio.shared.ids import WorkspaceId, new_id
from book_studio.shared.provenance import Provenance
from book_studio.shared.uow import UnitOfWork

ARCHIVE_FORMAT = "book-studio.publication"
ARCHIVE_VERSION = 1
MANIFEST = "manifest.json"
_MAX_MANIFEST_BYTES = 50 * 1024 * 1024
_MAX_ENTRIES = 50_000
_ID_RE = re.compile(r"^[0-9a-f]{32}$")


@dataclass(frozen=True, slots=True)
class ArchiveLimits:
    """Guards against zip bombs: sizes are checked before anything is decompressed."""

    max_total_bytes: int = 4 * 1024 * 1024 * 1024
    max_entry_bytes: int = 512 * 1024 * 1024


def archive_filename(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:80] or "livro"
    return f"{slug}.exemplar.zip"


def _iso(value: datetime) -> str:
    return value.isoformat()


def _date(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value)) if value else None
    except ValueError:
        return None


def _ids_in(value: Any, out: set[str]) -> None:
    """Every string shaped like an id, anywhere in a JSON value."""
    if isinstance(value, str):
        if _ID_RE.fullmatch(value):
            out.add(value)
    elif isinstance(value, dict):
        for v in value.values():
            _ids_in(v, out)
    elif isinstance(value, list):
        for v in value:
            _ids_in(v, out)


def _remap(value: Any, ids: dict[str, str]) -> Any:
    """``value`` with every old id replaced by the new one (other strings untouched)."""
    if isinstance(value, str):
        return ids.get(value, value)
    if isinstance(value, dict):
        return {k: _remap(v, ids) for k, v in value.items()}
    if isinstance(value, list):
        return [_remap(v, ids) for v in value]
    return value


class PublicationArchiver:
    def __init__(
        self,
        repo: PublicationRepository,
        uow: UnitOfWork,
        kinds: KindRegistry,
        assets: AssetService,
        identity: IdentityService,
        limits: ArchiveLimits | None = None,
    ) -> None:
        self._repo = repo
        self._uow = uow
        self._kinds = kinds
        self._assets = assets
        self._identity = identity
        self._limits = limits or ArchiveLimits()

    # export -----------------------------------------------------------------
    def export(self, ws: WorkspaceId, tree: PublicationTree, out: IO[bytes]) -> None:
        """Writes the publication's archive to ``out`` (a binary file object)."""
        pub = tree.publication
        identity = self._identity.document(ws, pub.id)
        assets = self._assets.for_publication(ws, pub.id)
        assets.extend(self._referenced_elsewhere(ws, tree, identity, assets))
        manifest = {
            "format": ARCHIVE_FORMAT,
            "version": ARCHIVE_VERSION,
            "exported_at": _iso(utcnow()),
            "publication": {
                "id": pub.id,
                "kind": pub.kind,
                "title": pub.title,
                "language": pub.language,
                "status": pub.status.value,
                "current_stage": pub.current_stage,
                "briefing": pub.briefing,
                "settings": pub.settings,
                "created_at": _iso(pub.created_at),
                "updated_at": _iso(pub.updated_at),
            },
            "sections": [
                {
                    "id": st.section.id,
                    "kind": st.section.kind,
                    "role": st.section.role.value,
                    "title": st.section.title,
                    "position": st.section.position,
                    "pages": [
                        {
                            "id": pt.page.id,
                            "position": pt.page.position,
                            "template": pt.page.template,
                            "data": pt.page.data,
                            "blocks": [
                                {
                                    "id": b.id,
                                    "type": b.type,
                                    "position": b.position,
                                    "data": b.data,
                                    "asset_id": b.asset_id,
                                    "revision_id": b.revision_id,
                                }
                                for b in pt.blocks
                            ],
                        }
                        for pt in st.pages
                    ],
                }
                for st in tree.sections
            ],
            "identity": identity,
            "assets": [
                {
                    "id": asset.id,
                    "media_type": asset.media_type.value,
                    "name": asset.name,
                    "created_at": _iso(asset.created_at),
                    "revisions": [
                        {
                            "id": r.id,
                            "number": r.number,
                            "content_type": r.content_type,
                            "byte_size": r.byte_size,
                            "sha256": r.sha256,
                            "provenance": r.provenance.to_dict(),
                            "created_at": _iso(r.created_at),
                        }
                        for r in revisions
                    ],
                }
                for asset, revisions in assets
            ],
        }
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
            zf.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=1))
            for _, revisions in assets:
                for r in revisions:
                    data, _ = self._assets.read_revision(ws, r.id)
                    # Images and PDFs are already compressed: storing them is much faster.
                    compress = (
                        zipfile.ZIP_DEFLATED
                        if r.content_type.startswith(("text/", "application/json"))
                        else zipfile.ZIP_STORED
                    )
                    zf.writestr(f"blobs/{r.id}", data, compress_type=compress)

    def _referenced_elsewhere(
        self,
        ws: WorkspaceId,
        tree: PublicationTree,
        identity: dict[str, Any],
        own: list[tuple[Asset, list[AssetRevision]]],
    ) -> list[tuple[Asset, list[AssetRevision]]]:
        """Workspace-level (or other books') assets the book points at, so the copy is whole."""
        known = {r.id for _, revisions in own for r in revisions} | {a.id for a, _ in own}
        found: set[str] = set()
        _ids_in(tree.publication.settings, found)
        _ids_in(identity, found)
        for st in tree.sections:
            for pt in st.pages:
                _ids_in(pt.page.data, found)
                for b in pt.blocks:
                    _ids_in([b.data, b.revision_id], found)
        extra: dict[str, tuple[Asset, list[AssetRevision]]] = {}
        for candidate in sorted(found - known):
            try:
                revision = self._assets.get_revision(ws, candidate)
            except NotFoundError:
                continue  # an id that is not a revision (page, block, character…)
            if revision.asset_id not in extra and revision.asset_id not in known:
                asset = self._assets.get_asset(ws, revision.asset_id)
                extra[asset.id] = (asset, self._assets.list_revisions(ws, asset.id))
        return list(extra.values())

    # import -----------------------------------------------------------------
    def import_(self, ws: WorkspaceId, src: IO[bytes]) -> str:
        """Creates a new publication from an archive and returns its id (all or nothing)."""
        try:
            zf = zipfile.ZipFile(src)
        except zipfile.BadZipFile as exc:
            raise InvalidInputError("O arquivo não é um .zip de livro válido") from exc
        with zf:
            manifest = self._read_manifest(zf)
            written: list[str] = []
            try:
                pub_id = self._restore(ws, zf, manifest, written)
                self._uow.commit()
            except Exception as exc:
                self._uow.rollback()
                self._assets.purge_blobs(written)
                if isinstance(exc, DomainError):
                    raise
                if isinstance(exc, (KeyError, TypeError, ValueError, AttributeError)):
                    raise InvalidInputError(
                        "O manifest.json do livro está incompleto ou foi alterado"
                    ) from exc
                raise
        return pub_id

    def _read_manifest(self, zf: zipfile.ZipFile) -> dict[str, Any]:
        infos = zf.infolist()
        if len(infos) > _MAX_ENTRIES:
            raise InvalidInputError("O arquivo tem itens demais para um livro")
        if sum(i.file_size for i in infos) > self._limits.max_total_bytes:
            raise InvalidInputError("O livro descompactado passa do limite de tamanho")
        if any(i.file_size > self._limits.max_entry_bytes for i in infos):
            raise InvalidInputError("Um arquivo dentro do livro passa do limite de tamanho")
        try:
            info = zf.getinfo(MANIFEST)
        except KeyError as exc:
            raise InvalidInputError("O .zip não tem o manifest.json de um livro") from exc
        if info.file_size > _MAX_MANIFEST_BYTES:
            raise InvalidInputError("O manifest.json é grande demais")
        try:
            manifest = json.loads(zf.read(info))
        except (ValueError, UnicodeDecodeError) as exc:
            raise InvalidInputError("O manifest.json do livro está corrompido") from exc
        if not isinstance(manifest, dict) or manifest.get("format") != ARCHIVE_FORMAT:
            raise InvalidInputError("O .zip não é um livro exportado pelo Book Studio")
        version = manifest.get("version")
        if not isinstance(version, int) or version > ARCHIVE_VERSION:
            raise InvalidInputError(
                "O livro foi exportado por uma versão mais nova do Book Studio; atualize o app"
            )
        return manifest

    def _blob(self, zf: zipfile.ZipFile, rev: dict[str, Any]) -> bytes:
        name = f"blobs/{rev['id']}"
        try:
            data = zf.read(name)
        except KeyError as exc:
            raise InvalidInputError(f"Arquivo ausente no livro: {name}") from exc
        if hashlib.sha256(data).hexdigest() != rev.get("sha256"):
            raise InvalidInputError(f"Arquivo corrompido no livro: {name}")
        return data

    def _restore(
        self, ws: WorkspaceId, zf: zipfile.ZipFile, manifest: dict[str, Any], written: list[str]
    ) -> str:
        try:
            p = manifest["publication"]
            sections = list(manifest.get("sections") or [])
            asset_docs = list(manifest.get("assets") or [])
        except (KeyError, TypeError) as exc:
            raise InvalidInputError("O manifest.json do livro está incompleto") from exc
        kind = str(p.get("kind", ""))
        descriptor = self._kinds.descriptor(kind)  # unknown Kind → NotFound/InvalidInput
        stages = [s.value for s in descriptor.stages]

        ids: dict[str, str] = {str(p["id"]): new_id()}
        pub_id = ids[str(p["id"])]
        for st in sections:
            ids[str(st["id"])] = new_id()
            for pg in st.get("pages") or []:
                ids[str(pg["id"])] = new_id()
                for b in pg.get("blocks") or []:
                    ids[str(b["id"])] = new_id()

        # Assets first: their new ids are needed to rewrite the structure.
        for doc in asset_docs:
            asset = self._assets.create_asset(
                ws,
                MediaType(doc["media_type"]),
                str(doc.get("name") or "asset"),
                publication_id=pub_id,
                created_at=_date(doc.get("created_at")),
            )
            ids[str(doc["id"])] = asset.id
            for rev in sorted(doc.get("revisions") or [], key=lambda r: int(r.get("number", 0))):
                revision = self._assets.add_revision(
                    ws,
                    asset.id,
                    self._blob(zf, rev),
                    str(rev["content_type"]),
                    Provenance.from_dict(rev.get("provenance") or {}),
                    created_at=_date(rev.get("created_at")),
                )
                written.append(revision.blob_key)
                ids[str(rev["id"])] = revision.id

        now = utcnow()
        settings = self._kinds.validate_settings(kind, _remap(p.get("settings") or {}, ids))
        briefing = p.get("briefing")
        status = str(p.get("status", "draft"))
        stage = str(p.get("current_stage", ""))
        self._repo.add(
            Publication(
                id=pub_id,
                workspace_id=ws,
                kind=kind,
                title=check_title(str(p.get("title", ""))),
                language=check_language(str(p.get("language", "pt-BR"))),
                status=PublicationStatus(status)
                if status in PublicationStatus._value2member_map_
                else PublicationStatus.DRAFT,
                current_stage=stage if stage in stages else stages[0],
                briefing=self._kinds.validate_briefing(kind, _remap(briefing, ids))
                if briefing
                else None,
                settings=settings,
                created_at=_date(p.get("created_at")) or now,
                updated_at=now,
            )
        )
        self._uow.flush()  # rows have no ORM relationships: parents go first, by hand
        for st in sections:
            section_kind = str(st.get("kind") or kind)
            self._kinds.descriptor(section_kind)
            self._repo.add_section(
                Section(
                    ids[str(st["id"])],
                    pub_id,
                    section_kind,
                    SectionRole(st.get("role", "body")),
                    check_title(str(st.get("title") or "Miolo")),
                    int(st.get("position", 0)),
                )
            )
        self._uow.flush()
        for st in sections:
            for pg in st.get("pages") or []:
                self._repo.add_page(
                    Page(
                        ids[str(pg["id"])],
                        ids[str(st["id"])],
                        int(pg.get("position", 0)),
                        pg.get("template"),
                        _remap(pg.get("data") or {}, ids),
                    )
                )
        self._uow.flush()
        for st in sections:
            for pg in st.get("pages") or []:
                for b in pg.get("blocks") or []:
                    self._repo.add_block(self._block(b, ids[str(pg["id"])], ids))
        identity = manifest.get("identity")
        if isinstance(identity, dict):
            self._identity.restore(ws, pub_id, _remap(identity, ids))
        return pub_id

    @staticmethod
    def _block(b: dict[str, Any], page_id: str, ids: dict[str, str]) -> Block:
        def mapped(key: str) -> str | None:
            old = b.get(key)
            if not old:
                return None
            if old not in ids:
                raise InvalidInputError("Um bloco do livro aponta para um arquivo que não veio")
            return ids[old]

        return Block(
            ids[str(b["id"])],
            page_id,
            check_block_type(str(b["type"])),
            int(b.get("position", 0)),
            _remap(b.get("data") or {}, ids),
            mapped("asset_id"),
            mapped("revision_id"),
        )
