from __future__ import annotations
from google import genai
from typing import TYPE_CHECKING
from src.gemini_handler import GeminiHandler
if TYPE_CHECKING:
    from src.config import Config
    from src.bsky_post import BskyPost


# Summarizer uses google GenAI to summarize a news article
class Summarizer:
    def __init__(self, config: Config):
        """Initialize Summarizer with Gemini API. Disables if API key is not configured."""
        self.config = config
        self.logger = config.get_logger()
        self.ai = GeminiHandler(config)
        self.prompt = self.config.get_ai_summary_prompt()

    def summarize(self, post: BskyPost) -> str:
        """Summarize an article using Gemini API. Returns empty string if disabled or on error."""

        post_text = post.description
        if post.post_text:
            post_text = max([post.description, str(post.post_text)], key=len)

        prompt = self.prompt + post.headline + " | " + post_text

        return self.ai.send_prompt_and_get_response_text(prompt, True)
    
    def is_enabled(self) -> bool:
        """Return whether AI summarization is enabled."""
        return self.ai.enabled

