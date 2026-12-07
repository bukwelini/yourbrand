from pydantic import BaseModel


class NigeriaStateResponse(BaseModel):
    name: str
    cities: list[str]
