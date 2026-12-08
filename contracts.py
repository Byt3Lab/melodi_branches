from __future__ import annotations

from typing import Any, List, Optional, TypedDict


class ListBranchesPayload(TypedDict, total=False):
    search: str
    category_id: int
    parent_branch_id: str
    country_code: str
    source_module: str
    active_only: bool
    ids: List[str]
    limit: int
    offset: int


class AssignUserBranchPayload(TypedDict, total=False):
    user_id: str
    branch_id: str
    role_label: str
    is_default: bool


class BeforeDeleteFilterPayload(TypedDict, total=False):
    entity: Any
    entity_id: Any
    session: Any
    allowed: bool
    reason: Optional[str]
