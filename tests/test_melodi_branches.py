import json
import os
import unittest
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.module.module_manager import ModuleManager
from modules.melodi_branches.config import BranchTables, MODULE_NAME, PREFIX_TABLE
from modules.melodi_branches.models import BranchCategoryModel, BranchModel, UserBranchModel
from modules.melodi_branches.module import BranchesModule
from modules.melodi_branches.services import BranchService, BranchValidationError, BranchVetoError


class _InMemoryDB:
    def __init__(self) -> None:
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def create_tables(self) -> None:
        tables = [BranchCategoryModel.__table__, BranchModel.__table__, UserBranchModel.__table__]
        async with self.engine.begin() as conn:
            await conn.run_sync(lambda sc: BranchModel.metadata.create_all(sc, tables=tables))

    @asynccontextmanager
    async def get_session(self):
        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        await self.engine.dispose()


class TestMelodiBranchesModule(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = _InMemoryDB()
        await self.db.create_tables()
        self.filters: dict[str, list] = {}
        self.events: list[tuple[str, dict]] = []

        self.app = MagicMock()
        self.app.db = self.db
        self.app.server = MagicMock()
        self.app.server.app = MagicMock()
        self.app.server.app.debug = False
        self.app.event_bus = None

        self.mod = BranchesModule()
        self.mod.app = self.app
        self.mod.dirname = MODULE_NAME
        self.mod.t = lambda key, default=None, context=None: default or key

        async def _exec_filter(hook_name, payload=None):
            current = payload
            for fn in self.filters.get(hook_name, []):
                current = await fn(current)
            return current

        async def _notify_event(event_name, data=None):
            self.events.append((event_name, data))

        self.mod.execute_filter = _exec_filter
        self.mod.notify_event_listener = _notify_event
        self.service = BranchService(self.mod)
        self.mod.branch_service = self.service

    async def asyncTearDown(self):
        await self.db.close()

    def test_01_standalone_manifest_prefix_and_no_inter_module_fks(self):
        mm = ModuleManager.__new__(ModuleManager)
        self.assertTrue(mm.is_valid_module_name("melodi_branches"))
        self.assertIn("melodi_branches", PREFIX_TABLE)
        self.assertTrue(BranchTables.BRANCHES.startswith(PREFIX_TABLE))

        with open("modules/melodi_branches/infos.json", encoding="utf-8") as fh:
            info = json.load(fh)
        self.assertEqual(info["depends"], ["base"])

        own_tables = {BranchTables.CATEGORIES, BranchTables.BRANCHES, BranchTables.USER_BRANCHES}
        for model in (BranchCategoryModel, BranchModel, UserBranchModel):
            for fk in model.__table__.foreign_keys:
                self.assertIn(fk.column.table.name, own_tables)

    async def test_02_module_load_rbac_nav_and_optional_integrations(self):
        mod = BranchesModule()
        mod.app = self.app
        mod.api_router = MagicMock()
        mod.api_admin_router = MagicMock()
        mod.admin_router = MagicMock()
        mod.add_action = MagicMock()
        mod.register_navigation = MagicMock()
        mod.integration_with_module = AsyncMock()

        await mod.load()

        # 3 intégrations optionnelles (base, melodi_geo, melodi_currency)
        self.assertEqual(mod.integration_with_module.await_count, 3)
        nav_kwargs = mod.register_navigation.call_args.kwargs
        self.assertEqual(nav_kwargs["required_permission"], "melodi_branches.branches:read")
        for child in nav_kwargs["children"]:
            self.assertEqual(child["required_permission"], "melodi_branches.branches:read")

        for lang in ("fr", "en"):
            self.assertTrue(os.path.exists(f"modules/melodi_branches/langs/{lang}/messages.json"))

    async def test_03_crud_assignments_and_source_traceability(self):
        await self.service.seed_defaults()

        # Création d'une antenne par un module métier (traçabilité source_module)
        chapter = await self.service.save_branch(
            {
                "code": "ASSO_DLA",
                "name": "Antenne Douala",
                "country_code": "CMR",
                "currency_code": "XAF",
                "source_module": "byt3lab_asso",
                "source_entity_type": "chapter",
                "source_entity_id": "chap_dla",
                "source_reference": "ANT-DLA-01",
            }
        )
        self.assertEqual(chapter["source_module"], "byt3lab_asso")
        by_asso = await self.service.list_branches(source_module="byt3lab_asso")
        self.assertEqual(by_asso["total"], 1)

        # Rattachement utilisateur
        asg = await self.service.assign_user(
            {"user_id": "usr_42", "branch_id": chapter["id"], "role_label": "Trésorier", "is_default": True}
        )
        self.assertEqual(asg["user_id"], "usr_42")
        self.assertTrue(asg["is_default"])

        # Résolution batch anti-N+1
        resolved = await self.service.resolve_batch([chapter["id"]])
        self.assertIn(chapter["id"], resolved)

        with self.assertRaises(BranchValidationError):
            await self.service.save_branch({"id": chapter["id"], "code": "ASSO_DLA", "name": "Antenne Douala", "parent_branch_id": chapter["id"]})

    async def test_04_before_delete_virtual_fk_veto(self):
        br = await self.service.save_branch({"code": "AG_01", "name": "Agence 01"})

        async def veto_branch(payload):
            if payload["entity_id"] == br["id"]:
                payload["allowed"] = False
                payload["reason"] = "Agence utilisée par melodi_invoicing"
            return payload

        self.filters["branch.before_delete"] = [veto_branch]
        with self.assertRaises(BranchVetoError):
            await self.service.delete_branch(br["id"])

        self.filters.clear()
        deleted = await self.service.delete_branch(br["id"])
        self.assertTrue(deleted["deleted"])


if __name__ == "__main__":
    unittest.main()
