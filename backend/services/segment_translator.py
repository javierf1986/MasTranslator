"""
Segment-Aware Translation Service
Translates text while preserving style boundaries
"""
from typing import List, Tuple
import json
from backend.services.llm_service import LLMService
from backend.services.style_handler import StyledSegment
from backend.utils.logger import logger


class SegmentTranslator:
    """Handles translation of styled text segments"""
    
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service
    
    async def translate_segments(
        self,
        segments: List[StyledSegment],
        source_lang: str,
        target_lang: str
    ) -> List[str]:
        """
        Translate text segments while preserving structure.
        
        Args:
            segments: List of styled text segments
            source_lang: Source language
            target_lang: Target language
            
        Returns:
            List of translated strings (one per segment)
        """
        if not segments:
            return []
        
        # Build structured prompt
        prompt = self._build_segment_prompt(segments, source_lang, target_lang)
        
        try:
            response = await self.llm.translate_text(
                prompt,
                source_lang=source_lang,
                target_lang=target_lang
            )
            
            # Parse response to extract segments
            translated_segments = self._parse_segment_response(response, len(segments))
            
            if len(translated_segments) != len(segments):
                logger.warning(
                    f"Segment count mismatch: expected {len(segments)}, "
                    f"got {len(translated_segments)}. Falling back to whole text translation."
                )
                # Fallback: translate entire text as one piece
                whole_text = " ".join(seg.text for seg in segments)
                whole_translation = await self.llm.translate_text(
                    whole_text,
                    source_lang=source_lang,
                    target_lang=target_lang
                )
                # Split proportionally
                return self._split_proportionally(whole_translation, segments)
            
            return translated_segments
            
        except Exception as e:
            logger.error(f"Segment translation failed: {e}")
            # Fallback to simple translation
            whole_text = " ".join(seg.text for seg in segments)
            whole_translation = await self.llm.translate_text(
                whole_text,
                source_lang=source_lang,
                target_lang=target_lang
            )
            return self._split_proportionally(whole_translation, segments)
    
    def _build_segment_prompt(
        self,
        segments: List[StyledSegment],
        source_lang: str,
        target_lang: str
    ) -> str:
        """Build prompt that preserves segment structure"""
        
        # Create numbered list of segments
        segment_list = []
        for i, seg in enumerate(segments, 1):
            # Identify segment type by font size/style
            if seg.font_size > 10 or seg.is_bold:
                seg_type = "TITLE/LABEL"
            else:
                seg_type = "CONTENT"
            
            segment_list.append(f"{i}. [{seg_type}] {seg.text}")
        
        prompt = f"""Translate these {len(segments)} text segments from {source_lang} to {target_lang}.
CRITICAL: Return EXACTLY {len(segments)} lines, one translation per line, in the same order.

Original segments:
{chr(10).join(segment_list)}

Respond with {len(segments)} lines only, no numbering, no labels:"""
        
        return prompt
    
    def _parse_segment_response(self, response: str, expected_count: int) -> List[str]:
        """Parse LLM response into individual segments"""
        
        lines = response.strip().split('\n')
        
        # Clean up lines
        cleaned = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Remove numbering if present (1., 1), [1], etc.)
            import re
            line = re.sub(r'^\d+[\.\)]\s*', '', line)
            line = re.sub(r'^\[\d+\]\s*', '', line)
            
            # Remove type labels if present
            line = re.sub(r'^\[TITLE/LABEL\]\s*', '', line)
            line = re.sub(r'^\[CONTENT\]\s*', '', line)
            
            cleaned.append(line)
        
        return cleaned[:expected_count]  # Take only expected count
    
    def _split_proportionally(
        self,
        translated_text: str,
        original_segments: List[StyledSegment]
    ) -> List[str]:
        """Split translation proportionally to original segments, respecting word boundaries"""
        
        total_orig_len = sum(len(seg.text) for seg in original_segments)
        if total_orig_len == 0:
            # Equal distribution by words
            words = translated_text.split()
            words_per_seg = max(1, len(words) // len(original_segments))
            result = []
            for i in range(len(original_segments)):
                if i == len(original_segments) - 1:
                    result.append(' '.join(words[i*words_per_seg:]))
                else:
                    result.append(' '.join(words[i*words_per_seg:(i+1)*words_per_seg]))
            return result
        
        result = []
        words = translated_text.split()
        word_idx = 0
        
        for i, seg in enumerate(original_segments):
            if i == len(original_segments) - 1:
                # Last segment gets all remaining words
                result.append(' '.join(words[word_idx:]))
            else:
                # Calculate proportional number of words (not characters!)
                proportion = len(seg.text) / total_orig_len
                num_words = max(1, int(len(words) * proportion))
                
                # Don't exceed available words
                num_words = min(num_words, len(words) - word_idx)
                
                result.append(' '.join(words[word_idx:word_idx + num_words]))
                word_idx += num_words
        
        return result
