"""
Service for extracting key words and phrases from transcript.
"""
import logging
from typing import List, Dict, Any
from collections import Counter
import re

logger = logging.getLogger(__name__)


class ExtractService:
    """Extract key words and phrases for sign language translation."""
    
    def __init__(self):
        self.nlp = None
        self._load_spacy()
    
    def _load_spacy(self):
        """Load spaCy model if available, otherwise use simple extraction."""
        try:
            import spacy
            try:
                self.nlp = spacy.load("en_core_web_sm")
                logger.info("spaCy model loaded successfully")
            except OSError:
                logger.warning("spaCy model 'en_core_web_sm' not found. Using simple extraction.")
                self.nlp = None
        except ImportError:
            logger.warning("spaCy not available. Using simple extraction.")
            self.nlp = None
    
    def extract_key_units(self, transcript: str, max_units: int = 30) -> List[Dict[str, Any]]:
        """
        Extract ranked key words and phrases from transcript.
        
        Returns:
            [
                {"text": "machine learning", "importance": 0.93, "type": "phrase"},
                {"text": "train model", "importance": 0.88, "type": "phrase"},
                ...
            ]
        """
        if self.nlp:
            return self._extract_with_spacy(transcript, max_units)
        else:
            return self._extract_simple(transcript, max_units)
    
    def _extract_with_spacy(self, transcript: str, max_units: int) -> List[Dict[str, Any]]:
        """Extract using spaCy NLP."""
        from sklearn.feature_extraction.text import TfidfVectorizer
        
        doc = self.nlp(transcript)
        
        # Extract noun chunks (phrases)
        chunks = []
        for chunk in doc.noun_chunks:
            text = chunk.text.lower().strip()
            if len(text.split()) <= 3 and len(text) > 2:
                chunks.append(text)
        
        # Extract important single words (NOUN, VERB, ADJ)
        words = []
        for token in doc:
            if token.pos_ in ["NOUN", "VERB", "ADJ"] and not token.is_stop:
                text = token.text.lower().strip()
                if len(text) > 2:
                    words.append(text)
        
        # Combine and count frequency
        all_units = chunks + words
        unit_counts = Counter(all_units)
        
        # Calculate TF-IDF scores for ranking
        if len(all_units) > 0:
            try:
                vectorizer = TfidfVectorizer(max_features=max_units * 2, ngram_range=(1, 3))
                tfidf_matrix = vectorizer.fit_transform([transcript])
                feature_names = vectorizer.get_feature_names_out()
                scores = tfidf_matrix.toarray()[0]
                
                # Create scored units
                tfidf_dict = {name: score for name, score in zip(feature_names, scores)}
            except:
                tfidf_dict = {}
        else:
            tfidf_dict = {}
        
        # Build result list
        key_units = []
        seen = set()
        
        for unit, freq in unit_counts.most_common(max_units * 2):
            if unit in seen:
                continue
            seen.add(unit)
            
            # Determine type
            unit_type = "phrase" if len(unit.split()) > 1 else "word"
            
            # Get importance score (combine frequency and TF-IDF)
            tfidf_score = tfidf_dict.get(unit, 0.0)
            freq_score = min(freq / 10.0, 1.0)
            importance = (tfidf_score * 0.7 + freq_score * 0.3)
            
            key_units.append({
                "text": unit,
                "importance": round(importance, 3),
                "type": unit_type
            })
        
        # Sort by importance and return top N
        key_units.sort(key=lambda x: x["importance"], reverse=True)
        return key_units[:max_units]
    
    def _extract_simple(self, transcript: str, max_units: int) -> List[Dict[str, Any]]:
        """Simple extraction without NLP (fallback)."""
        from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
        
        # Clean and tokenize
        text = transcript.lower()
        text = re.sub(r'[^a-z\s]', ' ', text)
        words = text.split()
        
        # Remove stop words and short words
        filtered_words = [w for w in words if w not in ENGLISH_STOP_WORDS and len(w) > 2]
        
        # Extract bigrams and trigrams
        bigrams = [f"{filtered_words[i]} {filtered_words[i+1]}" 
                   for i in range(len(filtered_words)-1)]
        trigrams = [f"{filtered_words[i]} {filtered_words[i+1]} {filtered_words[i+2]}" 
                    for i in range(len(filtered_words)-2)]
        
        # Combine all units
        all_units = filtered_words + bigrams + trigrams
        
        # Count frequency
        unit_counts = Counter(all_units)
        
        # Calculate TF-IDF
        try:
            vectorizer = TfidfVectorizer(max_features=max_units * 2, 
                                        ngram_range=(1, 3),
                                        stop_words='english')
            tfidf_matrix = vectorizer.fit_transform([transcript])
            feature_names = vectorizer.get_feature_names_out()
            scores = tfidf_matrix.toarray()[0]
            
            tfidf_dict = {name: score for name, score in zip(feature_names, scores)}
        except:
            tfidf_dict = {}
        
        # Build result
        key_units = []
        seen = set()
        
        for unit, freq in unit_counts.most_common(max_units * 2):
            if unit in seen or len(unit) < 3:
                continue
            seen.add(unit)
            
            unit_type = "phrase" if " " in unit else "word"
            tfidf_score = tfidf_dict.get(unit, 0.0)
            freq_score = min(freq / 10.0, 1.0)
            importance = (tfidf_score * 0.7 + freq_score * 0.3)
            
            key_units.append({
                "text": unit,
                "importance": round(importance, 3),
                "type": unit_type
            })
        
        key_units.sort(key=lambda x: x["importance"], reverse=True)
        return key_units[:max_units]
