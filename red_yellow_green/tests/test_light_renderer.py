import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from light_renderer import render_light, render_frame, generate_all


class TestLightRenderer(unittest.TestCase):
    def test_render_light_on_returns_rgba_image_of_correct_size(self):
        img = render_light(color="green", on=True, size=36)
        self.assertEqual(img.mode, "RGBA")
        self.assertEqual(img.size, (int(36 * 1.6), int(36 * 1.6)))

    def test_render_light_off_returns_rgba_image(self):
        img = render_light(color="red", on=False, size=36)
        self.assertEqual(img.mode, "RGBA")

    def test_render_frame_returns_rounded_rect(self):
        img = render_frame(width=64, height=168)
        self.assertEqual(img.size, (64, 168))
        self.assertEqual(img.getpixel((0, 0))[3], 0)

    def test_generate_all_creates_seven_pngs(self):
        out_dir = Path(__file__).parent / "_tmp_assets"
        out_dir.mkdir(exist_ok=True)
        try:
            generate_all(str(out_dir))
            expected = {
                "light_red_on.png", "light_red_off.png",
                "light_yellow_on.png", "light_yellow_off.png",
                "light_green_on.png", "light_green_off.png",
                "frame.png",
            }
            actual = {f.name for f in out_dir.iterdir()}
            self.assertEqual(expected, actual)
        finally:
            for f in out_dir.iterdir():
                f.unlink()
            out_dir.rmdir()


if __name__ == "__main__":
    unittest.main()
