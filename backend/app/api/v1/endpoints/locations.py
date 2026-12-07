from fastapi import APIRouter

from app.data.nigeria_locations import NIGERIA_LOCATIONS
from app.schemas.location import NigeriaStateResponse

router = APIRouter()


@router.get("/nigeria", response_model=list[NigeriaStateResponse])
def list_nigeria_locations() -> list[NigeriaStateResponse]:
    return [
        NigeriaStateResponse(name=state, cities=list(cities))
        for state, cities in NIGERIA_LOCATIONS.items()
    ]
