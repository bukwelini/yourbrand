# Database

PostgreSQL resources for the YourBrand application. The schema is maintained by
Alembic in `../backend/alembic/versions/`; run `alembic upgrade head` from the
backend directory to apply it. `schema.sql` documents this as the canonical
migration workflow. Place seed data and maintenance scripts in their
corresponding directories.
