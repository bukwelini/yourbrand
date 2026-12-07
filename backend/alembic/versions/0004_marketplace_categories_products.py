"""Add hierarchical categories and marketplace products.

Revision ID: 0004_marketplace_products
Revises: 0003_direct_contact_analytics
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_marketplace_products"
down_revision: Union[str, None] = "0003_direct_contact_analytics"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CATEGORY_TREE = {
    "Food Products": [
        "Grains & Cereals (Rice, Beans, Maize)",
        "Cooking Oils & Fats",
        "Spices, Seasonings & Condiments",
        "Packaged & Canned Foods",
        "Dairy & Frozen Foods",
        "Tubers & Farm Produce",
    ],
    "Drinks & Beverages": [
        "Bottled Water",
        "Carbonated Soft Drinks",
        "Fruit Juices & Smoothies",
        "Energy & Malt Drinks",
        "Alcoholic Beverages (Beer, Wine, Spirits)",
        "Tea, Coffee & Cocoa Beverages",
    ],
    "Bakery & Confectioneries": [
        "Bread & Pastries",
        "Cakes & Custom Baking",
        "Biscuits, Cookies & Wafers",
        "Chocolates & Sweets",
        "Baking Ingredients & Flours",
    ],
    "Fashion & Apparel": [
        "Men's Clothing",
        "Women's Clothing",
        "Children & Baby Wear",
        "Footwear (Shoes, Sneakers, Sandals)",
        "Bags, Belts & Accessories",
        "Fabrics, Textiles & Laces",
        "Jewelry & Watches",
    ],
    "Cosmetics & Beauty": [
        "Skincare & Body Lotions",
        "Haircare, Wigs & Extensions",
        "Makeup & Beauty Products",
        "Perfumes & Body Sprays",
        "Soaps, Bath & Personal Hygiene",
    ],
    "Electronics & Gadgets": [
        "Mobile Phones & Tablets",
        "Laptops & Computers",
        "Televisions & Home Theater",
        "Audio Systems & Speakers",
        "Phone & Computer Accessories",
    ],
    "Electrical & Lighting": [
        "Wires, Cables & Conduits",
        "Switches, Sockets & Distribution Boards",
        "LED Bulbs",
        "Chandeliers & Indoor Lighting",
        "Solar Panels, Inverters & Batteries",
        "Generators & Power Backups",
        "Security & CCTV Systems",
    ],
    "Kitchen Equipment & Utensils": [
        "Commercial Kitchen Machinery",
        "Cookware (Pots, Pans, Kettles)",
        "Blenders, Microwaves & Small Appliances",
        "Tableware, Cutlery & Flasks",
        "Gas Cookers & Ovens",
    ],
    "Home & Living Products": [
        "Home & Office Furniture",
        "Mattresses, Bedding & Curtains",
        "Home Decor & Rugs",
        "Cleaning Supplies & Detergents",
        "Plasticware & Storage Containers",
    ],
    "Building Materials": [
        "Cement, POP & Blocks",
        "Roofing Sheets & Ceilings",
        "Tiles, Marbles & Sanitary Ware",
        "Paints, Coatings & Adhesives",
        "Plumbing Pipes & Fittings",
        "Iron Rods, Steel & Doors",
    ],
    "Tools & Industrial Hardware": [
        "Hand Tools (Hammers, Wrenches, Pliers)",
        "Power Tools (Drills, Grinders, Saws)",
        "Safety Gear & PPE",
        "Fasteners, Locks & Hinges",
        "Welding & Workshop Equipment",
    ],
    "Automobile Parts & Accessories": [
        "Engine Parts & Filters",
        "Tires, Rims & Tubes",
        "Car Batteries & Auto Electricals",
        "Lubricants, Engine Oils & Fluids",
        "Body Parts, Lights & Bumpers",
        "Car Care & Interior Accessories",
    ],
    "Logistics & Delivery": [
        "Dispatch & Last-Mile Delivery",
        "Interstate Haulage & Freight",
        "Warehousing & Storage",
    ],
    "Installation & Technical Services": [
        "Solar & Electrical Installation",
        "Auto Mechanics & Diagnostics",
        "Construction & Artisan Services",
    ],
}


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _seed_categories() -> None:
    for parent_name, child_names in CATEGORY_TREE.items():
        parent_value = _literal(parent_name)
        op.execute(
            "INSERT INTO categories (name, parent_id) "
            f"VALUES ({parent_value}, NULL) "
            "ON CONFLICT (name) DO UPDATE SET parent_id = NULL"
        )
        for child_name in child_names:
            child_value = _literal(child_name)
            op.execute(
                "INSERT INTO categories (name, parent_id) "
                f"VALUES ({child_value}, "
                f"(SELECT id FROM categories WHERE name = {parent_value})) "
                "ON CONFLICT (name) DO UPDATE "
                "SET parent_id = excluded.parent_id"
            )


def upgrade() -> None:
    op.add_column(
        "categories",
        sa.Column("parent_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_categories_parent_id_categories"),
        "categories",
        "categories",
        ["parent_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_categories_parent_id", "categories", ["parent_id"])

    op.create_table(
        "business_categories",
        sa.Column("business_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_business_categories_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name=op.f("fk_business_categories_category_id_categories"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "business_id",
            "category_id",
            name=op.f("pk_business_categories"),
        ),
    )
    op.create_index(
        "ix_business_categories_category_id",
        "business_categories",
        ["category_id"],
        unique=False,
    )

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("business_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "price IS NULL OR price >= 0",
            name=op.f("ck_products_price_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_products_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name=op.f("fk_products_category_id_categories"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_products")),
    )
    op.create_index("ix_products_business_id", "products", ["business_id"])
    op.create_index("ix_products_category_id", "products", ["category_id"])
    op.create_index("ix_products_name", "products", ["name"])

    _seed_categories()
    op.execute(
        "INSERT INTO business_categories (business_id, category_id) "
        "SELECT id, category_id FROM businesses"
    )


def downgrade() -> None:
    raise RuntimeError(
        "This migration adds marketplace categories and products. "
        "It cannot be safely downgraded without deleting user data."
    )
