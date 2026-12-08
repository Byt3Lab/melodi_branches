from __future__ import annotations

import json
import re
import uuid
from typing import Any

from modules.melodi_branches.config import BranchConfig
from modules.melodi_branches.repositories.branch_repository import BranchRepository


DEFAULT_CATEGORIES: list[dict[str, str]] = [
    {"code": "HQ", "name": "Siège Social", "description": "Direction générale et administration centrale."},
    {"code": "AGENCY", "name": "Agence", "description": "Succursale régionale ou agence commerciale."},
    {"code": "POS", "name": "Point de Vente", "description": "Boutique, guichet ou comptoir opérationnel."},
    {"code": "CHAPTER", "name": "Antenne / Section", "description": "Antenne locale, section associative ou campus."},
]


class BranchError(Exception):
    status_code = 400
    code = "BRANCH_ERROR"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details or {}


class BranchValidationError(BranchError):
    status_code = 400
    code = "VALIDATION_FAILED"


class BranchNotFoundError(BranchError):
    status_code = 404
    code = "NOT_FOUND"


class BranchVetoError(BranchError):
    status_code = 409
    code = "DELETE_RESTRICTED"


class BranchService:
    def __init__(self, module: Any) -> None:
        self.module = module
        self.repo = BranchRepository(module)

    async def _emit_event(self, event_name: str, payload: dict[str, Any]) -> None:
        try:
            await self.module.notify_event_listener(event_name, payload)
        except Exception:
            pass
        event_bus = getattr(getattr(self.module, "app", None), "event_bus", None)
        if event_bus and hasattr(event_bus, "publish"):
            try:
                await event_bus.publish(self.module.dirname, event_name, payload)
            except Exception:
                pass

    async def _run_before_delete(self, hook_name: str, entity: Any, entity_id: Any, session: Any) -> None:
        payload = {
            "entity": entity,
            "entity_id": entity_id,
            "session": session,
            "allowed": True,
            "reason": None,
        }
        result = await self.module.execute_filter(hook_name, payload)
        if isinstance(result, dict) and result.get("allowed", True) is False:
            raise BranchVetoError(
                result.get("reason")
                or "Suppression refusée : cette agence est référencée par un autre module."
            )

    async def get_stats(self) -> dict[str, int]:
        return await self.repo.get_stats()

    # ─── Categories ────────────────────────────────────────────────────────────

    async def list_categories(self, **kwargs: Any) -> dict[str, Any]:
        items, total = await self.repo.list_categories(**kwargs)
        return {"items": [c.to_dict() for c in items], "total": total}

    async def save_category(self, payload: dict[str, Any], *, category_id_override: int | None = None) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise BranchValidationError("Le nom de la catégorie est requis.")
        code = str(payload.get("code") or re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")).strip().upper()
        data = {
            "code": code,
            "name": name,
            "description": str(payload.get("description") or "").strip() or None,
            "is_active": bool(payload.get("is_active", True)),
            "source_module": str(payload.get("source_module") or BranchConfig.DEFAULT_SOURCE_MODULE).strip(),
            "source_reference": str(payload.get("source_reference") or "").strip() or None,
        }
        target_id = category_id_override if category_id_override is not None else payload.get("id")
        if target_id is not None and str(target_id).strip() != "":
            updated = await self.repo.update_category(int(target_id), data)
            if not updated:
                raise BranchNotFoundError(f"Catégorie introuvable : {target_id}")
            return updated.to_dict()
        created = await self.repo.create_category(data)
        return created.to_dict()

    async def delete_category(self, category_id: int) -> dict[str, Any]:
        cid = int(category_id)
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_category(cid, session=session)
                if not entity:
                    raise BranchNotFoundError(f"Catégorie introuvable : {cid}")
                await self._run_before_delete("branch_category.before_delete", entity, cid, session)
                await self.repo.delete_category(cid, session=session)
        return {"id": cid, "deleted": True}

    # ─── Branches ──────────────────────────────────────────────────────────────

    async def list_branches(self, **kwargs: Any) -> dict[str, Any]:
        items, total = await self.repo.list_branches(**kwargs)
        return {"items": [b.to_dict() for b in items], "total": total}

    async def get_branch(self, branch_id: str) -> dict[str, Any]:
        bid = str(branch_id or "").strip()
        if not bid:
            raise BranchValidationError("branch_id requis.")
        obj = await self.repo.get_branch(bid) or await self.repo.get_branch_by_code(bid)
        if not obj:
            raise BranchNotFoundError(f"Agence introuvable : {bid}")
        return obj.to_dict()

    async def save_branch(self, payload: dict[str, Any], *, branch_id_override: str | None = None) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise BranchValidationError("Le nom de l'agence est requis.", details={"name": ["Champ requis"]})

        code = str(payload.get("code") or re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")).strip().upper()
        if not code:
            raise BranchValidationError("Le code de l'agence est requis.")

        raw_cat = payload.get("category_id")
        category_id = int(raw_cat) if raw_cat not in (None, "") else None
        if category_id is not None and not await self.repo.get_category(category_id):
            raise BranchNotFoundError(f"Catégorie introuvable : {category_id}")

        target_id = str(branch_id_override or payload.get("id") or "").strip()
        parent_id = str(payload.get("parent_branch_id") or "").strip() or None
        if parent_id and target_id and parent_id == target_id:
            raise BranchValidationError("Une agence ne peut pas être son propre parent.")

        country_code = str(payload.get("country_code") or "").strip().upper() or None
        currency_code = str(payload.get("currency_code") or "").strip().upper() or None
        is_hq = bool(payload.get("is_headquarters", False))
        metadata = payload.get("metadata")
        metadata_json = json.dumps(metadata, ensure_ascii=False) if isinstance(metadata, (dict, list)) else None

        data = {
            "code": code,
            "name": name,
            "category_id": category_id,
            "parent_branch_id": parent_id,
            "country_code": country_code,
            "region_id": str(payload.get("region_id") or "").strip() or None,
            "city_id": str(payload.get("city_id") or "").strip() or None,
            "currency_code": currency_code,
            "address": str(payload.get("address") or "").strip() or None,
            "phone": str(payload.get("phone") or "").strip() or None,
            "email": str(payload.get("email") or "").strip() or None,
            "timezone": str(payload.get("timezone") or "Africa/Douala").strip(),
            "is_headquarters": is_hq,
            "is_active": bool(payload.get("is_active", True)),
            "source_module": str(payload.get("source_module") or BranchConfig.DEFAULT_SOURCE_MODULE).strip(),
            "source_entity_type": str(payload.get("source_entity_type") or "").strip() or None,
            "source_entity_id": str(payload.get("source_entity_id") or "").strip() or None,
            "source_reference": str(payload.get("source_reference") or "").strip() or None,
            "source_url": str(payload.get("source_url") or "").strip() or None,
            "metadata_json": metadata_json,
        }

        async with self.module.app.db.get_session() as session:
            async with session.begin():
                if is_hq:
                    await self.repo.clear_hq_flag(session)
                existing = await self.repo.get_branch(target_id, session=session) if target_id else None
                if existing:
                    saved = await self.repo.update_branch(target_id, data, session=session)
                    event_name = "branch.updated"
                else:
                    new_id = target_id or f"br_{uuid.uuid4().hex[:12]}"
                    saved = await self.repo.create_branch({"id": new_id, **data}, session=session)
                    event_name = "branch.created"
                result = saved.to_dict()

        await self._emit_event(event_name, result)
        return result

    async def delete_branch(self, branch_id: str) -> dict[str, Any]:
        bid = str(branch_id or "").strip()
        if not bid:
            raise BranchValidationError("branch_id requis.")
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_branch(bid, session=session)
                if not entity:
                    raise BranchNotFoundError(f"Agence introuvable : {bid}")
                await self._run_before_delete("branch.before_delete", entity, bid, session)
                await self.repo.delete_branch(bid, session=session)
        await self._emit_event("branch.deleted", {"id": bid})
        return {"id": bid, "deleted": True}

    # ─── User-Branch Assignments ───────────────────────────────────────────────

    async def list_assignments(self, **kwargs: Any) -> dict[str, Any]:
        items, total = await self.repo.list_assignments(**kwargs)
        return {"items": [a.to_dict() for a in items], "total": total}

    async def assign_user(self, payload: dict[str, Any]) -> dict[str, Any]:
        user_id = str(payload.get("user_id") or "").strip()
        branch_id = str(payload.get("branch_id") or "").strip()
        if not user_id or not branch_id:
            raise BranchValidationError("user_id et branch_id sont requis.")
        if not await self.repo.get_branch(branch_id):
            raise BranchNotFoundError(f"Agence introuvable : {branch_id}")
        saved = await self.repo.upsert_assignment(
            {
                "user_id": user_id,
                "branch_id": branch_id,
                "role_label": str(payload.get("role_label") or "").strip() or None,
                "is_default": bool(payload.get("is_default", False)),
                "is_active": bool(payload.get("is_active", True)),
            }
        )
        return saved.to_dict()

    async def remove_assignment(self, assignment_id: int) -> dict[str, Any]:
        ok = await self.repo.delete_assignment(int(assignment_id))
        if not ok:
            raise BranchNotFoundError(f"Rattachement introuvable : {assignment_id}")
        return {"id": int(assignment_id), "deleted": True}

    async def resolve_batch(self, branch_ids: list[str]) -> dict[str, dict[str, Any]]:
        if not branch_ids:
            return {}
        rows, _ = await self.repo.list_branches(ids=branch_ids, limit=len(branch_ids) + 10)
        return {b.id: b.to_dict() for b in rows}

    # ─── Seeder idempotent ─────────────────────────────────────────────────────

    async def seed_defaults(self) -> dict[str, int]:
        created = {"categories": 0, "branches": 0}
        hq_cat_id = None
        for item in DEFAULT_CATEGORIES:
            existing = await self.repo.get_category_by_code(item["code"])
            if not existing:
                cat = await self.repo.create_category(
                    {
                        **item,
                        "is_active": True,
                        "source_module": BranchConfig.DEFAULT_SOURCE_MODULE,
                        "source_reference": "seed_defaults",
                    }
                )
                created["categories"] += 1
                if item["code"] == "HQ":
                    hq_cat_id = cat.id
            elif item["code"] == "HQ":
                hq_cat_id = existing.id

        if not await self.repo.get_branch_by_code("HQ_MAIN"):
            await self.repo.create_branch(
                {
                    "id": "br_hq_main",
                    "code": "HQ_MAIN",
                    "name": "Siège Principal",
                    "category_id": hq_cat_id,
                    "country_code": "CMR",
                    "currency_code": "XAF",
                    "timezone": "Africa/Douala",
                    "is_headquarters": True,
                    "is_active": True,
                    "source_module": BranchConfig.DEFAULT_SOURCE_MODULE,
                    "source_reference": "seed_defaults",
                }
            )
            created["branches"] += 1
        return created
