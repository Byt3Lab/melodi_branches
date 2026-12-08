from __future__ import annotations

from typing import Any

from core.module import ApplicationModule, Permission
from modules.melodi_branches.config import BranchTables
from modules.melodi_branches.controllers.api import BranchAPIController
from modules.melodi_branches.controllers.web import BranchWebController
from modules.melodi_branches.services import BranchService


class BranchesModule(ApplicationModule):
    """Module de base autonome de gestion multi-agences / succursales / antennes."""

    def __init__(self) -> None:
        super().__init__(name="melodi_branches", router_name="melodi_branches")
        self.branch_service: BranchService | None = None

    def _get_permissions(self) -> list[Permission]:
        return [
            Permission(self, "branches:read", description="Consulter les agences, catégories et rattachements"),
            Permission(self, "branches:write", description="Créer, modifier et supprimer les agences et rattachements"),
        ]

    async def run_dev_migrations(self) -> None:
        from modules.melodi_branches.models import BranchCategoryModel, BranchModel, UserBranchModel

        await self.app.db.create_all([BranchCategoryModel, BranchModel, UserBranchModel])

    def _register_actions(self) -> None:
        self.add_action("branches.list", self.action_list_branches)
        self.add_action("branches.get", self.action_get_branch)
        self.add_action("branches.save", self.action_save_branch)
        self.add_action("branches.categories.list", self.action_list_categories)
        self.add_action("branches.user.list", self.action_list_user_branches)
        self.add_action("branches.user.assign", self.action_assign_user)
        self.add_action("branches.resolve", self.action_resolve)
        self.add_action("branches.seed", self.action_seed)
        # Alias rétrocompatible
        self.add_action("get_branches", self.action_list_branches)

    def _register_routes(self) -> None:
        for router in (self.api_router, self.api_admin_router):
            router.add_route("/stats", BranchAPIController.stats, methods=["GET"])

            router.add_route("/branches", BranchAPIController.list_branches, methods=["GET"])
            router.add_route("/branches", BranchAPIController.save_branch, methods=["POST"])
            router.add_route("/branches/<branch_id>", BranchAPIController.get_branch, methods=["GET"])
            router.add_route("/branches/<branch_id>", BranchAPIController.save_branch, methods=["PUT"])
            router.add_route("/branches/<branch_id>", BranchAPIController.delete_branch, methods=["DELETE"])

            router.add_route("/categories", BranchAPIController.list_categories, methods=["GET"])
            router.add_route("/categories", BranchAPIController.save_category, methods=["POST"])
            router.add_route("/categories/<category_id>", BranchAPIController.save_category, methods=["PUT"])
            router.add_route("/categories/<category_id>", BranchAPIController.delete_category, methods=["DELETE"])

            router.add_route("/assignments", BranchAPIController.list_assignments, methods=["GET"])
            router.add_route("/assignments", BranchAPIController.assign_user, methods=["POST"])
            router.add_route("/assignments/<assignment_id>", BranchAPIController.remove_assignment, methods=["DELETE"])

            router.add_route("/seed", BranchAPIController.seed_defaults, methods=["POST"])

        self.admin_router.add_route("", BranchWebController.index, methods=["GET"])
        self.admin_router.add_route("/", BranchWebController.index, methods=["GET"])

    def _register_navigation(self) -> None:
        perm_read = "melodi_branches.branches:read"
        self.register_navigation(
            id="melodi_branches_root",
            label="Agences",
            icon="name=store&fill=white",
            url="/admin/melodi_branches/#/branches",
            priority=36,
            required_permission=perm_read,
            children=[
                {
                    "id": "melodi_branches_list",
                    "label": "Agences & Antennes",
                    "icon": "name=storefront&fill=white",
                    "url": "/admin/melodi_branches/#/branches",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_branches_categories",
                    "label": "Catégories",
                    "icon": "name=category&fill=white",
                    "url": "/admin/melodi_branches/#/categories",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_branches_assignments",
                    "label": "Rattachements",
                    "icon": "name=badge&fill=white",
                    "url": "/admin/melodi_branches/#/assignments",
                    "required_permission": perm_read,
                },
            ],
        )

    async def _integrate_with_base(self) -> None:
        await self.register_virtual_fk(
            target_module="base",
            hook_name="user.before_delete",
            source_table=BranchTables.USER_BRANCHES,
            source_column="user_id",
            target_table="ml_base_users",
            target_column="id",
            on_delete="CASCADE",
            description="Supprime les rattachements d'agence lorsqu'un utilisateur est supprimé.",
        )

    async def _integrate_with_geo(self) -> None:
        await self.register_virtual_fk(
            target_module="melodi_geo",
            hook_name="country.before_delete",
            source_table=BranchTables.BRANCHES,
            source_column="country_code",
            target_table="ml_melodi_geo_countries",
            target_column="code_iso",
            on_delete="SET_NULL",
            description="Détache country_code d'une agence si le pays est supprimé.",
        )

    async def _integrate_with_currency(self) -> None:
        await self.register_virtual_fk(
            target_module="melodi_currency",
            hook_name="currency.before_delete",
            source_table=BranchTables.BRANCHES,
            source_column="currency_code",
            target_table="ml_melodi_currency_currencies",
            target_column="code",
            on_delete="SET_NULL",
            description="Détache currency_code d'une agence si la devise est supprimée.",
        )

    async def load(self) -> None:
        self.permissions = self._get_permissions()
        self.branch_service = BranchService(self)

        if getattr(getattr(self.app, "server", None), "app", None) and self.app.server.app.debug:
            await self.run_dev_migrations()

        self._register_actions()
        self._register_routes()
        self._register_navigation()

        # Intégrations 100% optionnelles (le module fonctionne seul sans melodi_geo ni melodi_currency)
        await self.integration_with_module("base", self._integrate_with_base)
        await self.integration_with_module("melodi_geo", self._integrate_with_geo)
        await self.integration_with_module("melodi_currency", self._integrate_with_currency)

    # ─── Handlers d'Actions Inter-Modules ──────────────────────────────────────

    async def action_list_branches(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.branch_service is not None
        return await self.branch_service.list_branches(
            search=p.get("search"),
            category_id=p.get("category_id"),
            parent_branch_id=p.get("parent_branch_id"),
            country_code=p.get("country_code"),
            source_module=p.get("source_module"),
            active_only=bool(p.get("active_only", False)),
            ids=p.get("ids"),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_branch(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.branch_service is not None
        bid = p.get("branch_id") or p.get("id") or p.get("code")
        if not bid:
            return None
        try:
            return await self.branch_service.get_branch(str(bid))
        except Exception:
            return None

    async def action_save_branch(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.branch_service is not None
        return await self.branch_service.save_branch(payload or {})

    async def action_list_categories(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.branch_service is not None
        return await self.branch_service.list_categories(
            search=p.get("search"),
            source_module=p.get("source_module"),
            active_only=bool(p.get("active_only", False)),
        )

    async def action_list_user_branches(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.branch_service is not None
        return await self.branch_service.list_assignments(
            user_id=p.get("user_id"),
            branch_id=p.get("branch_id"),
        )

    async def action_assign_user(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.branch_service is not None
        return await self.branch_service.assign_user(payload or {})

    async def action_resolve(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.branch_service is not None
        return await self.branch_service.resolve_batch(p.get("branch_ids") or [])

    async def action_seed(self, payload: dict[str, Any] | None = None) -> dict[str, int]:
        assert self.branch_service is not None
        return await self.branch_service.seed_defaults()


module = BranchesModule()
