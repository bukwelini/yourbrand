import unittest

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.db_config import TEST_DATABASE_URL
import app.models
from app.db.base import Base
from app.models import (
    AnalyticsEvent,
    Business,
    BusinessContact,
    BusinessImage,
    BusinessService,
    Category,
    Product,
    User,
)


class DatabaseModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(TEST_DATABASE_URL)

        @event.listens_for(cls.engine, "connect")
        def enable_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(cls.engine)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.engine.dispose()

    def setUp(self) -> None:
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

    def tearDown(self) -> None:
        self.session.close()

    def test_metadata_contains_all_application_tables(self) -> None:
        expected = {
            "users",
            "businesses",
            "categories",
            "business_services",
            "business_contacts",
            "business_images",
            "analytics_events",
            "business_categories",
            "products",
        }
        self.assertEqual(set(inspect(self.engine).get_table_names()), expected)
        self.assertEqual(set(Base.metadata.tables), expected)

    def test_unique_email_and_category_name_constraints(self) -> None:
        self.session.add_all(
            [
                User(full_name="First Customer", email="same@example.com", password_hash="hash"),
                User(full_name="Second Customer", email="same@example.com", password_hash="hash"),
            ]
        )
        with self.assertRaises(IntegrityError):
            self.session.commit()
        self.session.rollback()

        self.session.add_all([Category(name="Food"), Category(name="Food")])
        with self.assertRaises(IntegrityError):
            self.session.commit()

    def test_user_role_is_limited_to_supported_values(self) -> None:
        self.session.add(
            User(
                full_name="Invalid Role",
                email="invalid@example.com",
                password_hash="hash",
                role="moderator",
            )
        )
        with self.assertRaises(IntegrityError):
            self.session.commit()

    def test_business_relationships_and_dependent_cascades(self) -> None:
        owner = User(
            full_name="Business Owner",
            email="owner@example.com",
            password_hash="hashed-password",
            role="business_owner",
        )
        category = Category(name="Food")
        business = Business(
            name="Sample Cafe",
            owner=owner,
            category=category,
            services=[BusinessService(name="Coffee")],
            contacts=[BusinessContact(phone="555-0100")],
            images=[BusinessImage(image_url="https://example.com/cafe.jpg")],
            analytics_events=[AnalyticsEvent(event_type="profile_view")],
        )
        self.session.add(business)
        self.session.commit()

        self.assertEqual(owner.businesses, [business])
        self.assertEqual(category.businesses, [business])
        self.assertEqual(business.services[0].name, "Coffee")
        self.assertEqual(business.contacts[0].phone, "555-0100")
        self.assertEqual(business.images[0].image_url, "https://example.com/cafe.jpg")

        self.session.delete(business)
        self.session.commit()
        for model in (
            BusinessService,
            BusinessContact,
            BusinessImage,
            AnalyticsEvent,
            Product,
        ):
            self.assertEqual(self.session.query(model).count(), 0)

    def test_owner_cannot_be_deleted_while_business_exists(self) -> None:
        owner = User(
            full_name="Business Owner",
            email="owner@example.com",
            password_hash="hashed-password",
            role="business_owner",
        )
        category = Category(name="Food")
        self.session.add(Business(name="Sample Cafe", owner=owner, category=category))
        self.session.commit()

        self.session.delete(owner)
        with self.assertRaises(IntegrityError):
            self.session.commit()


if __name__ == "__main__":
    unittest.main()
