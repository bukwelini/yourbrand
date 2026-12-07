import base64
import hashlib
import unittest

from tests.db_config import TEST_DATABASE_URL  # noqa: F401
from app.core.security import hash_password, verify_password


class PasswordSecurityTests(unittest.TestCase):
    def test_bcrypt_hash_verifies_only_the_matching_password(self) -> None:
        password_hash = hash_password("sample-password-123")

        self.assertTrue(password_hash.startswith("$2b$"))
        self.assertTrue(verify_password("sample-password-123", password_hash))
        self.assertFalse(verify_password("wrong-password", password_hash))

    def test_bcrypt_password_limit_is_measured_in_utf8_bytes(self) -> None:
        with self.assertRaises(ValueError):
            hash_password("é" * 37)

    def test_existing_pbkdf2_hashes_remain_verifiable(self) -> None:
        password = "legacy-password-123"
        salt = b"legacy-salt-value"
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
        password_hash = "pbkdf2_sha256$600000${}${}".format(
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )

        self.assertTrue(verify_password(password, password_hash))
        self.assertFalse(verify_password("incorrect-password", password_hash))


if __name__ == "__main__":
    unittest.main()
