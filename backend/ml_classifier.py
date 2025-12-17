"""
Machine Learning Module for Opportunity Connect
Provides ML-based filtering, classification, and recommendation capabilities.
"""
import re
import json
import pickle
import os
from typing import List, Dict, Any, Tuple, Optional
from collections import Counter

# Try to import ML libraries
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, classification_report
    import numpy as np
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("⚠️ scikit-learn not installed. Using rule-based classification only.")


class TextPreprocessor:
    """Preprocess text for ML models."""
    
    STOP_WORDS = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
        'this', 'that', 'these', 'those', 'it', 'its', 'they', 'them', 'their',
        'we', 'us', 'our', 'you', 'your', 'i', 'me', 'my'
    }
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        text = text.lower()
        text = re.sub(r'http\S+|www\S+', '', text)
        text = re.sub(r'\S+@\S+', '', text)
        text = re.sub(r'[^a-zA-Z\s]', ' ', text)
        text = ' '.join(text.split())
        return text
    
    @classmethod
    def tokenize(cls, text: str) -> List[str]:
        """Tokenize and filter text."""
        cleaned = cls.clean_text(text)
        tokens = cleaned.split()
        return [t for t in tokens if t not in cls.STOP_WORDS and len(t) > 2]
    
    @classmethod
    def preprocess(cls, text: str) -> str:
        """Full preprocessing pipeline."""
        return ' '.join(cls.tokenize(text))


class RelevanceClassifier:
    """Classifies whether content is relevant for refugees."""
    
    POSITIVE_KEYWORDS = {
        'high': ['refugee', 'asylum', 'immigrant', 'newcomer', 'resettlement', 'unhcr'],
        'medium': ['job', 'employment', 'scholarship', 'education', 'training', 'internship', 'mentorship'],
        'low': ['opportunity', 'apply', 'free', 'assistance', 'support']
    }
    
    NEGATIVE_KEYWORDS = ['login', 'password', 'cookie', 'privacy policy', 'subscribe', 'donate', 'advertisement']
    
    def __init__(self, model_path: str = None):
        self.model = None
        self.vectorizer = None
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
    
    def _keyword_score(self, text: str) -> float:
        """Calculate keyword-based relevance score."""
        text_lower = text.lower()
        score = 0.0
        
        for kw in self.POSITIVE_KEYWORDS['high']:
            if kw in text_lower: score += 3.0
        for kw in self.POSITIVE_KEYWORDS['medium']:
            if kw in text_lower: score += 1.5
        for kw in self.POSITIVE_KEYWORDS['low']:
            if kw in text_lower: score += 0.5
        for kw in self.NEGATIVE_KEYWORDS:
            if kw in text_lower: score -= 2.0
        
        return score
    
    def predict(self, text: str) -> Tuple[bool, float]:
        """Predict relevance. Returns (is_relevant, confidence)."""
        score = self._keyword_score(text)
        confidence = min(max((score + 5) / 15, 0), 1)
        
        if self.model and self.vectorizer and ML_AVAILABLE:
            try:
                X = self.vectorizer.transform([TextPreprocessor.preprocess(text)])
                ml_prob = self.model.predict_proba(X)[0][1]
                confidence = 0.6 * ml_prob + 0.4 * confidence
            except Exception:
                pass
        
        return confidence >= 0.5, round(confidence, 3)
    
    def train(self, texts: List[str], labels: List[int], save_path: str = None):
        """Train classifier on labeled data."""
        if not ML_AVAILABLE:
            print("[ERROR] scikit-learn required for training")
            return
        
        processed = [TextPreprocessor.preprocess(t) for t in texts]
        self.vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2))
        X = self.vectorizer.fit_transform(processed)
        
        X_train, X_test, y_train, y_test = train_test_split(X, labels, test_size=0.2)
        self.model = LogisticRegression(max_iter=1000)
        self.model.fit(X_train, y_train)
        
        accuracy = accuracy_score(y_test, self.model.predict(X_test))
        print(f"[OK] Trained. Accuracy: {accuracy:.2%}")
        
        if save_path:
            self.save_model(save_path)
        return accuracy
    
    def save_model(self, path: str):
        with open(path, 'wb') as f:
            pickle.dump({'model': self.model, 'vectorizer': self.vectorizer}, f)
    
    def load_model(self, path: str):
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.model, self.vectorizer = data['model'], data['vectorizer']


