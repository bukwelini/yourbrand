import unittest

from pydantic import ValidationError

from tests.db_config import TEST_DATABASE_URL  # noqa: F401
from app.core.config import Settings


class ProductionSettingsTests(unittest.TestCase):
    def test_production_rejects_placeholder_secret(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(
                app_env="production",
                secret_key="replace-with-a-long-random-secret",
                frontend_origin="https://yourbrand.example.com",
            )

    def test_production_requires_https_frontend_origin(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(
                app_env="production",
                secret_key="a-unique-production-secret-with-enough-length",
                frontend_origin="http://localhost:8080",
            )

    def test_production_accepts_configured_secret_and_https_origin(self) -> None:
        settings = Settings(
            app_env="production",
            secret_key="a-unique-production-secret-with-enough-length",
            frontend_origin="https://yourbrand.example.com",
        )

        self.assertEqual(settings.app_env, "production")


if __name__ == "__main__":
    unittest.main()
