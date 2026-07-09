from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any

VALID_STATUSES = {"AVAILABLE", "OUT_OF_STOCK"}


class MenuItemBase(BaseModel):
    dish_code: str = Field(..., min_length=1, max_length=50)
    dish_name: str = Field(..., min_length=1, max_length=100)
    calorie_count: int = Field(..., gt=0)
    price: float = Field(..., gt=0)
    status: str = Field(default="AVAILABLE")

    @field_validator("dish_name")
    @classmethod
    def dish_name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("dish_name không được để rỗng")
        return v

    @field_validator("status")
    @classmethod
    def status_must_be_valid(cls, v: str) -> str:
        if v not in VALID_STATUSES:
            raise ValueError(f"status phải là một trong {sorted(VALID_STATUSES)}")
        return v


class MenuItemCreate(MenuItemBase):
    pass


class MenuItemUpdate(BaseModel):

    dish_code: Optional[str] = Field(None, min_length=1, max_length=50)
    dish_name: Optional[str] = Field(None, min_length=1, max_length=100)
    calorie_count: Optional[int] = Field(None, gt=0)
    price: Optional[float] = Field(None, gt=0)
    status: Optional[str] = None

    @field_validator("dish_name")
    @classmethod
    def dish_name_not_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("dish_name không được để rỗng")
        return v

    @field_validator("status")
    @classmethod
    def status_must_be_valid(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_STATUSES:
            raise ValueError(f"status phải là một trong {sorted(VALID_STATUSES)}")
        return v


class MenuItemResponse(MenuItemBase):

    id: int
    model_config = {"from_attributes": True}


class ApiResponse(BaseModel):

    statusCode: int
    message: str
    error: Optional[str] = None
    data: Optional[Any] = None
    path: str
    timestamp: str
