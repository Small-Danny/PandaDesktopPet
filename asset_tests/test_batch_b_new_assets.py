"""Verification tests for Batch B new approved sprite assets (Chorong cameo wave & Hayoung mini snowman)."""
from __future__ import annotations

import unittest
from pathlib import Path

from PIL import Image

from app.action_frames import XMAS_HEAD_WIDTHS, XMAS_POSE_PREFIX, load_exact_action, xmas_poses
from app.engine.assets import AssetRegistry
from app.paths import resource_dir
from app.sprites import SpriteLibrary
from app.visual_calibration import FACE_WIDTHS

ROOT = Path(__file__).resolve().parent.parent


class TestBatchBNewAssets(unittest.TestCase):
    def test_chorong_cameo_greet_wave_frames_and_registry(self) -> None:
        frames = [
            ROOT / "work" / "characters" / "chorong" / "stage2_20261108" / "cameo_greet_wave" / f"frame_0{i}.png"
            for i in range(1, 5)
        ]
        for idx, p in enumerate(frames, 1):
            self.assertTrue(p.is_file(), f"missing {p}")
            with Image.open(p) as im:
                self.assertEqual(im.mode, "RGBA")
                self.assertEqual(im.size, (384, 384))
                bb = im.getbbox()
                self.assertIsNotNone(bb)
                self.assertEqual(im.getpixel((0, 0))[3], 0)
                self.assertEqual(im.getpixel((383, 0))[3], 0)
                expected_bottom = 366 if idx == 3 else 372
                self.assertEqual(bb[3], expected_bottom)

        reg = AssetRegistry(ROOT / "work" / "asset_registry.json", ROOT)
        spec = reg.resolve("chorong", "cameo_greet_wave")
        self.assertIsNotNone(spec)
        self.assertEqual(spec.action, "cameo_greet_wave")
        self.assertTrue(spec.runtime_ok)
        self.assertEqual(len(spec.frames), 4)

    def test_hayoung_xmas_mini_snowman_still_anim_and_registry(self) -> None:
        still = ROOT / "work" / "characters" / "shared" / "xmas_special_v6" / "hayoung_xmas_mini_snowman.png"
        self.assertTrue(still.is_file())
        with Image.open(still) as im:
            self.assertEqual(im.mode, "RGBA")
            bb = im.getbbox()
            self.assertIsNotNone(bb)
            self.assertEqual(im.getpixel((0, 0))[3], 0)
            cx, cy = im.width // 2, int(im.height * 0.72)
            self.assertEqual(im.getpixel((cx, cy))[3], 255)

        anim_frames = [
            ROOT
            / "work"
            / "characters"
            / "shared"
            / "xmas_special_v6"
            / "anim_20261220"
            / "hayoung_xmas_mini_snowman"
            / f"frame_0{i}.png"
            for i in range(1, 5)
        ]
        for p in anim_frames:
            self.assertTrue(p.is_file(), f"missing {p}")
            with Image.open(p) as im:
                self.assertEqual(im.mode, "RGBA")
                self.assertEqual(im.size, (384, 384))
                bb = im.getbbox()
                self.assertIsNotNone(bb)
                self.assertEqual(bb[3], 375)
                self.assertEqual(im.getpixel((0, 0))[3], 0)

        reg = AssetRegistry(ROOT / "work" / "asset_registry.json", ROOT)
        spec = reg.resolve("shared", "xmas_special_v6/hayoung_xmas_mini_snowman")
        self.assertIsNotNone(spec)
        self.assertTrue(spec.runtime_ok)
        self.assertEqual(len(spec.frames), 4)

        lib = SpriteLibrary(resource_dir(), display_px=120)
        poses = xmas_poses(lib, "hayoung")
        self.assertIn("xmas_special_v6/hayoung_xmas_mini_snowman", poses)
        self.assertIn("xmas_special_v6/hayoung_xmas_rockinghorse_snowglobe", poses)
        self.assertEqual(len(poses), 2)

    def test_cutout_contact_sheet_exists(self) -> None:
        sheet = ROOT / "work" / "evidence" / "art_preview_20261222" / "cutout_contact_sheet.png"
        self.assertTrue(sheet.is_file())
        with Image.open(sheet) as im:
            self.assertGreaterEqual(im.width, 1000)
            self.assertGreaterEqual(im.height, 800)

    def test_all_runtime_ok_xmas_poses_have_head_width_and_reasonable_scale(self) -> None:
        lib = SpriteLibrary(resource_dir(), display_px=192)
        self.assertIn("chorong.cameo_greet_wave", FACE_WIDTHS)
        found = 0
        for item in lib.registry.data["assets"].values():
            if not isinstance(item, dict) or item.get("runtime_ok") is not True:
                continue
            action = item.get("action")
            if not isinstance(action, str) or not action.startswith(XMAS_POSE_PREFIX):
                continue
            name = action.removeprefix(XMAS_POSE_PREFIX)
            self.assertIn(name, XMAS_HEAD_WIDTHS, f"missing XMAS_HEAD_WIDTHS for {name}")
            member = name.split("_", 1)[0]
            loaded = load_exact_action(lib, member, action)
            self.assertIsNotNone(loaded, f"failed to load {action}")
            bb = loaded.frames[0].getbbox()
            self.assertIsNotNone(bb)
            cw, ch = bb[2] - bb[0], bb[3] - bb[1]
            self.assertTrue(120 <= ch <= 320, f"{action} rendered height {ch} out of expected range")
            self.assertTrue(100 <= cw <= 340, f"{action} rendered width {cw} out of expected range")
            found += 1
        self.assertGreaterEqual(found, 10)


if __name__ == "__main__":
    unittest.main()
