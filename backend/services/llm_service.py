"""
LLM Service for Translation using Ollama
"""
import httpx
from typing import List, Optional
import asyncio

from backend.utils.config import settings
from backend.utils.logger import logger


class LLMService:
    """Service for interacting with local LLM via Ollama"""
    
    def __init__(self, model: Optional[str] = None):
        self.base_url = settings.ollama_base_url
        self.model = model or settings.ollama_model
        self.timeout = settings.ollama_timeout
        self.temperature = settings.llm_temperature
        
    async def health_check(self) -> bool:
        """Check if Ollama is accessible"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/api/tags",
                    timeout=5.0
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            raise
    
    async def translate_text(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        context: Optional[List[str]] = None
    ) -> str:
        """
        Translate text using LLM
        
        Args:
            text: Text to translate
            source_lang: Source language code
            target_lang: Target language code
            context: Optional list of surrounding text for context
            
        Returns:
            Translated text
        """
        # Build prompt
        prompt = self._build_translation_prompt(
            text, source_lang, target_lang, context
        )
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "temperature": self.temperature,
                        "stream": False
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    translated = result.get("response", "").strip()
                    
                    # Clean up response (remove any markdown or extra formatting)
                    translated = self._clean_translation(translated)
                    
                    return translated
                else:
                    logger.error(f"Translation failed: {response.status_code}")
                    raise Exception(f"Translation failed: {response.text}")
                    
        except Exception as e:
            logger.error(f"Error during translation: {e}")
            raise
    
    async def translate_batch(
        self,
        texts: List[str],
        source_lang: str,
        target_lang: str
    ) -> List[str]:
        """
        Translate multiple texts in parallel
        
        Args:
            texts: List of texts to translate
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            List of translated texts
        """
        tasks = [
            self.translate_text(text, source_lang, target_lang)
            for text in texts
        ]
        
        return await asyncio.gather(*tasks)
    
    def _build_translation_prompt(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        context: Optional[List[str]] = None
    ) -> str:
        """Build translation prompt for LLM with Latin American Spanish support"""
        
        # Special handling for Spanish - prefer Latin American variant
        target_lang_display = target_lang
        if target_lang.lower() in ["spanish", "es", "español"]:
            target_lang_display = "Latin American Spanish"
        
        lang_names = {
            "en": "English",
            "es": "Spanish",
            "fr": "French",
            "de": "German",
            "it": "Italian",
            "pt": "Portuguese",
            "ru": "Russian",
            "zh": "Chinese",
            "ja": "Japanese",
            "ko": "Korean",
            "ar": "Arabic",
        }
        
        source_name = lang_names.get(source_lang, source_lang.upper())
        target_name = lang_names.get(target_lang, target_lang.upper())
        
        # Override target name if Spanish (use Latin American variant)
        if target_lang.lower() in ["spanish", "es", "español"]:
            target_name = "Latin American Spanish"
            
            # Add D&D/gaming terminology guide for Spanish
            prompt = f"""Translate from {source_name} to {target_name}.

CRITICAL RULES:
1. Provide ONLY the translation, absolutely no explanations or notes
2. Use standard Latin American Spanish (no 'vos' forms - use 'tú')
3. Do NOT add words that aren't in the original
4. Maintain exact meaning without interpretation

ABILITY SCORES (Always translate):
- "STRENGTH" → "FUERZA"
- "DEXTERITY" → "DESTREZA"
- "CONSTITUTION" → "CONSTITUCIÓN"
- "INTELLIGENCE" → "INTELIGENCIA"
- "WISDOM" → "SABIDURÍA"
- "CHARISMA" → "CARISMA"

GAMING TERMINOLOGY (D&D/RPG):
- "proficiency" → "competencia" or "dominio"
- "skill" → "habilidad" (never use "destreza" for this)
- "feat" → "dote" or "talento"
- "Hit Points" → "Puntos de Golpe" or "Puntos de Vida"
- "character level" → "nivel de personaje"
- "skilled" → "hábil" or "competente"
- "tough" → "resistente" or "fuerte"
- "modifier" → "modificador"
- "score" → "puntuación" or "valor"
- "saving throw" → "tirada de salvación"
- "armor class" → "clase de armadura"
- "speed" → "velocidad"
- "size" → "tamaño"
- "weapon attacks" → "ataques con arma"
- "spellcasting" → "lanzamiento de hechizos"

Text to translate:
{text}

Translation:"""
        else:
            prompt = f"""Translate from {source_name} to {target_name}.

IMPORTANT:
- Provide ONLY the translation, no explanations
- Maintain original tone and style
- Keep proper nouns unless commonly translated

Text to translate:
{text}

Translation:"""

        return prompt
    
    def _clean_translation(self, text: str) -> str:
        """Clean up LLM response"""
        # Remove common unwanted prefixes
        prefixes_to_remove = [
            "Translation:",
            "Here is the translation:",
            "The translation is:",
            "Translated text:",
            "Spanish translation:",
            "Translation to Spanish:",
        ]
        
        for prefix in prefixes_to_remove:
            if text.lower().startswith(prefix.lower()):
                text = text[len(prefix):].strip()
        
        # Remove markdown code blocks
        if text.startswith("```") and text.endswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])
        
        # Remove quotes if the entire text is quoted
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        if text.startswith("'") and text.endswith("'"):
            text = text[1:-1]
        
        # Clean up any control characters or problematic unicode
        text = text.replace('\x00', '')  # Remove null bytes
        text = text.replace('\ufffd', '')  # Remove replacement characters
        
        return text.strip()
        
        return text.strip()
    
    async def check_model_loaded(self) -> bool:
        """Check if the configured model is available"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code == 200:
                    models = response.json().get("models", [])
                    model_names = [m.get("name") for m in models]
                    return self.model in model_names
                return False
        except Exception as e:
            logger.error(f"Failed to check model: {e}")
            return False
