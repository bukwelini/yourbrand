# Database design

The MVP schema consists of users, categories, businesses, business services,
business contacts, and business images. SQLAlchemy models define the
relationships and constraints; Alembic manages schema upgrades and downgrades.

From `backend`, configure `DATABASE_URL` in `.env`, then run `alembic upgrade
head`. The initial revision is in `alembic/versions/0001_create_core_tables.py`.
Business services, contacts, and images are deleted when their business is
deleted. User and category references are restricted while businesses refer to
them, preventing accidental loss of existing ownership or categorization.
