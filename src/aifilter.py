from __future__ import annotations
from typing import TYPE_CHECKING
from src.newsfilter import NewsFilter
from src.gemini_handler import GeminiHandler
if TYPE_CHECKING:
    from bsky_post import BskyPost
    from src.config import Config


# AIFilter uses Google Gemini API to score article quality and relevance
class AIFilter(NewsFilter):
    def __init__(self, config: Config):
        super().__init__(config)
        self.ai = GeminiHandler(config)
    
    def filter(self, articles: list[BskyPost]) -> list[BskyPost]:
        """
        Filter articles using AI quality scoring.
        
        Articles are scored 0-1 where:
        - 1.0 = high quality, relevant local news to the Harrisburg, PA area and surrounding region
        - 0.5 = borderline quality and relevance
        - 0.0 = low quality, spam, not relevant
        
        Articles scoring above the quality threshold are kept.
        """
        if not self.ai.enabled:
            self.logger.warning("AI filter is disabled. Returning all articles unfiltered.")
            return articles
        
        # First, filter out duplicates and previously posted/excluded
        previously_posted = []
        for art in articles:
            if self.data.has_posted_article(art.link):
                previously_posted.append(art)

        previously_excluded = []
        for art in articles:
            if self.data.is_excluded(art.link):
                previously_excluded.append(art)

        to_remove = previously_excluded + previously_posted
        working_articles = [art for art in articles if art not in to_remove]
        
        self.logger.debug(f"Removed {len(previously_posted)} articles that were already posted and {len(previously_excluded)} articles that were previously excluded")
        
        # Score articles using AI
        quality_threshold = self.config.get_ai_filter_quality_threshold()
        scored_articles = []
        removed_articles = []
        
        for article in working_articles:
            score = self._score_article(article)
            if score == -1.0:
                self.logger.debug(f"AI Error, skipping for now.")
                #scored_articles.append(article)
            elif score >= quality_threshold:
                self.logger.debug(f"Article passed AI filter (score: {score:.2f}): {article.headline}")
                scored_articles.append(article)
            else:
                self.logger.debug(f"Article failed AI filter (score: {score:.2f}): {article.headline}")
                removed_articles.append(article)
                self.data.record_excluded_article(article.link)
        
        self.logger.info(f"AI filter results: {len(scored_articles)} articles kept, {len(removed_articles)} articles excluded")
        if removed_articles:
            self.logger.info(" The following articles were removed by AI filter:")
            for article in removed_articles:
                self.logger.info(f"   -  {article.headline} ({article.source_name})")
        
        return scored_articles
    
    def _score_article(self, article: BskyPost) -> float:
        """
        Score an article's quality and relevance (0.0-1.0).
        
        Returns a score between 0 and 1, where 1 is high quality local news.
        Returns 0.5 on error to allow the article through (fail-safe).
        """
        if not self.ai.enabled or self.ai.client is None:
            return -1.0

        prompt = self.config.get_ai_filter_prompt() + article.headline + " | " + article.description

        score = self.ai.send_prompt_and_get_response_text(prompt, False)

        if score == "":
            return -1.0

        try:
            score = float(score.strip())
            if score != -1.0:
                # Clamp to 0-1 range
                score = max(0.0, min(1.0, score))
            return score
        except ValueError:
            self.logger.warning(f"Could not parse AI score response: {score}")
            return -1.0
