from fastapi import APIRouter

from app.api.v1.endpoints import (
    analytics,
    auth,
    businesses,
    categories,
    listings,
    locations,
    products,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(
    businesses.router, prefix="/businesses", tags=["businesses"]
)
api_router.include_router(
    categories.router, prefix="/categories", tags=["categories"]
)
api_router.include_router(products.router, prefix="/products", tags=["products"])
api_router.include_router(locations.router, prefix="/locations", tags=["locations"])
api_router.include_router(listings.router, prefix="/listings", tags=["listings"])
api_router.include_router(
    analytics.router, prefix="/analytics", tags=["analytics"]
)
