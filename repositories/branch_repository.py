from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy import delete as sqla_delete, func, or_, select, update as sqla_update

from modules.melodi_branches.config import BranchConfig
from modules.melodi_branches.models.branch_model import (
    BranchCategoryModel,
    BranchModel,
    UserBranchModel,
)


class BranchRepository:
    def __init__(self, module: Any) -> None:
        self.module = module

    def _clamp_pagination(self, limit: int | None, offset: int | None) -> tuple[int, int]:
        lim = BranchConfig.DEFAULT_LIMIT if limit is None else max(1, min(int(limit), BranchConfig.MAX_LIMIT))
        off = 0 if offset is None else max(0, int(offset))
        return lim, off

    async def get_stats(self) -> dict[str, int]:
        async with self.module.app.db.get_session() as session:
            branches = int((await session.execute(select(func.count(BranchModel.id)))).scalar() or 0)
            active_branches = int(
                (await session.execute(select(func.count(BranchModel.id)).where(BranchModel.is_active.is_(True)))).scalar()
                or 0
            )
            categories = int((await session.execute(select(func.count(BranchCategoryModel.id)))).scalar() or 0)
            assignments = int((await session.execute(select(func.count(UserBranchModel.id)))).scalar() or 0)
            return {
                "branches": branches,
                "active_branches": active_branches,
                "categories": categories,
                "assignments": assignments,
            }

    # ─── Categories ────────────────────────────────────────────────────────────

    async def list_categories(
        self,
        *,
        search: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[BranchCategoryModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(BranchCategoryModel)
            if active_only:
                stmt = stmt.where(BranchCategoryModel.is_active.is_(True))
            if source_module:
                stmt = stmt.where(BranchCategoryModel.source_module == source_module.strip())
            if search:
                q = search.strip().lower()
                stmt = stmt.where(
                    or_(
                        func.lower(BranchCategoryModel.code).contains(q),
                        func.lower(BranchCategoryModel.name).contains(q),
                    )
                )
            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(stmt.order_by(BranchCategoryModel.name.asc()).limit(lim).offset(off))
            ).scalars().all()
            return list(rows), total

    async def get_category(self, category_id: int, session: Any = None) -> BranchCategoryModel | None:
        if session is not None:
            return (await session.execute(select(BranchCategoryModel).where(BranchCategoryModel.id == int(category_id)))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(BranchCategoryModel).where(BranchCategoryModel.id == int(category_id)))).scalar_one_or_none()

    async def get_category_by_code(self, code: str, session: Any = None) -> BranchCategoryModel | None:
        norm = code.strip().upper()
        if session is not None:
            return (await session.execute(select(BranchCategoryModel).where(BranchCategoryModel.code == norm))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(BranchCategoryModel).where(BranchCategoryModel.code == norm))).scalar_one_or_none()

    async def create_category(self, data: dict[str, Any]) -> BranchCategoryModel:
        async with self.module.app.db.get_session() as session:
            obj = BranchCategoryModel(**data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def update_category(self, category_id: int, data: dict[str, Any]) -> BranchCategoryModel | None:
        async with self.module.app.db.get_session() as session:
            obj = await self.get_category(category_id, session=session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_category(self, category_id: int, session: Any) -> None:
        await session.execute(sqla_delete(BranchCategoryModel).where(BranchCategoryModel.id == int(category_id)))

    # ─── Branches ──────────────────────────────────────────────────────────────

    async def list_branches(
        self,
        *,
        search: str | None = None,
        category_id: int | None = None,
        parent_branch_id: str | None = None,
        country_code: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        ids: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[BranchModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(BranchModel)
            if active_only:
                stmt = stmt.where(BranchModel.is_active.is_(True))
            if category_id is not None:
                stmt = stmt.where(BranchModel.category_id == int(category_id))
            if parent_branch_id:
                stmt = stmt.where(BranchModel.parent_branch_id == parent_branch_id.strip())
            if country_code:
                stmt = stmt.where(BranchModel.country_code == country_code.strip().upper())
            if source_module:
                stmt = stmt.where(BranchModel.source_module == source_module.strip())
            if ids:
                norm_ids = [str(i).strip() for i in ids if i]
                if norm_ids:
                    stmt = stmt.where(BranchModel.id.in_(norm_ids))
            if search:
                q = search.strip().lower()
                stmt = stmt.where(
                    or_(
                        func.lower(BranchModel.code).contains(q),
                        func.lower(BranchModel.name).contains(q),
                        func.lower(func.coalesce(BranchModel.email, "")).contains(q),
                        func.lower(func.coalesce(BranchModel.address, "")).contains(q),
                    )
                )

            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(BranchModel.is_headquarters.desc(), BranchModel.name.asc())
                    .limit(lim)
                    .offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_branch(self, branch_id: str, session: Any = None) -> BranchModel | None:
        if session is not None:
            return (await session.execute(select(BranchModel).where(BranchModel.id == branch_id))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(BranchModel).where(BranchModel.id == branch_id))).scalar_one_or_none()

    async def get_branch_by_code(self, code: str, session: Any = None) -> BranchModel | None:
        norm = code.strip().upper()
        if session is not None:
            return (await session.execute(select(BranchModel).where(BranchModel.code == norm))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(BranchModel).where(BranchModel.code == norm))).scalar_one_or_none()

    async def clear_hq_flag(self, session: Any) -> None:
        await session.execute(sqla_update(BranchModel).values(is_headquarters=False))

    async def create_branch(self, data: dict[str, Any], session: Any = None) -> BranchModel:
        if session is not None:
            obj = BranchModel(**data)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own:
            obj = BranchModel(**data)
            own.add(obj)
            await own.commit()
            await own.refresh(obj)
            return obj

    async def update_branch(self, branch_id: str, data: dict[str, Any], session: Any = None) -> BranchModel | None:
        if session is not None:
            obj = await self.get_branch(branch_id, session=session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own:
            obj = await self.get_branch(branch_id, session=own)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await own.commit()
            await own.refresh(obj)
            return obj

    async def delete_branch(self, branch_id: str, session: Any) -> None:
        await session.execute(sqla_delete(BranchModel).where(BranchModel.id == branch_id))

    # ─── User-Branch Assignments ───────────────────────────────────────────────

    async def list_assignments(
        self,
        *,
        user_id: str | None = None,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[UserBranchModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(UserBranchModel)
            if user_id:
                stmt = stmt.where(UserBranchModel.user_id == str(user_id).strip())
            if branch_id:
                stmt = stmt.where(UserBranchModel.branch_id == str(branch_id).strip())
            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(UserBranchModel.is_default.desc(), UserBranchModel.id.asc())
                    .limit(lim)
                    .offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def upsert_assignment(self, data: dict[str, Any]) -> UserBranchModel:
        async with self.module.app.db.get_session() as session:
            if data.get("is_default"):
                await session.execute(
                    sqla_update(UserBranchModel)
                    .where(UserBranchModel.user_id == data["user_id"])
                    .values(is_default=False)
                )
            res = await session.execute(
                select(UserBranchModel).where(
                    UserBranchModel.user_id == data["user_id"],
                    UserBranchModel.branch_id == data["branch_id"],
                )
            )
            existing = res.scalar_one_or_none()
            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
                await session.commit()
                await session.refresh(existing)
                return existing
            obj = UserBranchModel(**data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_assignment(self, assignment_id: int) -> bool:
        async with self.module.app.db.get_session() as session:
            res = await session.execute(
                sqla_delete(UserBranchModel).where(UserBranchModel.id == int(assignment_id))
            )
            await session.commit()
            return (res.rowcount or 0) > 0
