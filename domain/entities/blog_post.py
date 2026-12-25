"""
BlogPost entity - Core domain entity
"""
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator


class BlogPost(BaseModel):
    """Blog post entity with Pydantic validation"""
    title: str = Field(..., min_length=1, description="Post title")
    url: str = Field(..., description="Post URL")
    content: str = Field(default="", description="Post content")
    page_number: int = Field(..., ge=1, description="Page number where post appears")
    date: Optional[str] = Field(None, description="Post publication date")
    raw_html: Optional[str] = Field(None, description="Raw HTML content")
    themes: List[str] = Field(default_factory=list, description="Extracted themes")
    sentiment: Optional[dict] = Field(None, description="Sentiment analysis data")
    
    @field_validator('url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate URL format"""
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')
        return v
    
    @field_validator('themes', mode='before')
    @classmethod
    def normalize_themes(cls, v):
        """Normalize themes to list"""
        if v is None:
            return []
        return v
    
    @model_validator(mode='after')
    def validate_post(self):
        """Additional validation after model creation"""
        if not self.title.strip():
            raise ValueError('Title cannot be empty')
        return self
    
    def add_theme(self, theme: str) -> None:
        """Add a theme to the post"""
        if theme and theme not in self.themes:
            self.themes.append(theme)
    
    def has_theme(self, theme: str) -> bool:
        """Check if post has a specific theme"""
        return theme.lower() in [t.lower() for t in self.themes]
    
    def get_text_for_embedding(self) -> str:
        """Get text representation for embedding"""
        return f"{self.title} {self.content}"
    
    class Config:
        """Pydantic configuration"""
        frozen = False  # Allow mutation for adding themes
        validate_assignment = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

