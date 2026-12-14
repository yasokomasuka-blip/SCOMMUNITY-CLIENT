"""launcher ve rules modülleri için hızlı birim testleri."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from scommunity_client.auth import MinecraftProfile, offline_profile  # noqa: E402
from scommunity_client.i18n import t  # noqa: E402
from scommunity_client.config import Paths, Settings  # noqa: E402
from scommunity_client.launcher import build_command, redact, substitute  # noqa: E402
from scommunity_client.rules import matches  # noqa: E402


class RuleTests(unittest.TestCase):
    def test_no_rules_allows(self):
        self.assertTrue(matches(None))
        self.assertTrue(matches([]))

    def test_disallow_wins(self):
        rules = [
            {"action": "allow"},
            {"action": "disallow", "os": {"name": "windows"}},
        ]
        # Bu test, çalışılan işletim sistemine göre sonuç verir.
        from scommunity_client.rules import OS_NAME

        self.assertEqual(matches(rules), OS_NAME != "windows")

    def test_feature_requirement_not_met(self):
        rules = [{"action": "allow", "features": {"is_demo_user": True}}]
        self.assertFalse(matches(rules))


class ArgTests(unittest.TestCase):
    def test_substitute(self):
        self.assertEqual(
            substitute("--username ${auth_player_name}", {"auth_player_name": "Steve"}),
            "--username Steve",
        )
        self.assertEqual(substitute("--x ${missing}", {}), "--x ${missing}")

    def test_build_command(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temp:
            paths = Paths(Path(temp))
            paths.ensure()
            version_id = "1.21.4"
            paths.version_dir(version_id).mkdir(parents=True, exist_ok=True)
            paths.version_jar(version_id).write_bytes(b"jar")
            library = paths.libraries_dir / "org/example/lib/1.0/lib-1.0.jar"
            library.parent.mkdir(parents=True, exist_ok=True)
            library.write_bytes(b"lib")

            version_meta = {
                "id": version_id,
                "type": "release",
                "mainClass": "net.minecraft.client.main.Main",
                "assetIndex": {"id": "17"},
                "javaVersion": {"majorVersion": 8},
                "libraries": [
                    {
                        "downloads": {
                            "artifact": {"path": "org/example/lib/1.0/lib-1.0.jar"}
                        }
                    }
                ],
                "arguments": {
                    "jvm": ["-Dtest=${version_name}"],
                    "game": [
                        "--username",
                        "${auth_player_name}",
                        "--version",
                        "${version_name}",
                        "--accessToken",
                        "${auth_access_token}",
                    ],
                },
            }
            profile = MinecraftProfile("Steve", "00000000-0000-0000-0000-000000000001", "secret-token")
            command = build_command(version_meta, profile, paths, Settings())

            self.assertIn("-Dtest=1.21.4", command)
            self.assertIn("net.minecraft.client.main.Main", command)
            self.assertIn("Steve", command)
            self.assertIn("secret-token", command)
            self.assertTrue(any(str(library) in arg for arg in command))
            self.assertTrue(any(str(paths.version_jar(version_id)) in arg for arg in command))
            self.assertEqual(
                redact(command, "secret-token").count("***"),
                command.count("secret-token"),
            )


class OfflineAndI18nTests(unittest.TestCase):
    def test_offline_profile_is_deterministic(self):
        first = offline_profile("Steve")
        second = offline_profile("Steve")
        self.assertEqual(first.uuid, second.uuid)
        self.assertEqual(first.access_token, "")
        self.assertTrue(first.offline)

    def test_translation_fallback(self):
        self.assertEqual(t("nav.versions", "tr"), "Sürümler")
        self.assertEqual(t("nav.versions", "en"), "Versions")
        self.assertEqual(t("bilinmeyen.anahtar", "en"), "bilinmeyen.anahtar")


if __name__ == "__main__":
    unittest.main()
