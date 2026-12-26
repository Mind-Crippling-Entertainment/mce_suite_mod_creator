"""Unit tests for MCE: The Suite Mod Creator core generator & packager."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import mce_mod_core as core


class TestMceModCore(unittest.TestCase):
    def test_generate_and_export_full_mod_pack(self) -> None:
        proj = core.ModProject(
            meta=core.ModProjectMeta(
                author="SkylinePyro",
                mod_name="NeonShowPack",
                version="2026.12.26.0",
                description="Test firework & DMX pack",
            ),
            fireworks=[
                core.FireworkSpec(
                    slug="4in_neon_peony",
                    firework_name='4" Neon Peony',
                    maker="SkylinePyro",
                    burst_height_m=110.0,
                    effects=[
                        core.FireworkEffectSpec(effect_name="Neon Core", primary_color_hex="#00ffcc"),
                        core.FireworkEffectSpec(effect_name="Crackle Ring", effect_shape=8, start_delay=0.3),
                    ],
                )
            ],
            dmx_fixtures=[
                core.DmxFixtureSpec(
                    slug="sky_spot_500",
                    fixture_name="Sky Spot 500",
                    channel_footprint=16,
                    has_gobo=True,
                )
            ],
        )

        issues = core.validate_project(proj)
        self.assertEqual(issues, [])
        self.assertEqual(proj.meta.mod_id, "SkylinePyro-NeonShowPack")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            unpacked, zip_path = core.export_mod_package(proj, out_dir, create_zip=True)

            self.assertTrue((unpacked / "manifest.json").exists())
            self.assertTrue((unpacked / "mod_main.gd").exists())
            fw_tres = (unpacked / "fireworks" / "4in_neon_peony.tres").read_text(encoding="utf-8")
            dmx_tres = (unpacked / "dmx" / "sky_spot_500.tres").read_text(encoding="utf-8")

            self.assertIn('script_class="BaseFirework"', fw_tres)
            self.assertIn('firework_id = "SkylinePyro-NeonShowPack:4in_neon_peony"', fw_tres)
            self.assertIn('SubResource("Effect_2")', fw_tres)

            self.assertIn('script_class="BaseDmxFixture"', dmx_tres)
            self.assertIn('fixture_id = "SkylinePyro-NeonShowPack:sky_spot_500"', dmx_tres)
            self.assertIn("channel_footprint = 16", dmx_tres)

            manifest = json.loads((unpacked / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["namespace"], "SkylinePyro")
            self.assertEqual(manifest["name"], "NeonShowPack")

            self.assertIsNotNone(zip_path)
            assert zip_path is not None
            self.assertTrue(zip_path.exists())
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("mods-unpacked/SkylinePyro-NeonShowPack/manifest.json", names)
                self.assertIn("mods-unpacked/SkylinePyro-NeonShowPack/fireworks/4in_neon_peony.tres", names)
                self.assertIn("mods-unpacked/SkylinePyro-NeonShowPack/dmx/sky_spot_500.tres", names)


if __name__ == "__main__":
    unittest.main()
