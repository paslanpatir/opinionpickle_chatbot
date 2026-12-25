"""
Sentiment value object
"""
from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator


class SentimentLabel(str, Enum):
    """Sentiment labels"""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class Sentiment(BaseModel):
    """Sentiment value object - immutable"""
    polarity: float = Field(..., ge=-1.0, le=1.0, description="Sentiment polarity (-1 to 1)")
    subjectivity: float = Field(..., ge=0.0, le=1.0, description="Subjectivity score (0 to 1)")
    label: SentimentLabel = Field(..., description="Sentiment label")
    
    @field_validator('polarity', 'subjectivity')
    @classmethod
    def validate_range(cls, v: float) -> float:
        """Validate polarity and subjectivity are in valid range"""
        if isinstance(v, (int, float)):
            return float(v)
        return v
    
    @classmethod
    def from_polarity(cls, polarity: float, subjectivity: float = 0.5) -> 'Sentiment':
        """Create sentiment from polarity value"""
        # Validate ranges
        polarity = max(-1.0, min(1.0, float(polarity)))
        subjectivity = max(0.0, min(1.0, float(subjectivity)))
        
        # Determine label
        if polarity > 0.1:
            label = SentimentLabel.POSITIVE
        elif polarity < -0.1:
            label = SentimentLabel.NEGATIVE
        else:
            label = SentimentLabel.NEUTRAL
        
        return cls(polarity=polarity, subjectivity=subjectivity, label=label)
    
    @model_validator(mode='after')
    def validate_sentiment(self):
        """Validate sentiment consistency"""
        # Ensure label matches polarity
        if self.polarity > 0.1 and self.label != SentimentLabel.POSITIVE:
            self.label = SentimentLabel.POSITIVE
        elif self.polarity < -0.1 and self.label != SentimentLabel.NEGATIVE:
            self.label = SentimentLabel.NEGATIVE
        elif -0.1 <= self.polarity <= 0.1 and self.label != SentimentLabel.NEUTRAL:
            self.label = SentimentLabel.NEUTRAL
        return self
    
    def __str__(self) -> str:
        return f"{self.label.value} (polarity: {self.polarity:.2f})"
    
    class Config:
        """Pydantic configuration"""
        frozen = True  # Immutable value object
        validate_assignment = True
        use_enum_values = True

