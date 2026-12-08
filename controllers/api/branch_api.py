from __future__ import annotations

from typing import Any

from core.routing import Request, Response
from core.routing.decorator import require_permission
from modules.melodi_branches.config import BranchConfig
from modules.melodi_branches.services import BranchError, BranchService


class BranchAPIController:
    """Contrôleur API REST JSON autonome pour `melodi_branches`."""

    @staticmethod
    def _get_service(request: Request) -> BranchService:
        module = getattr(request, "module", None) or request.app.module_manager.modules.get("melodi_branches")
        if module and getattr(module, "branch_service", None):
            return module.branch_service
        return BranchService(module)

    @staticmethod
    async def _read_json(request: Request) -> dict[str, Any]:
        if hasattr(request, "get_json"):
            data = request.get_json()
            if hasattr(data, "__await__"):
                data = await data
            return data if isinstance(data, dict) else {}
        data = getattr(request, "json", None)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _query(request: Request) -> dict[str, Any]:
        return getattr(request, "args", None) or getattr(request, "query", None) or {}

    @staticmethod
    def _parse_pagination(q: dict[str, Any]) -> tuple[int, int]:
        try:
            limit = int(q.get("limit", BranchConfig.DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = BranchConfig.DEFAULT_LIMIT
        try:
            offset = int(q.get("offset", 0))
        except (TypeError, ValueError):
            offset = 0
        return limit, offset

    @staticmethod
    def _parse_bool(val: Any, default: bool = False) -> bool:
        if val is None:
            return default
        if isinstance(val, bool):
            return val
        return str(val).strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _error_response(response: Response, exc: Exception):
        if isinstance(exc, BranchError):
            return response.render_json(
                {"success": False, "error": {"code": exc.code, "message": exc.message, "details": exc.details}},
                status_code=exc.status_code,
            )
        return response.render_json(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
            status_code=500,
        )

    @staticmethod
    @require_permission("melodi_branches.branches:read")
    async def stats(request: Request, response: Response):
        try:
            data = await BranchAPIController._get_service(request).get_stats()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    # ─── Branches ──────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_branches.branches:read")
    async def list_branches(request: Request, response: Response):
        try:
            q = BranchAPIController._query(request)
            limit, offset = BranchAPIController._parse_pagination(q)
            res = await BranchAPIController._get_service(request).list_branches(
                search=q.get("search") or q.get("q") or None,
                category_id=int(q["category_id"]) if q.get("category_id") else None,
                parent_branch_id=q.get("parent_branch_id") or None,
                country_code=q.get("country_code") or None,
                source_module=q.get("source_module") or None,
                active_only=BranchAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:read")
    async def get_branch(request: Request, response: Response):
        try:
            bid = request.params.get("branch_id") or BranchAPIController._query(request).get("branch_id")
            data = await BranchAPIController._get_service(request).get_branch(str(bid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:write")
    async def save_branch(request: Request, response: Response):
        try:
            body = await BranchAPIController._read_json(request)
            override = request.params.get("branch_id")
            data = await BranchAPIController._get_service(request).save_branch(body, branch_id_override=override)
            return response.render_json({"success": True, "data": data}, status_code=200 if override else 201)
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:write")
    async def delete_branch(request: Request, response: Response):
        try:
            q = BranchAPIController._query(request)
            bid = request.params.get("branch_id") or q.get("branch_id") or q.get("id")
            data = await BranchAPIController._get_service(request).delete_branch(str(bid or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    # ─── Categories ────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_branches.branches:read")
    async def list_categories(request: Request, response: Response):
        try:
            q = BranchAPIController._query(request)
            limit, offset = BranchAPIController._parse_pagination(q)
            res = await BranchAPIController._get_service(request).list_categories(
                search=q.get("search") or q.get("q") or None,
                source_module=q.get("source_module") or None,
                active_only=BranchAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:write")
    async def save_category(request: Request, response: Response):
        try:
            body = await BranchAPIController._read_json(request)
            raw_override = request.params.get("category_id")
            override = int(raw_override) if raw_override is not None else None
            data = await BranchAPIController._get_service(request).save_category(body, category_id_override=override)
            return response.render_json({"success": True, "data": data}, status_code=200 if override else 201)
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:write")
    async def delete_category(request: Request, response: Response):
        try:
            q = BranchAPIController._query(request)
            raw_id = request.params.get("category_id") or q.get("category_id") or q.get("id")
            if not raw_id:
                return response.render_json(
                    {"success": False, "error": {"code": "VALIDATION_FAILED", "message": "category_id requis"}},
                    status_code=400,
                )
            data = await BranchAPIController._get_service(request).delete_category(int(raw_id))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    # ─── Assignments ───────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_branches.branches:read")
    async def list_assignments(request: Request, response: Response):
        try:
            q = BranchAPIController._query(request)
            limit, offset = BranchAPIController._parse_pagination(q)
            res = await BranchAPIController._get_service(request).list_assignments(
                user_id=q.get("user_id") or None,
                branch_id=q.get("branch_id") or None,
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:write")
    async def assign_user(request: Request, response: Response):
        try:
            body = await BranchAPIController._read_json(request)
            data = await BranchAPIController._get_service(request).assign_user(body)
            return response.render_json({"success": True, "data": data}, status_code=201)
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:write")
    async def remove_assignment(request: Request, response: Response):
        try:
            q = BranchAPIController._query(request)
            raw_id = request.params.get("assignment_id") or q.get("assignment_id") or q.get("id")
            if not raw_id:
                return response.render_json(
                    {"success": False, "error": {"code": "VALIDATION_FAILED", "message": "assignment_id requis"}},
                    status_code=400,
                )
            data = await BranchAPIController._get_service(request).remove_assignment(int(raw_id))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_branches.branches:write")
    async def seed_defaults(request: Request, response: Response):
        try:
            data = await BranchAPIController._get_service(request).seed_defaults()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return BranchAPIController._error_response(response, exc)
