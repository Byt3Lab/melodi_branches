from datetime import datetime
from typing import Optional
from core.orm.model import BaseModel, Mapped, mapped_column, String, Boolean, DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship
from sqlalchemy import JSON
from modules.melodi_branches.config import BranchTables as BaseTables

class BranchModel(BaseModel):
    __tablename__ = BaseTables.COMPANY_BRANCHES

    branch_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(String(1000), nullable=True)
    parent_branch_id: Mapped[str] = mapped_column(String(100), nullable=True)
    manager_contact_id: Mapped[str] = mapped_column(String(100), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=True)
    phone: Mapped[str] = mapped_column(String(100), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=True)
    state: Mapped[str] = mapped_column(String(100), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=True)
    zip_code: Mapped[str] = mapped_column(String(20), nullable=True)
    street: Mapped[str] = mapped_column(String(255), nullable=True)
    street2: Mapped[str] = mapped_column(String(255), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    created_by: Mapped[str] = mapped_column(String(100), nullable=True)
    currency_code: Mapped[str] = mapped_column(String(3), default='XAF')
    timezone: Mapped[str] = mapped_column(String(50), default='Africa/Douala')
    tax_zone_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    # ── Géographie normalisée (nullable pour compatibilité avec les données existantes) ──
    city_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )
    zone_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )
    images_media_ids: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    video_media_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # ── Propriétés logiques de relations inter-modules ──────────────────────────
    @property
    def currency(self):
        return getattr(self, "_currency", None)

    @currency.setter
    def currency(self, val):
        self._currency = val

    @property
    def tax_zone(self):
        return getattr(self, "_tax_zone", None)

    @tax_zone.setter
    def tax_zone(self, val):
        self._tax_zone = val

    @property
    def city_ref(self):
        return getattr(self, "_city_ref", None)

    @city_ref.setter
    def city_ref(self, val):
        self._city_ref = val

    @property
    def geo_zone(self):
        return getattr(self, "_geo_zone", None)

    @geo_zone.setter
    def geo_zone(self, val):
        self._geo_zone = val

    categories = relationship(
        "BranchCategoryModel",
        secondary=BaseTables.BRANCH_CATEGORY_REL,
        primaryjoin="BranchModel.branch_id == BranchCategoryRelModel.branch_id",
        secondaryjoin="BranchCategoryModel.branch_category_id == BranchCategoryRelModel.branch_category_id"
    )

    @property
    def types_list(self) -> list[str]:
        return [cat.slug for cat in self.categories]

class BranchCategoryModel(BaseModel):
    __tablename__ = BaseTables.BRANCH_CATEGORIES

    branch_category_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255))
    title_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    icon: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=True)
    module_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    created_by: Mapped[str] = mapped_column(String(100), nullable=True)

class BranchCategoryRelModel(BaseModel):
    __tablename__ = BaseTables.BRANCH_CATEGORY_REL
    branch_id: Mapped[str] = mapped_column(String(100), ForeignKey(f"{BaseTables.COMPANY_BRANCHES}.branch_id"), primary_key=True)
    branch_category_id: Mapped[str] = mapped_column(String(100), ForeignKey(f"{BaseTables.BRANCH_CATEGORIES}.branch_category_id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    created_by: Mapped[str] = mapped_column(String(100), nullable=True)

class UserBranchModel(BaseModel):
    __tablename__ = BaseTables.USER_BRANCHES

    user_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    branch_id: Mapped[str] = mapped_column(String(100), ForeignKey(f"{BaseTables.COMPANY_BRANCHES}.branch_id"), primary_key=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    created_by: Mapped[str] = mapped_column(String(100), nullable=True)

    branch = relationship("BranchModel")