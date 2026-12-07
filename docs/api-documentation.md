# API documentation

Run the backend and open `/docs` for the interactive OpenAPI reference.
Interactive OpenAPI routes are disabled when `APP_ENV=production`.

All feature endpoints are mounted under `/api/v1`. Authentication returns a
bearer access token and its `expires_in` lifetime in seconds; send it as
`Authorization: Bearer <token>` on protected routes.

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Check API and database connectivity |
| `POST` | `/api/v1/auth/register/customer` | Public | Register a customer |
| `POST` | `/api/v1/auth/register/business-owner` | Public | Register a business owner |
| `POST` | `/api/v1/auth/login` | Public | Authenticate and return a token |
| `GET`, `PATCH` | `/api/v1/users/me` | Authenticated | Read or update the current user |
| `GET` | `/api/v1/users/admin` | Admin | List users without exposing password hashes |
| `PATCH` | `/api/v1/users/{id}/status` | Admin | Enable or disable a user account |
| `GET` | `/api/v1/businesses` | Public | List approved businesses; supports `category_id`, `q`, `location`, `offset`, and `limit` |
| `GET` | `/api/v1/businesses/mine` | Business owner or admin | List managed businesses; admins see all |
| `GET` | `/api/v1/businesses/admin/all` | Admin | List all business profiles, including unapproved profiles |
| `GET` | `/api/v1/businesses/{id}` | Public | Read an approved profile, including address, services, contacts, images, and verification state |
| `POST` | `/api/v1/analytics/businesses/{id}/profile-views` | Public | Record an approved profile view |
| `POST` | `/api/v1/analytics/businesses/{id}/contact-clicks` | Public | Record a WhatsApp, phone, email, or website contact click |
| `GET` | `/api/v1/analytics/me/businesses` | Business owner or admin | Read profile views and contact clicks for owned businesses |
| `POST` | `/api/v1/businesses` | Business owner or admin | Create a business owned by the current user |
| `PATCH`, `DELETE` | `/api/v1/businesses/{id}` | Owning business owner or admin | Update or remove a business |
| `GET`, `POST` | `/api/v1/businesses/{id}/services` | Public list; owner/admin write | List or add services |
| `PATCH`, `DELETE` | `/api/v1/businesses/{id}/services/{service_id}` | Owning business owner or admin | Edit or remove a service |
| `GET`, `POST` | `/api/v1/businesses/{id}/contacts` | Public list; owner/admin write | List or add contact details |
| `PATCH`, `DELETE` | `/api/v1/businesses/{id}/contacts/{contact_id}` | Owning business owner or admin | Edit or remove contact details |
| `GET`, `POST` | `/api/v1/businesses/{id}/images` | Public list; owner/admin write | List images or upload one |
| `DELETE` | `/api/v1/businesses/{id}/images/{image_id}` | Owning business owner or admin | Remove an image |
| `PATCH` | `/api/v1/businesses/{id}/verification` | Admin | Set pending, approved, or rejected |
| `GET` | `/api/v1/categories` | Public | List categories |
| `GET` | `/api/v1/categories/{id}` | Public | Read a category |
| `POST` | `/api/v1/categories` | Admin | Create a category |
| `PATCH`, `DELETE` | `/api/v1/categories/{id}` | Admin | Update or remove a category |

Errors use a consistent JSON envelope: `{"error":{"code":"...","message":"..."}}`.
Access tokens expire according to `ACCESS_TOKEN_EXPIRE_MINUTES`. New passwords
are hashed with bcrypt and must fit within its 72-byte input limit. Compatible
existing PBKDF2 hashes are upgraded on successful login.
Image uploads accept JPEG, PNG, or WebP files up to 5 MB and are stored under
`backend/uploads/`, served from `/media/`. The business profile's `address`
field is the contact address.
Admin accounts must be provisioned by a trusted operator; public registration
cannot assign the admin role. Set `SECRET_KEY` to a strong random value outside
local development.

Viewing an approved business profile records one profile view through the
profile-views endpoint. Contact actions are recorded when a visitor follows a
WhatsApp, phone, email, or website link.
Business owners can use the **Business owner** entry in the directory to sign in
and view aggregate profile views and contact clicks. Apply the latest Alembic
migration (`alembic upgrade head`) to create the analytics event table.
