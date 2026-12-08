from __future__ import annotations

from core import get_prefix_table
from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_branches"
PREFIX_TABLE = get_prefix_table(MODULE_NAME)


class BranchTables(BaseModuleTables):
    """Tables SQL dynamiquement préfixées pour melodi_branches."""

    CATEGORIES = f"{PREFIX_TABLE}categories"
    BRANCHES = f"{PREFIX_TABLE}branches"
    USER_BRANCHES = f"{PREFIX_TABLE}user_branches"


class BranchConfig:
    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500
    DEFAULT_SOURCE_MODULE = "melodi_branches"
