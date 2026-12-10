
from pydantic import BaseModel, Field, ConfigDict


class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    price: int = Field(gt=0)
    in_stock: int = Field(default=0, ge=0)
    category_id: int


class ProductUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    price: int = Field(gt=0)
    in_stock: int = Field(ge=0)
    category_id: int


class ProductPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    price: int | None = Field(default=None, gt=0)
    in_stock: int | None = Field(default=None, ge=0)
    category_id: int | None = Field(default=None, gt=0)


class ProductResponse(BaseModel):
    id: int
    name: str
    price: int
    in_stock: int
    category_id: int

    model_config = ConfigDict(from_attributes=True)


class ProductWithCategoryResponse(BaseModel):
    id: int
    name: str
    price: int
    in_stock: int
    category_name: str | None = None

    model_config = ConfigDict(from_attributes=True)
