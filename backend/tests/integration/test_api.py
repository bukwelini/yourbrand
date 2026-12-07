import base64
import hashlib
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from tests.db_config import TEST_DATABASE_URL
from app.core.dependencies import get_db
from app.core.security import hash_password
from app.db.base import Base
from app.main import app
from app.models import (
    Business,
    BusinessContact,
    BusinessImage,
    BusinessService,
    Category,
    Product,
    User,
)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(cls.engine, "connect")
        def enable_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        cls.session_factory = sessionmaker(bind=cls.engine, class_=Session)
        Base.metadata.create_all(cls.engine)

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.pop(get_db, None)
        cls.engine.dispose()

    def setUp(self) -> None:
        with self.engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()
            Base.metadata.drop_all(connection)
            connection.commit()
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()
        Base.metadata.create_all(self.engine)
        with self.session_factory() as session:
            session.add(Category(name="Food"))
            session.commit()

        def override_get_db():
            with self.session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.pop(get_db, None)

    def test_development_cors_allows_vite_origins(self) -> None:
        for origin in (
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ):
            with self.subTest(origin=origin):
                response = self.client.options(
                    "/api/v1/categories",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": "GET",
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.headers.get("access-control-allow-origin"),
                    origin,
                )

    def test_auth_business_and_health_endpoints(self) -> None:
        self.assertEqual(self.client.get("/docs").status_code, 200)
        openapi = self.client.get("/openapi.json").json()
        self.assertIn("/api/v1/auth/register/customer", openapi["paths"])
        self.assertIn("/api/v1/auth/register/business-owner", openapi["paths"])
        self.assertIn("/api/v1/businesses", openapi["paths"])

        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), {"status": "ok", "database": "ok"})

        registration = self.client.post(
            "/api/v1/auth/register/business-owner",
            json={
                "full_name": "A. Business Owner",
                "email": "owner@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(registration.status_code, 201)
        auth = registration.json()
        self.assertEqual(auth["user"]["email"], "owner@example.com")
        self.assertEqual(auth["user"]["role"], "business_owner")
        self.assertGreater(auth["expires_in"], 0)
        self.assertNotIn("password_hash", auth["user"])
        duplicate = self.client.post(
            "/api/v1/auth/register/business-owner",
            json={
                "full_name": "Duplicate Customer",
                "email": "owner@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["error"]["code"], "http_error")
        self.assertEqual(
            self.client.post(
                "/api/v1/auth/login",
                json={
                    "email": "owner@example.com",
                    "password": "valid-password-123",
                },
            ).status_code,
            200,
        )
        wrong_password = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "owner@example.com",
                "password": "incorrect-password",
            },
        )
        self.assertEqual(wrong_password.status_code, 401)

        headers = {"Authorization": f"Bearer {auth['access_token']}"}
        profile = self.client.get("/api/v1/users/me", headers=headers)
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()["full_name"], "A. Business Owner")
        updated_profile = self.client.patch(
            "/api/v1/users/me",
            headers=headers,
            json={"full_name": "Updated Owner"},
        )
        self.assertEqual(updated_profile.status_code, 200)
        self.assertEqual(updated_profile.json()["full_name"], "Updated Owner")

        create_business = self.client.post(
            "/api/v1/businesses",
            headers=headers,
            json={
                "category_id": 1,
                "name": "Sample Cafe",
                "services": [{"name": "Coffee"}],
                "contacts": [{"phone": "555-0100"}],
                "images": [{"image_url": "https://example.com/cafe.jpg"}],
            },
        )
        self.assertEqual(create_business.status_code, 201, create_business.text)
        business = create_business.json()
        self.assertEqual(business["owner_id"], auth["user"]["id"])
        self.assertEqual(business["services"][0]["name"], "Coffee")
        self.assertEqual(business["contacts"][0]["phone"], "555-0100")

        hidden_pending_business = self.client.get(
            f"/api/v1/businesses/{business['id']}"
        )
        self.assertEqual(hidden_pending_business.status_code, 404)
        self.assertEqual(self.client.get("/api/v1/categories").status_code, 200)

        updated_business = self.client.patch(
            f"/api/v1/businesses/{business['id']}",
            headers=headers,
            json={"name": "Sample Coffee House"},
        )
        self.assertEqual(updated_business.status_code, 200)
        self.assertEqual(updated_business.json()["name"], "Sample Coffee House")

        other_user = self.client.post(
            "/api/v1/auth/register/customer",
            json={
                "full_name": "Other User",
                "email": "other@example.com",
                "password": "valid-password-456",
            },
        )
        other_headers = {
            "Authorization": f"Bearer {other_user.json()['access_token']}"
        }
        forbidden_update = self.client.patch(
            f"/api/v1/businesses/{business['id']}",
            headers=other_headers,
            json={"name": "Not Yours"},
        )
        self.assertEqual(forbidden_update.status_code, 403)

    def test_protected_business_write_and_standard_validation_error(self) -> None:
        unauthorized = self.client.post(
            "/api/v1/businesses",
            json={"category_id": 1, "name": "Private Cafe"},
        )
        self.assertEqual(unauthorized.status_code, 401)
        self.assertEqual(unauthorized.json()["error"]["code"], "http_error")

        invalid = self.client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Invalid Email",
                "email": "not-an-email",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(invalid.json()["error"]["code"], "validation_error")
        self.assertTrue(invalid.json()["error"]["details"])

    def test_role_registrations_and_admin_category_access(self) -> None:
        customer_registration = self.client.post(
            "/api/v1/auth/register/customer",
            json={
                "full_name": "A Customer",
                "email": "customer@example.com",
                "password": "valid-password-123",
                "role": "admin",
            },
        )
        self.assertEqual(customer_registration.status_code, 422)

        customer_registration = self.client.post(
            "/api/v1/auth/register/customer",
            json={
                "full_name": "A Customer",
                "email": "customer@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(customer_registration.status_code, 201)
        customer = customer_registration.json()
        self.assertEqual(customer["user"]["role"], "customer")
        customer_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "customer@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(customer_login.status_code, 200)
        self.assertEqual(customer_login.json()["user"]["role"], "customer")
        customer_headers = {
            "Authorization": f"Bearer {customer['access_token']}"
        }

        forbidden_business = self.client.post(
            "/api/v1/businesses",
            headers=customer_headers,
            json={"category_id": 1, "name": "Customer Business"},
        )
        self.assertEqual(forbidden_business.status_code, 403)
        forbidden_category = self.client.post(
            "/api/v1/categories",
            headers=customer_headers,
            json={"name": "Customer Category"},
        )
        self.assertEqual(forbidden_category.status_code, 403)

        with self.session_factory() as session:
            session.add(
                User(
                    full_name="Admin",
                    email="admin@example.com",
                    password_hash=hash_password("valid-admin-password"),
                    role="admin",
                )
            )
            session.commit()

        admin_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "admin@example.com",
                "password": "valid-admin-password",
            },
        )
        self.assertEqual(admin_login.status_code, 200)
        self.assertEqual(admin_login.json()["user"]["role"], "admin")
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }
        category = self.client.post(
            "/api/v1/categories",
            headers=admin_headers,
            json={"name": "Books"},
        )
        self.assertEqual(category.status_code, 201)
        category_id = category.json()["id"]
        self.assertEqual(
            self.client.get(f"/api/v1/categories/{category_id}").status_code,
            200,
        )
        updated_category = self.client.patch(
            f"/api/v1/categories/{category_id}",
            headers=admin_headers,
            json={"name": "Local Books"},
        )
        self.assertEqual(updated_category.status_code, 200)
        self.assertEqual(updated_category.json()["name"], "Local Books")
        self.assertEqual(
            self.client.delete(
                f"/api/v1/categories/{category_id}",
                headers=admin_headers,
            ).status_code,
            204,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/categories/{category_id}").status_code,
            404,
        )

    def test_archived_categories_are_hidden_but_preserved_for_admin_review(self) -> None:
        with self.session_factory() as session:
            food = session.query(Category).filter_by(name="Food").one()
            archived = Category(
                name="Archived food",
                parent=food,
                is_active=False,
            )
            owner = User(
                full_name="Archived Category Owner",
                email="archived-owner@example.com",
                password_hash=hash_password("valid-password-123"),
                role="business_owner",
            )
            business = Business(
                owner=owner,
                category=archived,
                categories=[archived],
                name="Archived Category Business",
                is_verified=True,
                verification_status="approved",
            )
            product = Product(
                business=business,
                category=archived,
                name="Archived Category Product",
            )
            admin = User(
                full_name="Category Admin",
                email="category-admin@example.com",
                password_hash=hash_password("valid-admin-password"),
                role="admin",
            )
            session.add_all([business, product, admin])
            session.commit()
            food_id = food.id
            archived_id = archived.id
            business_id = business.id
            product_id = product.id

        owner_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "archived-owner@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(owner_login.status_code, 200)
        owner_headers = {
            "Authorization": f"Bearer {owner_login.json()['access_token']}"
        }
        rejected_business = self.client.post(
            "/api/v1/businesses",
            headers=owner_headers,
            json={"category_id": archived_id, "name": "Invalid archived business"},
        )
        self.assertEqual(rejected_business.status_code, 404)
        rejected_product = self.client.post(
            f"/api/v1/businesses/{business_id}/products",
            headers=owner_headers,
            json={"category_id": archived_id, "name": "Invalid archived product"},
        )
        self.assertEqual(rejected_product.status_code, 404)

        public_categories = self.client.get("/api/v1/categories")
        self.assertEqual(public_categories.status_code, 200)
        self.assertNotIn(
            archived_id,
            {category["id"] for category in public_categories.json()},
        )
        self.assertEqual(
            self.client.get(f"/api/v1/categories/{archived_id}").status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/businesses", params={"category_id": archived_id}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/businesses", params={"category_id": food_id}
            ).json(),
            [],
        )
        self.assertEqual(
            self.client.get("/api/v1/products").json(),
            [],
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/products", params={"category_id": archived_id}
            ).status_code,
            404,
        )

        login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "category-admin@example.com",
                "password": "valid-admin-password",
            },
        )
        self.assertEqual(login.status_code, 200)
        admin_headers = {
            "Authorization": f"Bearer {login.json()['access_token']}"
        }
        archived_categories = self.client.get(
            "/api/v1/categories/admin/all",
            headers=admin_headers,
        )
        self.assertEqual(archived_categories.status_code, 200)
        archived_entry = next(
            item
            for item in archived_categories.json()
            if item["id"] == archived_id
        )
        self.assertFalse(archived_entry["is_active"])

        reactivated = self.client.patch(
            f"/api/v1/categories/{archived_id}",
            headers=admin_headers,
            json={"is_active": True},
        )
        self.assertEqual(reactivated.status_code, 200)
        self.assertTrue(reactivated.json()["is_active"])
        self.assertEqual(
            [item["id"] for item in self.client.get(
                "/api/v1/businesses", params={"category_id": food_id}
            ).json()],
            [business_id],
        )
        self.assertEqual(
            [item["id"] for item in self.client.get(
                "/api/v1/products", params={"category_id": food_id}
            ).json()],
            [product_id],
        )

    def test_deactivated_user_cannot_reuse_an_existing_token(self) -> None:
        registration = self.client.post(
            "/api/v1/auth/register/customer",
            json={
                "full_name": "Inactive User",
                "email": "inactive@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(registration.status_code, 201)
        user_id = registration.json()["user"]["id"]
        headers = {
            "Authorization": f"Bearer {registration.json()['access_token']}"
        }

        with self.session_factory() as session:
            user = session.get(User, user_id)
            if user is None:
                self.fail("Registered user was not persisted.")
            user.is_active = False
            session.commit()

        response = self.client.get("/api/v1/users/me", headers=headers)
        self.assertEqual(response.status_code, 401)

    def test_legacy_password_is_upgraded_after_successful_login(self) -> None:
        password = "legacy-password-123"
        salt = b"legacy-salt-value"
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
        legacy_hash = "pbkdf2_sha256$600000${}${}".format(
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
        with self.session_factory() as session:
            session.add(
                User(
                    full_name="Legacy User",
                    email="legacy@example.com",
                    password_hash=legacy_hash,
                )
            )
            session.commit()

        response = self.client.post(
            "/api/v1/auth/login",
            json={"email": "legacy@example.com", "password": password},
        )
        self.assertEqual(response.status_code, 200)

        with self.session_factory() as session:
            user = session.query(User).filter_by(email="legacy@example.com").one()
            self.assertTrue(user.password_hash.startswith("$2b$"))

    def test_owner_can_manage_business_profile_services_contacts_and_images(self) -> None:
        owner_registration = self.client.post(
            "/api/v1/auth/register/business-owner",
            json={
                "full_name": "Profile Owner",
                "email": "profile-owner@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(owner_registration.status_code, 201)
        owner_headers = {
            "Authorization": (
                f"Bearer {owner_registration.json()['access_token']}"
            )
        }

        created = self.client.post(
            "/api/v1/businesses",
            headers=owner_headers,
            json={
                "category_id": 1,
                "name": "Profile Business",
                "address": "123 Main Street",
                "services": [{"name": "Coffee"}],
                "contacts": [{"phone": "555-0100"}],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        business = created.json()
        business_id = business["id"]
        self.assertEqual(business["verification_status"], "pending")
        self.assertFalse(business["is_verified"])

        edited = self.client.patch(
            f"/api/v1/businesses/{business_id}",
            headers=owner_headers,
            json={"name": "Updated Business", "address": "456 New Street"},
        )
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.json()["address"], "456 New Street")

        services = self.client.get(f"/api/v1/businesses/{business_id}/services")
        self.assertEqual(services.status_code, 200)
        service_id = services.json()[0]["id"]
        added_service = self.client.post(
            f"/api/v1/businesses/{business_id}/services",
            headers=owner_headers,
            json={"name": "Repairs"},
        )
        self.assertEqual(added_service.status_code, 201)
        added_service_id = added_service.json()["id"]
        updated_service = self.client.patch(
            f"/api/v1/businesses/{business_id}/services/{added_service_id}",
            headers=owner_headers,
            json={"name": "Equipment Repair"},
        )
        self.assertEqual(updated_service.status_code, 200)
        self.assertEqual(updated_service.json()["name"], "Equipment Repair")
        self.assertEqual(
            self.client.delete(
                f"/api/v1/businesses/{business_id}/services/{added_service_id}",
                headers=owner_headers,
            ).status_code,
            204,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/v1/businesses/{business_id}/services/{service_id}",
                headers=owner_headers,
            ).status_code,
            204,
        )

        added_contact = self.client.post(
            f"/api/v1/businesses/{business_id}/contacts",
            headers=owner_headers,
            json={"email": "contact@example.com"},
        )
        self.assertEqual(added_contact.status_code, 201)
        contact_id = added_contact.json()["id"]
        updated_contact = self.client.patch(
            f"/api/v1/businesses/{business_id}/contacts/{contact_id}",
            headers=owner_headers,
            json={"phone": "555-0110"},
        )
        self.assertEqual(updated_contact.status_code, 200)
        self.assertEqual(updated_contact.json()["phone"], "555-0110")
        listed_contacts = self.client.get(
            f"/api/v1/businesses/{business_id}/contacts"
        )
        self.assertEqual(listed_contacts.status_code, 200)
        self.assertEqual(len(listed_contacts.json()), 2)
        self.assertEqual(
            self.client.delete(
                f"/api/v1/businesses/{business_id}/contacts/{contact_id}",
                headers=owner_headers,
            ).status_code,
            204,
        )

        image = self.client.post(
            f"/api/v1/businesses/{business_id}/images",
            headers=owner_headers,
            files={
                "file": (
                    "profile.png",
                    b"\x89PNG\r\n\x1a\nimage-content",
                    "image/png",
                )
            },
        )
        self.assertEqual(image.status_code, 201, image.text)
        image_url = image.json()["image_url"]
        self.assertEqual(self.client.get(image_url).status_code, 200)
        images = self.client.get(f"/api/v1/businesses/{business_id}/images")
        self.assertEqual(len(images.json()), 1)
        self.assertEqual(
            self.client.delete(
                f"/api/v1/businesses/{business_id}/images/{image.json()['id']}",
                headers=owner_headers,
            ).status_code,
            204,
        )
        self.assertEqual(self.client.get(image_url).status_code, 404)

        oversized_image = self.client.post(
            f"/api/v1/businesses/{business_id}/images",
            headers=owner_headers,
            files={
                "file": (
                    "large.png",
                    b"\x89PNG\r\n\x1a\n" + b"\x00" * (5 * 1024 * 1024),
                    "image/png",
                )
            },
        )
        self.assertEqual(oversized_image.status_code, 413)

        invalid_image = self.client.post(
            f"/api/v1/businesses/{business_id}/images",
            headers=owner_headers,
            files={"file": ("bad.png", b"not an image", "image/png")},
        )
        self.assertEqual(invalid_image.status_code, 415)

        owner_verification = self.client.patch(
            f"/api/v1/businesses/{business_id}/verification",
            headers=owner_headers,
            json={"verification_status": "approved"},
        )
        self.assertEqual(owner_verification.status_code, 403)
        owner_profile_verification = self.client.patch(
            f"/api/v1/businesses/{business_id}",
            headers=owner_headers,
            json={"verification_status": "approved"},
        )
        self.assertEqual(owner_profile_verification.status_code, 422)

        with self.session_factory() as session:
            session.add(
                User(
                    full_name="Verification Admin",
                    email="verification-admin@example.com",
                    password_hash=hash_password("valid-admin-password"),
                    role="admin",
                )
            )
            session.commit()
        admin_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "verification-admin@example.com",
                "password": "valid-admin-password",
            },
        )
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }
        invalid_verification = self.client.patch(
            f"/api/v1/businesses/{business_id}/verification",
            headers=admin_headers,
            json={"verification_status": "unknown"},
        )
        self.assertEqual(invalid_verification.status_code, 422)
        approved = self.client.patch(
            f"/api/v1/businesses/{business_id}/verification",
            headers=admin_headers,
            json={"verification_status": "approved"},
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["verification_status"], "approved")
        self.assertTrue(approved.json()["is_verified"])

        rejected = self.client.patch(
            f"/api/v1/businesses/{business_id}/verification",
            headers=admin_headers,
            json={"verification_status": "rejected"},
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(rejected.json()["verification_status"], "rejected")
        self.assertFalse(rejected.json()["is_verified"])

        self.assertEqual(
            self.client.delete(
                f"/api/v1/businesses/{business_id}",
                headers=owner_headers,
            ).status_code,
            204,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/businesses/{business_id}").status_code,
            404,
        )

    def test_database_connection_errors_return_service_unavailable(self) -> None:
        class UnavailableDatabase:
            def execute(self, *_args, **_kwargs):
                raise OperationalError("SELECT 1", {}, RuntimeError("offline"))

        def override_unavailable_db():
            yield UnavailableDatabase()

        app.dependency_overrides[get_db] = override_unavailable_db
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["error"]["code"], "database_unavailable"
        )

    def test_profile_views_contact_clicks_and_owner_analytics(self) -> None:
        registration = self.client.post(
            "/api/v1/auth/register/business-owner",
            json={
                "full_name": "Analytics Owner",
                "email": "analytics-owner@example.com",
                "password": "valid-password-123",
            },
        )
        self.assertEqual(registration.status_code, 201)
        owner_headers = {
            "Authorization": f"Bearer {registration.json()['access_token']}"
        }
        created = self.client.post(
            "/api/v1/businesses",
            headers=owner_headers,
            json={"category_id": 1, "name": "Analytics Cafe"},
        )
        self.assertEqual(created.status_code, 201, created.text)
        business_id = created.json()["id"]

        with self.session_factory() as session:
            business = session.get(Business, business_id)
            if business is None:
                self.fail("Created business was not persisted.")
            business.verification_status = "approved"
            business.is_verified = True
            session.commit()

        self.assertEqual(
            self.client.get(f"/api/v1/businesses/{business_id}").status_code,
            200,
        )
        for _ in range(2):
            tracked_view = self.client.post(
                f"/api/v1/analytics/businesses/{business_id}/profile-views"
            )
            self.assertEqual(tracked_view.status_code, 204, tracked_view.text)
        for event_type in ("whatsapp", "phone", "email", "website"):
            tracked = self.client.post(
                f"/api/v1/analytics/businesses/{business_id}/contact-clicks",
                json={"event_type": event_type},
            )
            self.assertEqual(tracked.status_code, 204, tracked.text)

        invalid_event = self.client.post(
            f"/api/v1/analytics/businesses/{business_id}/contact-clicks",
            json={"event_type": "unknown"},
        )
        self.assertEqual(invalid_event.status_code, 422)

        analytics = self.client.get(
            "/api/v1/analytics/me/businesses",
            headers=owner_headers,
        )
        self.assertEqual(analytics.status_code, 200, analytics.text)
        self.assertEqual(
            analytics.json(),
            [
                {
                    "business_id": business_id,
                    "business_name": "Analytics Cafe",
                    "profile_views": 2,
                    "contact_clicks": 4,
                }
            ],
        )
        self.assertEqual(
            self.client.get("/api/v1/analytics/me/businesses").status_code,
            401,
        )

        customer = self.client.post(
            "/api/v1/auth/register/customer",
            json={
                "full_name": "Analytics Customer",
                "email": "analytics-customer@example.com",
                "password": "valid-password-123",
            },
        )
        customer_headers = {
            "Authorization": f"Bearer {customer.json()['access_token']}"
        }
        self.assertEqual(
            self.client.get(
                "/api/v1/analytics/me/businesses",
                headers=customer_headers,
            ).status_code,
            403,
        )

    def test_owner_and_admin_dashboard_routes_are_role_protected(self) -> None:
        owner = self.client.post(
            "/api/v1/auth/register/business-owner",
            json={
                "full_name": "Dashboard Owner",
                "email": "dashboard-owner@example.com",
                "password": "valid-password-123",
            },
        )
        owner_headers = {
            "Authorization": f"Bearer {owner.json()['access_token']}"
        }
        created = self.client.post(
            "/api/v1/businesses",
            headers=owner_headers,
            json={"category_id": 1, "name": "Pending Dashboard Cafe"},
        )
        self.assertEqual(created.status_code, 201)
        owner_businesses = self.client.get(
            "/api/v1/businesses/mine",
            headers=owner_headers,
        )
        self.assertEqual(owner_businesses.status_code, 200)
        self.assertEqual(owner_businesses.json()[0]["verification_status"], "pending")
        self.assertEqual(
            self.client.get("/api/v1/businesses/admin/all", headers=owner_headers).status_code,
            403,
        )

        customer = self.client.post(
            "/api/v1/auth/register/customer",
            json={
                "full_name": "Dashboard Customer",
                "email": "dashboard-customer@example.com",
                "password": "valid-password-123",
            },
        )
        customer_headers = {
            "Authorization": f"Bearer {customer.json()['access_token']}"
        }
        self.assertEqual(
            self.client.get("/api/v1/businesses/mine", headers=customer_headers).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/v1/users/admin", headers=owner_headers).status_code,
            403,
        )

        with self.session_factory() as session:
            session.add(
                User(
                    full_name="Dashboard Admin",
                    email="dashboard-admin@example.com",
                    password_hash=hash_password("valid-admin-password"),
                    role="admin",
                )
            )
            session.commit()
        admin_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "dashboard-admin@example.com",
                "password": "valid-admin-password",
            },
        )
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }
        all_businesses = self.client.get(
            "/api/v1/businesses/admin/all",
            headers=admin_headers,
        )
        self.assertEqual(all_businesses.status_code, 200)
        self.assertEqual(all_businesses.json()[0]["name"], "Pending Dashboard Cafe")
        users = self.client.get("/api/v1/users/admin", headers=admin_headers)
        self.assertEqual(users.status_code, 200)
        customer_id = next(
            user["id"] for user in users.json()
            if user["email"] == "dashboard-customer@example.com"
        )
        deactivated = self.client.patch(
            f"/api/v1/users/{customer_id}/status",
            headers=admin_headers,
            json={"is_active": False},
        )
        self.assertEqual(deactivated.status_code, 200)
        self.assertFalse(deactivated.json()["is_active"])
        self.assertEqual(
            self.client.patch(
                f"/api/v1/users/{admin_login.json()['user']['id']}/status",
                headers=admin_headers,
                json={"is_active": False},
            ).status_code,
            400,
        )
        parent = self.client.post(
            "/api/v1/categories",
            headers=admin_headers,
            json={"name": "Admin-managed parent"},
        )
        self.assertEqual(parent.status_code, 201)
        child = self.client.post(
            "/api/v1/categories",
            headers=admin_headers,
            json={"name": "Admin-managed child", "parent_id": parent.json()["id"]},
        )
        self.assertEqual(child.status_code, 201)
        self.assertEqual(
            self.client.post(
                "/api/v1/categories",
                headers=admin_headers,
                json={"name": " admin-managed PARENT "},
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/categories",
                headers=admin_headers,
                json={"name": "   "},
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/categories",
                headers=admin_headers,
                json={"name": "Nested category", "parent_id": child.json()["id"]},
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/v1/categories/{parent.json()['id']}",
                headers=admin_headers,
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/categories/{child.json()['id']}",
                headers=admin_headers,
                json={"name": "Admin-managed parent"},
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/v1/categories/{child.json()['id']}",
                headers=admin_headers,
            ).status_code,
            204,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/v1/categories/{parent.json()['id']}",
                headers=admin_headers,
            ).status_code,
            204,
        )

    def test_discovery_returns_only_approved_businesses_with_filters(self) -> None:
        with self.session_factory() as session:
            owner = User(
                full_name="Discovery Owner",
                email="discovery-owner@example.com",
                password_hash="unused",
                role="business_owner",
            )
            food = session.query(Category).filter_by(name="Food").one()
            travel = Category(name="Travel")
            approved_cafe = Business(
                owner=owner,
                category=food,
                name="Northstar Cafe",
                location="North End",
                address="10 North Street",
                is_verified=True,
                verification_status="approved",
                services=[BusinessService(name="Coffee")],
                contacts=[
                    BusinessContact(phone="555-0123", email="hello@example.com")
                ],
                images=[
                    BusinessImage(image_url="https://example.com/cafe.jpg")
                ],
            )
            approved_gallery = Business(
                owner=owner,
                category=travel,
                name="Southside Gallery",
                location="South Market",
                is_verified=True,
                verification_status="approved",
            )
            pending = Business(
                owner=owner,
                category=food,
                name="Pending North Cafe",
                location="North End",
                verification_status="pending",
            )
            rejected = Business(
                owner=owner,
                category=food,
                name="Rejected Cafe",
                location="North End",
                verification_status="rejected",
            )
            session.add_all([travel, approved_cafe, approved_gallery, pending, rejected])
            session.commit()
            approved_id = approved_cafe.id
            approved_gallery_id = approved_gallery.id
            pending_id = pending.id
            rejected_id = rejected.id
            food_id = food.id
            travel_id = travel.id

        listing = self.client.get("/api/v1/businesses")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(
            {business["name"] for business in listing.json()},
            {"Northstar Cafe", "Southside Gallery"},
        )

        by_name = self.client.get("/api/v1/businesses", params={"q": "cafe"})
        self.assertEqual([item["name"] for item in by_name.json()], ["Northstar Cafe"])
        by_category = self.client.get(
            "/api/v1/businesses", params={"category_id": travel_id}
        )
        self.assertEqual(
            [item["name"] for item in by_category.json()], ["Southside Gallery"]
        )
        by_location = self.client.get(
            "/api/v1/businesses", params={"location": "north"}
        )
        self.assertEqual(
            [item["name"] for item in by_location.json()], ["Northstar Cafe"]
        )
        combined = self.client.get(
            "/api/v1/businesses",
            params={
                "q": "cafe",
                "category_id": food_id,
                "location": "north street",
            },
        )
        self.assertEqual([item["id"] for item in combined.json()], [approved_id])

        detail = self.client.get(f"/api/v1/businesses/{approved_id}")
        self.assertEqual(detail.status_code, 200)
        result = detail.json()
        self.assertEqual(result["images"][0]["image_url"], "https://example.com/cafe.jpg")
        self.assertEqual(result["services"][0]["name"], "Coffee")
        self.assertEqual(result["contacts"][0]["email"], "hello@example.com")
        self.assertEqual(result["location"], "North End")
        self.assertIsNone(result["state"])
        self.assertIsNone(result["city"])
        self.assertEqual(result["address"], "10 North Street")

        for hidden_id in (pending_id, rejected_id):
            hidden_detail = self.client.get(f"/api/v1/businesses/{hidden_id}")
            self.assertEqual(hidden_detail.status_code, 404)

    def test_nigeria_locations_and_business_state_city_filters(self) -> None:
        catalog = self.client.get("/api/v1/locations/nigeria")
        self.assertEqual(catalog.status_code, 200)
        locations = catalog.json()
        self.assertEqual(len(locations), 37)
        location_by_state = {item["name"]: item["cities"] for item in locations}
        self.assertEqual(
            set(location_by_state),
            {
                "Abia",
                "Adamawa",
                "Akwa Ibom",
                "Anambra",
                "Bauchi",
                "Bayelsa",
                "Benue",
                "Borno",
                "Cross River",
                "Delta",
                "Ebonyi",
                "Edo",
                "Ekiti",
                "Enugu",
                "Federal Capital Territory",
                "Gombe",
                "Imo",
                "Jigawa",
                "Kaduna",
                "Kano",
                "Katsina",
                "Kebbi",
                "Kogi",
                "Kwara",
                "Lagos",
                "Nasarawa",
                "Niger",
                "Ogun",
                "Ondo",
                "Osun",
                "Oyo",
                "Plateau",
                "Rivers",
                "Sokoto",
                "Taraba",
                "Yobe",
                "Zamfara",
            },
        )
        self.assertIn("Abuja", location_by_state["Federal Capital Territory"])
        self.assertIn("Ikeja", location_by_state["Lagos"])
        self.assertTrue(all(item["cities"] for item in locations))
        self.assertTrue(
            all(
                len(item["cities"]) == len(set(item["cities"]))
                for item in locations
            )
        )

        registration = self.client.post(
            "/api/v1/auth/register/business-owner",
            json={
                "full_name": "Location Owner",
                "email": "location-owner@example.com",
                "password": "valid-password-123",
            },
        )
        headers = {
            "Authorization": f"Bearer {registration.json()['access_token']}"
        }
        created = self.client.post(
            "/api/v1/businesses",
            headers=headers,
            json={
                "category_id": 1,
                "name": "Location Cafe",
                "state": "Lagos",
                "city": "Ikeja",
                "location": "Alausa",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["state"], "Lagos")
        self.assertEqual(created.json()["city"], "Ikeja")
        business_id = created.json()["id"]

        invalid_creation = self.client.post(
            "/api/v1/businesses",
            headers=headers,
            json={
                "category_id": 1,
                "name": "Invalid Location Cafe",
                "state": "Lagos",
                "city": "Abeokuta",
            },
        )
        self.assertEqual(invalid_creation.status_code, 422)

        moved = self.client.patch(
            f"/api/v1/businesses/{business_id}",
            headers=headers,
            json={"state": "Ogun"},
        )
        self.assertEqual(moved.status_code, 200, moved.text)
        self.assertIsNone(moved.json()["city"])
        updated = self.client.patch(
            f"/api/v1/businesses/{business_id}",
            headers=headers,
            json={"city": "Abeokuta"},
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["city"], "Abeokuta")

        with self.session_factory() as session:
            business = session.get(Business, business_id)
            assert business is not None
            business.is_verified = True
            business.verification_status = "approved"
            session.commit()

        filtered = self.client.get(
            "/api/v1/businesses",
            params={"state": "Ogun", "city": "Abeokuta"},
        )
        self.assertEqual(
            [item["id"] for item in filtered.json()],
            [business_id],
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/businesses",
                params={"state": "Ogun"},
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/businesses",
                params={"state": "Ogun", "city": "Ikeja"},
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/businesses",
                params={"city": "Abeokuta"},
            ).status_code,
            422,
        )

    def test_hierarchical_category_filters_and_products(self) -> None:
        with self.session_factory() as session:
            food = Category(name="Food Products")
            grains = Category(
                name="Grains & Cereals (Rice, Beans, Maize)",
                parent=food,
            )
            cooking_oils = Category(name="Cooking Oils & Fats", parent=food)
            drinks = Category(name="Drinks & Beverages")
            water = Category(name="Bottled Water", parent=drinks)
            owner = User(
                full_name="Marketplace Owner",
                email="marketplace-owner@example.com",
                password_hash=hash_password("valid-password-123"),
                role="business_owner",
            )
            business = Business(
                owner=owner,
                category=grains,
                categories=[grains, water],
                name="Marketplace Store",
                is_verified=True,
                verification_status="approved",
            )
            session.add_all(
                [food, grains, cooking_oils, drinks, water, business]
            )
            session.commit()
            food_id = food.id
            grains_id = grains.id
            cooking_oils_id = cooking_oils.id
            water_id = water.id
            business_id = business.id
            product = Product(
                business=business,
                category=grains,
                name="Local Rice",
                description="Locally sourced rice.",
                price="12.50",
            )
            session.add(product)
            session.commit()
            product_id = product.id

        login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "marketplace-owner@example.com",
                "password": "valid-password-123",
            },
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        categories = self.client.get("/api/v1/categories")
        self.assertEqual(categories.status_code, 200)
        category_by_id = {item["id"]: item for item in categories.json()}
        self.assertEqual(category_by_id[food_id]["parent_id"], None)
        self.assertEqual(category_by_id[grains_id]["parent_id"], food_id)

        by_parent = self.client.get(
            "/api/v1/businesses", params={"category_id": food_id}
        )
        self.assertEqual(
            [item["id"] for item in by_parent.json()],
            [business_id],
        )
        by_subcategory = self.client.get(
            "/api/v1/businesses", params={"category_id": grains_id}
        )
        self.assertEqual(
            [item["id"] for item in by_subcategory.json()],
            [business_id],
        )
        business_response = by_parent.json()[0]
        self.assertEqual(set(business_response["category_ids"]), {grains_id, water_id})

        product_response = self.client.post(
            f"/api/v1/businesses/{business_id}/products",
            headers=headers,
            json={
                "category_id": grains_id,
                "name": "Rice",
                "description": "Locally sourced rice.",
                "price": "12.50",
            },
        )
        self.assertEqual(product_response.status_code, 201)
        self.assertEqual(product_response.json()["category_id"], grains_id)

        products = self.client.get(
            "/api/v1/products", params={"category_id": food_id}
        )
        self.assertEqual(products.status_code, 200)
        self.assertCountEqual(
            [item["name"] for item in products.json()],
            ["Local Rice", "Rice"],
        )
        products_by_subcategory = self.client.get(
            "/api/v1/products", params={"category_id": grains_id}
        )
        self.assertCountEqual(
            [item["name"] for item in products_by_subcategory.json()],
            ["Local Rice", "Rice"],
        )
        self.assertIn(
            product_id,
            [item["id"] for item in products.json() if item["name"] == "Local Rice"],
        )

        invalid_category = self.client.post(
            f"/api/v1/businesses/{business_id}/products",
            headers=headers,
            json={"category_id": cooking_oils_id, "name": "Oil"},
        )
        self.assertEqual(invalid_category.status_code, 422)


if __name__ == "__main__":
    unittest.main()
