from __future__ import annotations
from typing import TYPE_CHECKING
from google import genai
if TYPE_CHECKING:
    from src.config import Config

class GeminiHandler():
    def __init__(self, config: Config):
        self.config = config
        self.logger = config.logger
        self.high_complexity_model = config.get_high_complexity_model()
        self.low_complexity_model = config.get_low_complexity_model()
        self.failover_model = config.get_failover_model()
        self.client: genai.Client | None = None
        self.enabled = False
        self._initialize_client()

    def _initialize_client(self) -> None:
        api_key = self.config.get_gemini_api_key()

        if not api_key or api_key == "your-api-key-here":
            self.logger.warning("Gemini API key not configured. AI functions disabled.")
            return
        
        try:
            self.client = genai.Client(api_key=api_key)
            # Test the API key with a simple call
            self.client.models.list()
            self.enabled = True
            self.logger.info("   Gemini API initialized successfully. AI functions enabled.")
        except Exception as e:
            self.logger.warning(f"Error initializing Gemini API: {e}. AI functions disabled.")

    def _send_prompt(self, prompt: str, high_complexity: bool) -> genai.types.GenerateContentResponse | None:
        if not self.enabled or self.client is None:
            self.logger.warning("Trying to prompt AI but it is not yet initialized.")
            return None
        
        response = None

        if high_complexity:
            model = self.high_complexity_model
        else:
            model = self.low_complexity_model

        try:
            response = self.client.models.generate_content(
                model=model,
                contents=prompt
            )

        except Exception as e:
            self.logger.error(f"Error sending prompt: {e} ({model})")

            if high_complexity:
                model = self.low_complexity_model
            else:
                model = self.failover_model

                try:
                    response = self.client.models.generate_content(
                        model=model,
                        contents=prompt
                    )

                except Exception as e:
                    self.logger.error(f"Error sending prompt: {e} ({model})")

                    if high_complexity:
                        model = self.failover_model
                    else:
                        return None

                    try:
                        response = self.client.models.generate_content(
                            model=model,
                            contents=prompt
                        )

                    except Exception as e:
                        self.logger.error(f"Error sending prompt: {e} ({model})")
                        return None

        return response
    
    def send_prompt_and_get_response_text(self, prompt: str, high_complexity: bool ) -> str:
        response = self._send_prompt(prompt, high_complexity)

        if response and response.text:
            self.logger.debug(f"Prompt: {prompt}")
            self.logger.debug(f"Response: {response.text}")
            return response.text

        return ""
    