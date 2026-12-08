"""
modules/melodi_branches/models/branch_model.py
==============================================
Modèles autonomes multi-agences / succursales / antennes.
- Zéro FK SQL physique inter-modules (`country_code`, `region_id`, `city_id`, `currency_code`, `user_id` sont des identifiants logiques).
- Traçabilité d'origine complète (`source_module`, `source_entity_type`, `source_entity_id`, `source_reference`, `source_url`, `metadata_json`).
- Toutes les contraintes/index sont dynamiquement préfixés via `BranchTables`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import ForeignKey, Index, UniqueConstraint
from core.orm.model import (
    BaseModel,
    Boolean,
    DateTime,
    Integer,
    Mapped,
    String,
    Text,
    mapped_column,
    relationship,
)
from modules.melodi_branches.config import BranchConfig, BranchTables


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _loads_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


class BranchCategoryModel(BaseModel):
    """Catégorie d'agence (Siège social, Agence, Point de vente, Antenne locale, Campus, etc.)."""

    __tablename__ = BranchTables.CATEGORIES
    __table_args__ = (
        UniqueConstraint("code", name=f"uq_{BranchTables.CATEGORIES}_code"),
        UniqueConstraint("name", name=f"uq_{BranchTables.CATEGORIES}_name"),
        Index(f"ix_{BranchTables.CATEGORIES}_active", "is_active"),
        Index(f"ix_{BranchTables.CATEGORIES}_source_module", "source_module"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    source_module: Mapped[str] = mapped_column(
        String(80), default=BranchConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class BranchModel(BaseModel):
    """Agence / Succursale / Antenne (hiérarchique via parent_branch_id)."""

    __tablename__ = BranchTables.BRANCHES
    __table_args__ = (
        UniqueConstraint("code", name=f"uq_{BranchTables.BRANCHES}_code"),
        Index(f"ix_{BranchTables.BRANCHES}_active_hq", "is_active", "is_headquarters"),
        Index(f"ix_{BranchTables.BRANCHES}_country_code", "country_code"),
        Index(f"ix_{BranchTables.BRANCHES}_source_module", "source_module"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)

    category_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey(
            f"{BranchTables.CATEGORIES}.id",
            name=f"fk_{BranchTables.BRANCHES}_category_id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    parent_branch_id: Mapped[Optional[str]] = mapped_column(
        String(64),
        ForeignKey(
            f"{BranchTables.BRANCHES}.id",
            name=f"fk_{BranchTables.BRANCHES}_parent_branch_id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    # Identifiants logiques optionnels vers melodi_geo & melodi_currency (zéro FK SQL physique)
    country_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    region_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    city_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    currency_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)

    # Coordonnées autonomes (saisie libre utilisable même sans melodi_geo / melodi_contacts)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    timezone: Mapped[Optional[str]] = mapped_column(String(64), default="Africa/Douala", nullable=True)

    is_headquarters: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Traçabilité d'origine inter-modules
    source_module: Mapped[str] = mapped_column(
        String(80), default=BranchConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_entity_type: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source_entity_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    category: Mapped[Optional["BranchCategoryModel"]] = relationship(
        "BranchCategoryModel", lazy="selectin"
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "category_id": self.category_id,
            "category_name": self.category.name if getattr(self, "category", None) else None,
            "parent_branch_id": self.parent_branch_id,
            "country_code": self.country_code,
            "region_id": self.region_id,
            "city_id": self.city_id,
            "currency_code": self.currency_code,
            "address": self.address,
            "phone": self.phone,
            "email": self.email,
            "timezone": self.timezone,
            "is_headquarters": bool(self.is_headquarters),
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_entity_type": self.source_entity_type,
            "source_entity_id": self.source_entity_id,
            "source_reference": self.source_reference,
            "source_url": self.source_url,
            "metadata": _loads_json(self.metadata_json, {}),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class UserBranchModel(BaseModel):
    """Rattachement logique d'un utilisateur (`base`) à une ou plusieurs agences."""

    __tablename__ = BranchTables.USER_BRANCHES
    __table_args__ = (
        UniqueConstraint("user_id", "branch_id", name=f"uq_{BranchTables.USER_BRANCHES}_user_branch"),
        Index(f"ix_{BranchTables.USER_BRANCHES}_user_id", "user_id"),
        Index(f"ix_{BranchTables.USER_BRANCHES}_branch_id", "branch_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Identifiant logique vers base.users (pas de FK SQL physique inter-modules)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    branch_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            f"{BranchTables.BRANCHES}.id",
            name=f"fk_{BranchTables.USER_BRANCHES}_branch_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    role_label: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)

    branch: Mapped["BranchModel"] = relationship("BranchModel", lazy="selectin")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "branch_id": self.branch_id,
            "branch_code": self.branch.code if getattr(self, "branch", None) else None,
            "branch_name": self.branch.name if getattr(self, "branch", None) else None,
            "role_label": self.role_label,
            "is_default": bool(self.is_default),
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
