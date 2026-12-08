from __future__ import annotations

from core.page_builder import Component, Page
from core.routing import Request, Response
from core.routing.decorator import require_permission
from base.components import admin_layout


class BranchWebController:
    """Contrôleur Web SPA pour MELODI Agences (/admin/melodi_branches/). Zéro requête DB."""

    @staticmethod
    @require_permission("melodi_branches.branches:read")
    async def index(request: Request, response: Response):
        content = Component(module_name="melodi_branches", name="branches_shell")
        content.add_template("spa/branches_shell.html")
        page = Page("MELODI Agences", admin_layout(content))
        return await response.render_page(page)
