"""
Sentiment analysis service
"""
from typing import List, Dict
import logging
from textblob import TextBlob

from ports.repositories.blog_post_repository import BlogPostRepository
from domain.value_objects.sentiment import Sentiment, SentimentLabel
from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class SentimentService:
    """Service for sentiment analysis"""
    
    def __init__(self, repository: BlogPostRepository):
        self.repository = repository
    
    def analyze_post(self, post: BlogPost) -> Sentiment:
        """Analyze sentiment of a single post"""
        text = post.get_text_for_embedding()
        blob = TextBlob(text)
        
        polarity = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        
        return Sentiment.from_polarity(polarity, subjectivity)
    
    def analyze_all_posts(self) -> Dict:
        """Analyze sentiment across all posts"""
        all_posts = self.repository.find_all()
        
        if not all_posts:
            return {
                'average_polarity': 0,
                'average_subjectivity': 0,
                'overall_sentiment': SentimentLabel.NEUTRAL,
                'sentiment_distribution': {},
                'total_posts': 0,
                'post_sentiments': []
            }
        
        sentiments = []
        sentiment_counts = {label: 0 for label in SentimentLabel}
        
        for post in all_posts:
            sentiment = self.analyze_post(post)
            sentiments.append({
                'sentiment': sentiment,
                'post_title': post.title,
                'post_url': post.url
            })
            sentiment_counts[sentiment.label] += 1
        
        avg_polarity = sum(s['sentiment'].polarity for s in sentiments) / len(sentiments)
        avg_subjectivity = sum(s['sentiment'].subjectivity for s in sentiments) / len(sentiments)
        
        # Determine overall sentiment
        if avg_polarity > 0.1:
            overall_sentiment = SentimentLabel.POSITIVE
        elif avg_polarity < -0.1:
            overall_sentiment = SentimentLabel.NEGATIVE
        else:
            overall_sentiment = SentimentLabel.NEUTRAL
        
        return {
            'average_polarity': avg_polarity,
            'average_subjectivity': avg_subjectivity,
            'overall_sentiment': overall_sentiment,
            'sentiment_distribution': {k.value: v for k, v in sentiment_counts.items()},
            'total_posts': len(all_posts),
            'post_sentiments': sentiments
        }
    
    def get_sentiment_summary(self) -> str:
        """Get a human-readable sentiment summary"""
        analysis = self.analyze_all_posts()
        
        summary = f"""
Sentiment Analysis Summary:
- Overall Sentiment: {analysis['overall_sentiment'].value.upper()}
- Average Polarity: {analysis['average_polarity']:.2f} (range: -1 to 1)
- Average Subjectivity: {analysis['average_subjectivity']:.2f} (range: 0 to 1)
- Total Posts Analyzed: {analysis['total_posts']}

Sentiment Distribution:
- Positive: {analysis['sentiment_distribution'].get('positive', 0)} posts
- Neutral: {analysis['sentiment_distribution'].get('neutral', 0)} posts
- Negative: {analysis['sentiment_distribution'].get('negative', 0)} posts
"""
        return summary.strip()