class CategoryClassifier:
    """Classifies opportunities into categories."""
    
    CATEGORIES = {
        'job': ['job', 'employment', 'work', 'career', 'hiring', 'salary'],
        'education': ['education', 'school', 'university', 'college', 'course', 'degree'],
        'scholarship': ['scholarship', 'grant', 'funding', 'financial aid', 'fellowship'],
        'training': ['training', 'workshop', 'bootcamp', 'certification', 'program'],
        'internship': ['internship', 'intern', 'apprentice', 'entry-level'],
        'mentorship': ['mentor', 'mentorship', 'coaching', 'guidance', 'networking'],
        'housing': ['housing', 'apartment', 'shelter', 'accommodation', 'rent'],
        'legal': ['legal', 'asylum', 'immigration', 'visa', 'lawyer', 'citizenship'],
        'healthcare': ['health', 'medical', 'doctor', 'clinic', 'insurance', 'mental health'],
        'language': ['language', 'english', 'esl', 'translation', 'literacy']
    }
    
    def predict(self, text: str) -> Tuple[str, float]:
        """Predict category. Returns (category, confidence)."""
        text_lower = text.lower()
        scores = {cat: sum(1 for kw in kws if kw in text_lower) for cat, kws in self.CATEGORIES.items()}
        
        if not any(scores.values()):
            return 'general', 0.5
        
        best = max(scores, key=scores.get)
        confidence = scores[best] / sum(scores.values())
        return best, round(confidence, 3)
    
    def predict_multi(self, text: str, top_n: int = 3) -> List[Tuple[str, float]]:
        """Predict multiple categories."""
        text_lower = text.lower()
        scores = {cat: sum(1 for kw in kws if kw in text_lower) for cat, kws in self.CATEGORIES.items() if any(kw in text_lower for kw in kws)}
        
        if not scores:
            return [('general', 0.5)]
        
        total = sum(scores.values())
        return [(cat, round(s/total, 3)) for cat, s in sorted(scores.items(), key=lambda x: -x[1])][:top_n]


class RecommendationEngine:
    """Recommends opportunities based on user preferences."""
    
    def __init__(self):
        self.classifier = CategoryClassifier()
    
    def score_opportunity(self, opportunity: Dict, user_prefs: List[str]) -> float:
        """Score opportunity for user."""
        text = f"{opportunity.get('title', '')} {opportunity.get('description', '')}"
        categories = self.classifier.predict_multi(text)
        
        score = 0.0
        for pref in user_prefs:
            pref_lower = pref.lower()
            for cat, cat_score in categories:
                if pref_lower in cat or cat in pref_lower:
                    score += cat_score * 0.5
            if pref_lower in opportunity.get('title', '').lower():
                score += 0.3
        
        return min(score + 0.1, 1.0)
    
    def rank_opportunities(self, opportunities: List[Dict], user_prefs: List[str], limit: int = 20) -> List[Dict]:
        """Rank opportunities for user."""
        scored = []
        for opp in opportunities:
            opp_copy = opp.copy()
            opp_copy['recommendation_score'] = round(self.score_opportunity(opp, user_prefs), 3)
            scored.append(opp_copy)
        
        return sorted(scored, key=lambda x: x['recommendation_score'], reverse=True)[:limit]


def filter_relevant(opportunities: List[Dict], min_confidence: float = 0.5) -> List[Dict]:
    """Filter opportunities by relevance."""
    classifier = RelevanceClassifier()
    results = []
    
    for opp in opportunities:
        text = f"{opp.get('title', '')} {opp.get('description', '')}"
        is_relevant, confidence = classifier.predict(text)
        if confidence >= min_confidence:
            opp_copy = opp.copy()
            opp_copy['relevance_score'] = confidence
            results.append(opp_copy)
    
    return results


if __name__ == "__main__":
    # Test classifiers
    classifier = RelevanceClassifier()
    
    test_texts = [
        "Refugee job training program in California - Apply now",
        "Click here to login to your account",
        "Scholarship for immigrant students seeking higher education",
        "Subscribe to our newsletter for updates"
    ]
    
    print("=== Relevance Classification ===")
    for text in test_texts:
        relevant, conf = classifier.predict(text)
        print(f"{'[OK]' if relevant else '[ERROR]'} [{conf:.2f}] {text[:50]}...")
    
    print("\n=== Category Classification ===")
    cat_classifier = CategoryClassifier()
    for text in test_texts[:2]:
        cat, conf = cat_classifier.predict(text)
        print(f"[{cat}] ({conf:.2f}) {text[:50]}...")
