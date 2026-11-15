from __future__ import annotations

from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_branches"
PREFIX_TABLE = "ml_base_"


class BranchTables(BaseModuleTables):
    COMPANY_BRANCHES = f"{PREFIX_TABLE}company_branches"
    USER_BRANCHES = f"{PREFIX_TABLE}user_branches"
    BRANCH_CATEGORIES = f"{PREFIX_TABLE}branch_categories"
    BRANCH_CATEGORY_REL = f"{PREFIX_TABLE}branch_category_rel"
    CURRENCIES = f"{PREFIX_TABLE}currencies"
    TAX_ZONES = f"{PREFIX_TABLE}tax_zones"
    GEO_CITIES = f"{PREFIX_TABLE}geo_cities"
    GEO_ZONES = f"{PREFIX_TABLE}geo_zones"
