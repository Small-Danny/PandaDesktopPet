"""The user-approved pet animations play in full, steadily and at the member's normal size."""
from pathlib import Path
import unittest

from app.action_frames import load_exact_action
from app.daily_actions import NATURAL_ANIMATIONS, NATURAL_POSES, SCENE_ACTIONS
from app.i18n import get_action_label
from app.main import SPECIAL_ACTIONS
from app.sprites import SpriteLibrary
from app.visual_calibration import FACE_WIDTHS, action_scale

PETS = {
    "chorong": ("daily_cat_cuddle", "daily_two_cats_cuddle"), "bomi": ("daily_dog_cuddle",),
    "eunji": ("daily_dog_cuddle",), "namjoo": ("daily_dog_cuddle",), "hayoung": ("daily_pets_selfie",),
}


class PetAnimationTest(unittest.TestCase):
    def test_each_pet_animation_is_playable_slow_and_reachable(self):
        library = SpriteLibrary(Path(__file__).resolve().parents[1])
        for member, actions in PETS.items():
            for action in actions:
                with self.subTest(member=member, action=action):
                    loaded = load_exact_action(library, member, action)
                    self.assertIsNotNone(loaded)
                    self.assertEqual(len({f.tobytes() for f in loaded.frames}), 4)
                    self.assertTrue(400 <= loaded.frame_ms <= 500 and loaded.loop)
                    self.assertEqual(len({f.getchannel("A").getbbox()[3] for f in loaded.frames}), 1)
                    self.assertIn(action, NATURAL_ANIMATIONS[member])
                    self.assertIn(action, SPECIAL_ACTIONS)
                    labels = {get_action_label(action, lang, member) for lang in ("zh_TW", "ko", "en")}
                    self.assertEqual(len(labels), 3)

    def test_head_size_matches_idle(self):
        for member, actions in PETS.items():
            for action in actions:
                self.assertIn(f"{member}.{action}", FACE_WIDTHS)
                self.assertAlmostEqual(action_scale(member, action) / action_scale(member, "idle"), 1, delta=0.02)

    def test_two_cat_still_is_replaced(self):
        still = "lifestyle_v6_1/chorong_couch_cuddle"
        self.assertNotIn(still, NATURAL_POSES["chorong"])
        self.assertFalse(any(still in pool.get("chorong", ()) for pool in SCENE_ACTIONS.values()))


if __name__ == "__main__":
    unittest.main()
