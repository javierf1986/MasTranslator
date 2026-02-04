"""
Synonym Replacement Service
Uses LLM to shorten translations when they don't fit in containers
"""
from typing import Optional
from backend.services.translation_service import TranslationService
from backend.utils.logger import logger


class SynonymReplacementService:
    """Service to shorten translations using synonyms when needed"""
    
    def __init__(self, translation_service: TranslationService):
        self.translation_service = translation_service
        self.max_attempts = 3
    
    def shorten_translation(
        self,
        original_text: str,
        translated_text: str,
        target_length: int,
        target_language: str
    ) -> Optional[str]:
        """
        Request a shorter translation using synonyms or rephrasing.
        
        Args:
            original_text: Original source text
            translated_text: Current translation that's too long
            target_length: Maximum character length needed
            target_language: Target language code
            
        Returns:
            Shortened translation or None if failed
        """
        current_length = len(translated_text)
        
        if current_length <= target_length:
            return translated_text
        
        logger.info(
            f"Attempting to shorten translation from {current_length} to {target_length} chars"
        )
        
        # Create a specific prompt for shortening
        shortening_prompt = f"""You are a translation optimizer. Your task is to provide a SHORTER translation that fits within character constraints while preserving meaning.

Original text ({len(original_text)} chars): "{original_text}"
Current translation ({current_length} chars): "{translated_text}"
Target language: {target_language}
Maximum allowed length: {target_length} characters

Please provide a shorter translation by:
1. Using shorter synonyms
2. Using abbreviations if appropriate
3. Simplifying phrases
4. Removing unnecessary words

CRITICAL: Your response must be EXACTLY {target_length} characters or less.
Provide ONLY the shortened translation, no explanations."""

        for attempt in range(self.max_attempts):
            try:
                # Use the translation service's LLM to generate shorter version
                response = self.translation_service.llm_client.generate(
                    prompt=shortening_prompt,
                    max_tokens=target_length * 2  # Give room for response
                )
                
                shortened = response.strip()
                
                # Verify it's actually shorter
                if len(shortened) <= target_length:
                    logger.info(
                        f"Successfully shortened translation: {current_length} → {len(shortened)} chars"
                    )
                    return shortened
                else:
                    logger.warning(
                        f"Attempt {attempt + 1}: Still too long ({len(shortened)} chars)"
                    )
                    # Update the prompt to be more forceful
                    shortening_prompt += f"\n\nPrevious attempt was still too long ({len(shortened)} chars). Try harder to shorten it!"
            
            except Exception as e:
                logger.error(f"Failed to generate shorter translation (attempt {attempt + 1}): {e}")
                continue
        
        logger.warning(f"Could not shorten translation after {self.max_attempts} attempts")
        return None
    
    def fit_translation_to_container(
        self,
        original_text: str,
        translated_text: str,
        max_chars_per_line: int,
        max_lines: int,
        target_language: str
    ) -> str:
        """
        Fit translation to container constraints by shortening if needed.
        
        Args:
            original_text: Original source text
            translated_text: Translated text
            max_chars_per_line: Maximum characters per line
            max_lines: Maximum number of lines
            target_language: Target language code
            
        Returns:
            Translation that fits (shortened if necessary) or original translation
        """
        # Calculate total available characters
        total_available = max_chars_per_line * max_lines
        
        # Try to fit the translation
        if len(translated_text) <= total_available:
            return translated_text
        
        # Need to shorten
        logger.info(
            f"Translation too long ({len(translated_text)} chars) for container "
            f"({max_chars_per_line} chars/line × {max_lines} lines = {total_available} chars)"
        )
        
        # Request shortened version
        shortened = self.shorten_translation(
            original_text,
            translated_text,
            total_available,
            target_language
        )
        
        if shortened:
            return shortened
        else:
            # Fallback: truncate with ellipsis
            logger.warning("Using truncation fallback")
            return translated_text[:total_available - 3] + "..."
