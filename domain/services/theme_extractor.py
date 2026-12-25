"""
Theme extraction domain service
"""
from typing import List
from domain.entities.blog_post import BlogPost

# Common themes to look for (English and Turkish)
COMMON_THEMES = [
    # English themes
    'separation', 'loneliness', 'connection', 'love', 'loss',
    'identity', 'growth', 'change', 'memory', 'time',
    'family', 'friendship', 'self-discovery', 'healing',
    'hope', 'despair', 'journey', 'reflection', 'wisdom',
    # Turkish translations
    'ayrılık', 'ayrılıklar', 'yalnızlık', 'bağlantı', 'aşk', 'sevgi', 'sevmek', 'kayıp',
    'kimlik', 'büyüme', 'değişim', 'hafıza', 'unutmak', 'zaman',
    'aile', 'arkadaşlık', 'kendini keşfetme', 'iyileşme',
    'umut', 'umutsuzluk', 'yolculuk', 'düşünme', 'refleksiyon', 'bilgelik',
    # Additional Turkish words from the blog
    'dertler', 'günler', 'duygular', 'hüzün', 'acı', 'mutluluk'
]


class ThemeExtractor:
    """Domain service for extracting themes from blog posts"""
    
    @staticmethod
    def extract_themes(post: BlogPost) -> List[str]:
        """Extract themes from a blog post"""
        text = post.get_text_for_embedding().lower()
        found_themes = []
        
        for theme in COMMON_THEMES:
            if theme in text:
                found_themes.append(theme)
                post.add_theme(theme)
        
        return found_themes
    
    @staticmethod
    def has_strong_theme(post: BlogPost, theme: str) -> bool:
        """Check if a post has a strong presence of a theme"""
        text = post.get_text_for_embedding().lower()
        theme_lower = theme.lower()
        
        # Count occurrences
        count = text.count(theme_lower)
        
        # Consider it strong if it appears multiple times or in title
        return count >= 2 or theme_lower in post.title.lower()

