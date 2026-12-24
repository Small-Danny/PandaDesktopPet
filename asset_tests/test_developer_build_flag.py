"""Pure non-GUI tests for the sidecar ``developer_build.flag`` switch and release guard.

Run:  python -B -X utf8 -m unittest tests.test_developer_build_flag -v
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.i18n import t  # noqa: E402
from app.paths import (  # noqa: E402
    DEVELOPER_BUILD_FLAG,
    developer_build_flag_path,
    is_developer_mode,
)
from app.pink_context_menu import build_pet_context_menu_items  # noqa: E402
from tests.test_pink_context_menu import _DummyPet  # noqa: E402
from tools.build_provenance import verify_and_record  # noqa: E402


class DeveloperBuildFlagTest(unittest.TestCase):
    def _frozen_env(self, exe_dir: Path, env_overrides: dict[str, str] | None = None):
        fake_exe = str(exe_dir / "PandaDesktopPet.exe")
        env = dict(os.environ)
        env.pop("PANDA_DEV", None)
        if env_overrides:
            env.update(env_overrides)
        return (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(sys, "frozen", True, create=True),
            mock.patch.object(sys, "executable", fake_exe),
        )

    def test_frozen_with_flag_enables_developer_mode_and_exposes_dev_menu(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            exe_dir = Path(td)
            flag = exe_dir / DEVELOPER_BUILD_FLAG
            flag.write_text("internal test build\n", encoding="utf-8")
            p_env, p_frozen, p_exe = self._frozen_env(exe_dir)
            with p_env, p_frozen, p_exe:
                self.assertEqual(developer_build_flag_path(), flag)
                self.assertTrue(is_developer_mode({}))
                pet = _DummyPet(char_key="hayoung")
                pet.developer_mode = None
                pet.settings = {}
                items = build_pet_context_menu_items(pet)
                tools = next(item for item in items if item.tag_id == "row_settings_tools")
                dev_rows = [item for item in tools.submenu if item.tag_id == "row_dev"]
                self.assertEqual(len(dev_rows), 1)
                self.assertEqual(dev_rows[0].submenu[0].label, t("debug_panel", "zh_TW"))

    def test_frozen_without_flag_or_env_hides_developer_mode_and_dev_menu(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            exe_dir = Path(td)
            p_env, p_frozen, p_exe = self._frozen_env(exe_dir)
            with p_env, p_frozen, p_exe:
                self.assertFalse(developer_build_flag_path().exists())
                self.assertFalse(is_developer_mode({}))
                pet = _DummyPet(char_key="hayoung")
                pet.developer_mode = None
                pet.settings = {}
                items = build_pet_context_menu_items(pet)
                tools = next(item for item in items if item.tag_id == "row_settings_tools")
                self.assertNotIn("row_dev", {item.tag_id for item in items})
                self.assertNotIn("row_dev", {item.tag_id for item in tools.submenu})

    def test_panda_dev_0_overrides_flag(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            exe_dir = Path(td)
            (exe_dir / DEVELOPER_BUILD_FLAG).write_text("1", encoding="utf-8")
            p_env, p_frozen, p_exe = self._frozen_env(exe_dir, {"PANDA_DEV": "0"})
            with p_env, p_frozen, p_exe:
                self.assertFalse(is_developer_mode({}))
                self.assertFalse(is_developer_mode({"developer_mode": True}))

    def test_panda_dev_1_works_without_flag(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            exe_dir = Path(td)
            p_env, p_frozen, p_exe = self._frozen_env(exe_dir, {"PANDA_DEV": "1"})
            with p_env, p_frozen, p_exe:
                self.assertFalse(developer_build_flag_path().exists())
                self.assertTrue(is_developer_mode({}))

    def test_settings_developer_mode_fallback_when_no_flag(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            exe_dir = Path(td)
            p_env, p_frozen, p_exe = self._frozen_env(exe_dir)
            with p_env, p_frozen, p_exe:
                self.assertTrue(is_developer_mode({"developer_mode": True}))
                self.assertFalse(is_developer_mode({"developer_mode": False}))

    def test_build_provenance_rejects_developer_build_flag_in_release_mode(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            (folder / DEVELOPER_BUILD_FLAG).write_text("test-only\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, DEVELOPER_BUILD_FLAG):
                verify_and_record(ROOT, folder)


if __name__ == "__main__":
    unittest.main()
