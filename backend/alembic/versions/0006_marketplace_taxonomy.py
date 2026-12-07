"""Replace the active marketplace category taxonomy.

Revision ID: 0006_marketplace_taxonomy
Revises: 0005_business_nigeria_locations
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_marketplace_taxonomy"
down_revision: Union[str, None] = "0005_business_nigeria_locations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CATEGORY_TREE = {
    "Food Product": [
        "Grains, Rice & Flours",
        "Pasta, Noodles & Cereals",
        "Tubers & Fresh Produce",
        "Meat, Fish, Poultry & Eggs",
        "Cooking Oils, Spices & Seasonings",
        "Beverages, Dairy & Provisions",
        "Water, Juices & Soft Drinks",
    ],
    "Fashion": [
        "Women's Clothing",
        "Men's Clothing",
        "Kids & Teen Fashion",
        "Footwear",
        "Bags & Luggage",
        "Watches, Jewelry & Accessories",
        "Fabrics & Tailoring Materials",
    ],
    "Cosmetics": [
        "Skincare & Face Care",
        "Body Lotions, Creams & Oils",
        "Soaps, Shower Gels & Deodorants",
        "Haircare & Styling Products",
        "Wigs, Weaves & Braiding Hair",
        "Makeup & Beauty Tools",
        "Perfumes & Fragrances",
    ],
    "Electronics": [
        "Televisions & Home Theater",
        "Refrigerators & Freezers",
        "Air Conditioners & Fans",
        "Washing Machines & Laundry",
        "Kitchen Appliances",
    ],
    "Kitchen Utensils (Non-Electric Cookware)": [
        "Cooking Pots & Frying Pans",
        "Spoons, Ladles & Prep Tools",
        "Knives & Chopping Boards",
        "Bakeware & Mixing Tools",
        "Tableware & Cutlery",
        "Serving Dishes & Food Flasks",
    ],
    "Plastics": [
        "Buckets, Basins & Dustbins",
        "Plastic Chairs, Tables & Stools",
        "Plastic Food Storage & Coolers",
        "Home Storage Racks & Drawers",
        "Water Tanks, Drums & Jerrycans",
        "Disposable Packs & Nylon Bags",
    ],
    "Building Materials (Structural & Finishing)": [
        "Cement, Blocks & Aggregates",
        "Iron Rods & Steel Reinforcement",
        "Roofing Sheets & Timber",
        "Plumbing Pipes & Sanitary Ware",
        "Tiles, Adhesives & POP",
        "Paints & Wall Finishes",
        "Doors, Windows & Locks",
    ],
    "Electricals": [
        "Cables & Electrical Wires",
        "Switches, Sockets & Breakers",
        "Conduit Pipes & Accessories",
        "Lighting & Bulbs",
        "Solar, Inverters & Stabilizers",
    ],
    "Digital Devices & Gadgets": [
        "Smartphones & Feature Phones",
        "Laptops & Desktop Computers",
        "Tablets & iPads",
        "Smartwatches & Audio Gadgets",
        "Phone & Computer Accessories",
        "Printers, Scanners & Networking",
    ],
    "Software & ICT Services": [
        "Operating Systems & Office Software",
        "Antivirus & Cybersecurity",
        "Web & Mobile App Development",
        "IT Support & Device Repairs",
        "Networking & CCTV Installation",
        "Digital Marketing & Cloud Services",
    ],
    "Automobile & Spare Parts": [
        "Engine Oils, Lubricants & Fluids",
        "Tires, Rims & Batteries",
        "Engine & Transmission Parts",
        "Brakes, Suspension & Steering",
        "Auto Electricals & Lighting",
        "Car Care & Exterior Accessories",
    ],
    "Pharmaceutical": [
        "Pain Relief & Fever Medication",
        "Cold, Cough & Allergy Care",
        "Digestive & Stomach Health",
        "Vitamins, Supplements & Tonics",
        "First Aid & Wound Care",
        "Prescription & Chronic Care",
    ],
    "Maternity Products": [
        "Pregnancy & Prenatal Care",
        "Maternity Wear & Nursing Bras",
        "Baby Diapers & Wipes",
        "Baby Feeding & Formula",
        "Baby Bath & Skincare",
        "Baby Clothing, Cots & Strollers",
    ],
    "Other (General Merchandise, Stationery & Gifts)": [
        "Stationery & Office Supplies",
        "Gift Items & Souvenirs",
        "Party & Event Supplies",
        "Home Decor & Wall Art",
        "Toys, Games & Sports",
        "Pet Supplies & Gardening",
    ],
}


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _seed_categories() -> None:
    op.execute("UPDATE categories SET is_active = FALSE")

    # Keep the existing business and assignment IDs for this unambiguous rename.
    op.execute(
        "UPDATE categories SET name = 'Digital Devices & Gadgets' "
        "WHERE name = 'Electronics & Gadgets'"
    )
    op.execute(
        "UPDATE categories "
        "SET name = 'Laptops & Desktop Computers', "
        "parent_id = (SELECT id FROM categories "
        "WHERE name = 'Digital Devices & Gadgets') "
        "WHERE name = 'Laptops & Computers'"
    )

    for parent_name, child_names in CATEGORY_TREE.items():
        parent_value = _literal(parent_name)
        op.execute(
            "INSERT INTO categories (name, parent_id, is_active) "
            f"VALUES ({parent_value}, NULL, TRUE) "
            "ON CONFLICT (name) DO UPDATE "
            "SET parent_id = NULL, is_active = TRUE"
        )
        for child_name in child_names:
            child_value = _literal(child_name)
            op.execute(
                "INSERT INTO categories (name, parent_id, is_active) "
                f"VALUES ({child_value}, "
                f"(SELECT id FROM categories WHERE name = {parent_value}), TRUE) "
                "ON CONFLICT (name) DO UPDATE "
                "SET parent_id = excluded.parent_id, is_active = TRUE"
            )


def upgrade() -> None:
    op.add_column(
        "categories",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_categories_is_active",
        "categories",
        ["is_active"],
        unique=False,
    )
    _seed_categories()


def downgrade() -> None:
    raise RuntimeError(
        "This migration archives legacy categories and updates the marketplace "
        "taxonomy. It cannot be safely downgraded without risking category data."
    )
