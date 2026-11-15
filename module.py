from __future__ import annotations

from typing import Any
from core.module import ApplicationModule
from modules.melodi_branches.controllers.api import BranchesAPIController
from modules.melodi_branches.controllers.web import BranchesWebController
from modules.melodi_branches.repositories.branch_repository import BranchRepository


class BranchesModule(ApplicationModule):
    def __init__(self):
        super().__init__(name="melodi_branches", router_name="melodi_branches")
        self.branch_repo: BranchRepository | None = None

    async def load(self):
        self.branch_repo = BranchRepository(self)

        # 1. Routes API
        self.api_router.add_route("/branches", BranchesAPIController.get_branches, methods=["GET"])
        self.api_router.add_route("/branches/<branch_id>", BranchesAPIController.get_branch, methods=["GET"])

        self.api_admin_router.add_route("/branches", BranchesAPIController.get_branches, methods=["GET"])
        self.api_admin_router.add_route("/branches", BranchesAPIController.create_branch, methods=["POST"])
        self.api_admin_router.add_route("/branches/<branch_id>", BranchesAPIController.get_branch, methods=["GET"])
        self.api_admin_router.add_route("/branches/<branch_id>", BranchesAPIController.update_branch, methods=["PUT"])
        self.api_admin_router.add_route("/branches/<branch_id>", BranchesAPIController.delete_branch, methods=["DELETE"])
        self.api_admin_router.add_route("/categories", BranchesAPIController.get_categories, methods=["GET"])
        self.api_admin_router.add_route("/categories", BranchesAPIController.create_category, methods=["POST"])

        # 2. Routes Web
        self.admin_router.add_route("/", BranchesWebController.index, methods=["GET"])

        # 3. Actions Hooks
        self.add_action("get_branches", self.action_get_branches)
        self.add_action("get_branch_by_id", self.action_get_branch_by_id)

        # 4. Navigation
        self.add_navigation()

    def add_navigation(self):
        self.app.registry.add_nav_item(
            {
                "id": "nav_melodi_branches",
                "label": "Agences",
                "icon": "name=store&fill=white",
                "url": "/admin/melodi_branches/",
                "priority": 70,
                "module_name": self.name
            },
            zone="admin_sidebar"
        )

    async def action_get_branches(self, payload: dict | None = None) -> list[dict[str, Any]]:
        branches = await self.branch_repo.get_all_branches()
        return [b.to_dict() if hasattr(b, "to_dict") else {"branch_id": b.branch_id, "name": b.name, "code": b.code} for b in branches]

    async def action_get_branch_by_id(self, payload: dict) -> dict[str, Any] | None:
        branch_id = payload.get("branch_id")
        b = await self.branch_repo.get_branch_by_id(branch_id)
        if not b:
            return None
        return b.to_dict() if hasattr(b, "to_dict") else {"branch_id": b.branch_id, "name": b.name, "code": b.code}


module = BranchesModule()
