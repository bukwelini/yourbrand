import unittest

from pydantic import ValidationError

from tests.db_config import TEST_DATABASE_URL  # noqa: F401
from app.schemas.business import (
    BusinessContactCreate,
    BusinessImageUpdate,
    BusinessServiceUpdate,
)
from app.schemas.user import UserUpdate


class SchemaValidationTests(unittest.TestCase):
    def test_contact_requires_a_contact_method(self) -> None:
        with self.assertRaises(ValidationError):
            BusinessContactCreate()
        self.assertEqual(BusinessContactCreate(phone="555-0100").phone, "555-0100")

    def test_update_schemas_reject_empty_or_null_required_changes(self) -> None:
        with self.assertRaises(ValidationError):
            UserUpdate()
        with self.assertRaises(ValidationError):
            BusinessServiceUpdate(name=None)
        with self.assertRaises(ValidationError):
            BusinessImageUpdate(image_url=None)


if __name__ == "__main__":
    unittest.main()
