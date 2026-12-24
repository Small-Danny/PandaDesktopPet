"""Stills redrawn as animations keep their names, play slowly and have real labels."""
import copy
import json
from pathlib import Path
import unittest

from app.action_frames import load_exact_action
from app.i18n import POSE_LABELS, get_action_label
from app.sprite_polish import fringe_ratio
from app.sprites import SpriteLibrary
from app.visual_calibration import FACE_WIDTHS, POSE_ANIMATIONS
from PIL import Image
from tools.asset_catalog import build_catalog

ROOT = Path(__file__).resolve().parents[1]


class PoseAnimationTest(unittest.TestCase):
    def test_redrawn_poses_play_under_their_old_names(self):
        library = SpriteLibrary(ROOT)
        for key in POSE_ANIMATIONS:
            with self.subTest(key=key):
                member, action = key.split(".", 1)
                loaded = load_exact_action(library, member, action)
                self.assertIsNotNone(loaded)
                self.assertEqual(len({f.tobytes() for f in loaded.frames}), 4)
                self.assertTrue(400 <= loaded.frame_ms <= 500 and loaded.loop)
                self.assertEqual(len({f.getchannel("A").getbbox()[3] for f in loaded.frames}), 1)
                self.assertEqual(FACE_WIDTHS[key], FACE_WIDTHS[f"{member}.idle"])
                for path in library.registry.resolve(member, action).frames:
                    with Image.open(ROOT / path) as image:
                        self.assertLessEqual(fringe_ratio(image.convert("RGBA")), 0.25, path)

    def test_every_pose_has_its_own_member_label(self):
        self.assertLessEqual(set(POSE_ANIMATIONS), set(POSE_LABELS))
        for key, labels in POSE_LABELS.items():
            member, action = key.split(".", 1)
            self.assertTrue(all(labels), key)
            self.assertEqual(tuple(get_action_label(action, lang, member) for lang in ("zh_TW", "ko", "en")), labels)
        self.assertNotEqual(get_action_label("walk_v2_03", "zh_TW", "bomi"),
                            get_action_label("walk_v2_03", "zh_TW", "hayoung"))

    def test_a_still_is_replaced_only_when_declared(self):
        policy = json.loads((ROOT / "work/asset_review_policy.json").read_text(encoding="utf-8"))
        broken = copy.deepcopy(policy)
        del broken["animations"][POSE_ANIMATIONS[0]]["replaces_still"]
        with self.assertRaisesRegex(ValueError, "invalid animation declaration"):
            build_catalog(ROOT / "work/characters", broken)


if __name__ == "__main__":
    unittest.main()
