"""Data Product contracts."""

from pydantic import BaseModel, Field


class Attribute(BaseModel):
    name: str
    business_term: str = ""
    data_type: str = "string"
    nullable: bool = True
    description: str = ""


class DataProduct(BaseModel):
    id: str
    name: str
    domain: str
    layer: str = "gold"
    description: str = ""
    owner: str = ""
    certification: str = "draft"
    attributes: list[Attribute] = Field(default_factory=list)
    use_cases: list[str] = Field(default_factory=list)
    version: str = "0.1.0"
