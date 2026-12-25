"""
Theme value object
"""
from typing import List
from pydantic import BaseModel, Field, field_validator


class Theme(BaseModel):
    """Theme value object - immutable"""
    name: str = Field(..., min_length=1, description="Theme name")
    count: int = Field(default=0, ge=0, description="Number of posts with this theme")
    post_urls: List[str] = Field(default_factory=list, description="URLs of posts with this theme")
    
    @field_validator('name')
    @classmethod
    def normalize_name(cls, v: str) -> str:
        """Normalize theme name to lowercase"""
        return v.strip().lower()
    
    @field_validator('post_urls', mode='before')
    @classmethod
    def normalize_post_urls(cls, v):
        """Normalize post_urls to list"""
        if v is None:
            return []
        return v
    
    def __str__(self) -> str:
        return self.name
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Theme):
            return False
        return self.name.lower() == other.name.lower()
    
    def __hash__(self) -> int:
        return hash(self.name.lower())
    
    class Config:
        """Pydantic configuration"""
        frozen = True  # Immutable value object
        validate_assignment = True

