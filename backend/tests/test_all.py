"""
Test Suite for Opportunity Connect Backend
Comprehensive unit tests for all modules.
Run with: pytest tests/ -v --cov=.
"""
import pytest
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ============================================
# FIXTURES
# ============================================

@pytest.fixture
def sample_user():
    """Sample user data for testing."""
    return {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "country": "United States",
        "phone": "+1234567890",
        "address": "123 Main St",
        "preferences": ["job", "scholarship", "training"],
        "frequency": "weekly"
    }


@pytest.fixture
def sample_opportunity():
    """Sample opportunity data for testing."""
    return {
        "title": "Software Engineer Position for Refugees",
        "url": "https://example.com/job/123",
        "source": "https://example.com",
        "category": "job",
        "description": "Great opportunity for refugee software engineers",
        "location": "New York, NY",
        "deadline": "2025-12-31"
    }


@pytest.fixture
def sample_opportunities():
    """Multiple sample opportunities."""
    return [
        {
            "title": "Refugee Scholarship Program 2025",
            "url": "https://edu.org/scholarship/1",
            "source": "https://edu.org",
            "category": "scholarship",
            "description": "Full scholarship for refugee students"
        },
        {
            "title": "ESL Training Course",
            "url": "https://training.org/esl",
            "source": "https://training.org",
            "category": "training",
            "description": "Free English language training"
        },
        {
            "title": "Tech Internship for Newcomers",
            "url": "https://tech.co/intern",
            "source": "https://tech.co",
            "category": "internship",
            "description": "Paid internship in technology"
        }
    ]


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    import sqlite3
    
    fd, path = tempfile.mkstemp(suffix='.db')
    conn = sqlite3.connect(path)
    cursor = conn.cursor()
    
    # Create minimal schema
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            first_name TEXT,
            last_name TEXT,
            email TEXT UNIQUE,
            country TEXT,
            phone TEXT,
            address TEXT,
            preferences TEXT,
            frequency TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE opportunities (
            id INTEGER PRIMARY KEY,
            title TEXT,
            url TEXT UNIQUE,
            source TEXT,
            category TEXT,
            description TEXT,
            location TEXT,
            deadline TEXT,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER DEFAULT 1
        )
    ''')
    
    conn.commit()
    conn.close()
    os.close(fd)
    
    yield path
    
    # Cleanup
    os.unlink(path)


# ============================================
# DATA VALIDATOR TESTS
# ============================================

class TestDataValidator:
    """Tests for DataValidator class."""
    
    def test_validate_opportunity_valid(self, sample_opportunity):
        """Test validation of valid opportunity."""
        from data_pipeline import DataValidator
        
        is_valid, errors = DataValidator.validate_opportunity(sample_opportunity)
        assert is_valid is True
        assert len(errors) == 0
    
    def test_validate_opportunity_missing_title(self, sample_opportunity):
        """Test validation fails with missing title."""
        from data_pipeline import DataValidator
        
        del sample_opportunity['title']
        is_valid, errors = DataValidator.validate_opportunity(sample_opportunity)
        assert is_valid is False
        assert any('title' in e.lower() for e in errors)
    
    def test_validate_opportunity_missing_url(self, sample_opportunity):
        """Test validation fails with missing URL."""
        from data_pipeline import DataValidator
        
        del sample_opportunity['url']
        is_valid, errors = DataValidator.validate_opportunity(sample_opportunity)
        assert is_valid is False
        assert any('url' in e.lower() for e in errors)
    
    def test_validate_opportunity_invalid_url(self, sample_opportunity):
        """Test validation fails with invalid URL format."""
        from data_pipeline import DataValidator
        
        sample_opportunity['url'] = 'not-a-valid-url'
        is_valid, errors = DataValidator.validate_opportunity(sample_opportunity)
        assert is_valid is False
        assert any('url' in e.lower() for e in errors)
    
    def test_validate_user_valid(self, sample_user):
        """Test validation of valid user."""
        from data_pipeline import DataValidator
        
        is_valid, errors = DataValidator.validate_user(sample_user)
        assert is_valid is True
        assert len(errors) == 0
    
    def test_validate_user_invalid_email(self, sample_user):
        """Test validation fails with invalid email."""
        from data_pipeline import DataValidator
        
        sample_user['email'] = 'invalid-email'
        is_valid, errors = DataValidator.validate_user(sample_user)
        assert is_valid is False
        assert any('email' in e.lower() for e in errors)
    
    def test_validate_user_invalid_frequency(self, sample_user):
        """Test validation fails with invalid frequency."""
        from data_pipeline import DataValidator
        
        sample_user['frequency'] = 'hourly'
        is_valid, errors = DataValidator.validate_user(sample_user)
        assert is_valid is False
        assert any('frequency' in e.lower() for e in errors)
    
    def test_clean_text_removes_html(self):
        """Test HTML tag removal."""
        from data_pipeline import DataValidator
        
        dirty = '<p>Hello <strong>World</strong></p>'
        clean = DataValidator.clean_text(dirty)
        assert '<' not in clean
        assert '>' not in clean
        assert 'Hello' in clean
        assert 'World' in clean
    
    def test_clean_text_decodes_entities(self):
        """Test HTML entity decoding."""
        from data_pipeline import DataValidator
        
        dirty = 'Tom &amp; Jerry &lt;3'
        clean = DataValidator.clean_text(dirty)
        assert '&amp;' not in clean
        assert '&' in clean


# ============================================
# TEXT PREPROCESSOR TESTS
# ============================================

class TestTextPreprocessor:
    """Tests for TextPreprocessor class."""
    
    def test_clean_text_lowercase(self):
        """Test text is converted to lowercase."""
        from ml_classifier import TextPreprocessor
        
        result = TextPreprocessor.clean_text("HELLO WORLD")
        assert result == "hello world"
    
    def test_clean_text_removes_urls(self):
        """Test URL removal."""
        from ml_classifier import TextPreprocessor
        
        text = "Check out https://example.com for more info"
        result = TextPreprocessor.clean_text(text)
        assert 'https' not in result
        assert 'example.com' not in result
    
    def test_clean_text_removes_emails(self):
        """Test email removal."""
        from ml_classifier import TextPreprocessor
        
        text = "Contact us at info@example.com"
        result = TextPreprocessor.clean_text(text)
        assert '@' not in result
    
    def test_tokenize_removes_stopwords(self):
        """Test stopword removal."""
        from ml_classifier import TextPreprocessor
        
        text = "This is a test of the tokenizer"
        tokens = TextPreprocessor.tokenize(text)
        assert 'this' not in tokens
        assert 'is' not in tokens
        assert 'a' not in tokens
        assert 'the' not in tokens
        assert 'test' in tokens
        assert 'tokenizer' in tokens
    
    def test_tokenize_removes_short_words(self):
        """Test short word removal."""
        from ml_classifier import TextPreprocessor
        
        text = "I am at my PC"
        tokens = TextPreprocessor.tokenize(text)
        # All words are either stopwords or < 3 chars
        assert len(tokens) == 0


# ============================================
# RELEVANCE CLASSIFIER TESTS
# ============================================

class TestRelevanceClassifier:
    """Tests for RelevanceClassifier class."""
    
    def test_predict_relevant_refugee_content(self):
        """Test that refugee-related content is marked relevant."""
        from ml_classifier import RelevanceClassifier
        
        classifier = RelevanceClassifier()
        text = "Refugee job training program in California"
        is_relevant, confidence = classifier.predict(text)
        
        assert is_relevant is True
        assert confidence > 0.5
    
    def test_predict_relevant_scholarship(self):
        """Test that scholarship content is marked relevant."""
        from ml_classifier import RelevanceClassifier
        
        classifier = RelevanceClassifier()
        text = "Scholarship for immigrant students seeking education"
        is_relevant, confidence = classifier.predict(text)
        
        assert is_relevant is True
        assert confidence > 0.5
    
    def test_predict_irrelevant_login_page(self):
        """Test that login page content is marked irrelevant."""
        from ml_classifier import RelevanceClassifier
        
        classifier = RelevanceClassifier()
        text = "Please login to your account. Enter your password."
        is_relevant, confidence = classifier.predict(text)
        
        assert is_relevant is False
        assert confidence < 0.5
    
    def test_predict_irrelevant_newsletter(self):
        """Test that newsletter signup is marked irrelevant."""
        from ml_classifier import RelevanceClassifier
        
        classifier = RelevanceClassifier()
        text = "Subscribe to our newsletter for weekly updates"
        is_relevant, confidence = classifier.predict(text)
        
        assert is_relevant is False
    
    def test_confidence_range(self):
        """Test that confidence is always between 0 and 1."""
        from ml_classifier import RelevanceClassifier
        
        classifier = RelevanceClassifier()
        test_texts = [
            "Refugee employment assistance program",
            "Random text with no keywords",
            "Login subscribe password cookie policy"
        ]
        
        for text in test_texts:
            _, confidence = classifier.predict(text)
            assert 0 <= confidence <= 1


# ============================================
# CATEGORY CLASSIFIER TESTS
# ============================================

class TestCategoryClassifier:
    """Tests for CategoryClassifier class."""
    
    def test_predict_job_category(self):
        """Test job category prediction."""
        from ml_classifier import CategoryClassifier
        
        classifier = CategoryClassifier()
        text = "Software Engineer job position with competitive salary"
        category, confidence = classifier.predict(text)
        
        assert category == 'job'
        assert confidence > 0
    
    def test_predict_education_category(self):
        """Test education category prediction."""
        from ml_classifier import CategoryClassifier
        
        classifier = CategoryClassifier()
        text = "University degree program in computer science"
        category, confidence = classifier.predict(text)
        
        assert category == 'education'
    
    def test_predict_scholarship_category(self):
        """Test scholarship category prediction."""
        from ml_classifier import CategoryClassifier
        
        classifier = CategoryClassifier()
        text = "Full scholarship grant with financial aid"
        category, confidence = classifier.predict(text)
        
        assert category == 'scholarship'
    
    def test_predict_general_for_unknown(self):
        """Test general category for unrecognized content."""
        from ml_classifier import CategoryClassifier
        
        classifier = CategoryClassifier()
        text = "xyz abc random words"
        category, confidence = classifier.predict(text)
        
        assert category == 'general'
    
    def test_predict_multi_returns_list(self):
        """Test multi-category prediction returns list."""
        from ml_classifier import CategoryClassifier
        
        classifier = CategoryClassifier()
        text = "Job training program with scholarship funding"
        results = classifier.predict_multi(text)
        
        assert isinstance(results, list)
        assert len(results) > 0
        assert all(isinstance(r, tuple) for r in results)


# ============================================
# RECOMMENDATION ENGINE TESTS
# ============================================

class TestRecommendationEngine:
    """Tests for RecommendationEngine class."""
    
    def test_score_opportunity_matching_preference(self, sample_opportunity):
        """Test scoring for matching preferences."""
        from ml_classifier import RecommendationEngine
        
        engine = RecommendationEngine()
        user_prefs = ['job', 'training']
        score = engine.score_opportunity(sample_opportunity, user_prefs)
        
        assert score > 0
    
    def test_score_opportunity_no_match(self, sample_opportunity):
        """Test scoring for non-matching preferences."""
        from ml_classifier import RecommendationEngine
        
        engine = RecommendationEngine()
        sample_opportunity['title'] = "Random text"
        sample_opportunity['category'] = "other"
        user_prefs = ['housing', 'legal']
        score = engine.score_opportunity(sample_opportunity, user_prefs)
        
        # Should still have base score
        assert score >= 0
    
    def test_rank_opportunities_order(self, sample_opportunities):
        """Test that opportunities are ranked correctly."""
        from ml_classifier import RecommendationEngine
        
        engine = RecommendationEngine()
        user_prefs = ['scholarship']
        ranked = engine.rank_opportunities(sample_opportunities, user_prefs)
        
        assert len(ranked) > 0
        # Check scores are in descending order
        scores = [o['recommendation_score'] for o in ranked]
        assert scores == sorted(scores, reverse=True)
    
    def test_rank_opportunities_limit(self, sample_opportunities):
        """Test that limit parameter works."""
        from ml_classifier import RecommendationEngine
        
        engine = RecommendationEngine()
        ranked = engine.rank_opportunities(
            sample_opportunities, 
            ['job'], 
            limit=2
        )
        
        assert len(ranked) <= 2


# ============================================
# DATA TRANSFORMER TESTS
# ============================================

class TestDataTransformer:
    """Tests for DataTransformer class."""
    
    def test_opportunity_to_email_format(self, sample_opportunity):
        """Test email formatting."""
        from data_pipeline import DataTransformer
        
        result = DataTransformer.opportunity_to_email_format(sample_opportunity)
        
        assert sample_opportunity['title'] in result
        assert sample_opportunity['url'] in result
        assert '📌' in result
    
    def test_opportunities_to_csv(self, sample_opportunities, tmp_path):
        """Test CSV export."""
        from data_pipeline import DataTransformer
        
        filepath = tmp_path / "test_export.csv"
        DataTransformer.opportunities_to_csv(sample_opportunities, str(filepath))
        
        assert filepath.exists()
        
        # Read and verify
        import csv
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        assert len(rows) == len(sample_opportunities)
    
    def test_opportunities_to_json(self, sample_opportunities, tmp_path):
        """Test JSON export."""
        from data_pipeline import DataTransformer
        
        filepath = tmp_path / "test_export.json"
        DataTransformer.opportunities_to_json(sample_opportunities, str(filepath))
        
        assert filepath.exists()
        
        # Read and verify
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        assert len(data) == len(sample_opportunities)
    
    def test_opportunities_from_json(self, sample_opportunities, tmp_path):
        """Test JSON import."""
        from data_pipeline import DataTransformer
        
        filepath = tmp_path / "test_import.json"
        with open(filepath, 'w') as f:
            json.dump(sample_opportunities, f)
        
        result = DataTransformer.opportunities_from_json(str(filepath))
        
        assert len(result) == len(sample_opportunities)


# ============================================
# BATCH PROCESSOR TESTS
# ============================================

class TestBatchProcessor:
    """Tests for BatchProcessor class."""
    
    def test_process_valid_opportunities(self, sample_opportunities):
        """Test processing valid opportunities."""
        from data_pipeline import BatchProcessor
        
        processor = BatchProcessor()
        
        with patch('data_pipeline.save_opportunity') as mock_save:
            mock_save.return_value = 1  # Return ID
            stats = processor.process_opportunities(sample_opportunities)
        
        assert stats['processed'] == len(sample_opportunities)
        assert stats['valid'] == len(sample_opportunities)
        assert stats['invalid'] == 0
    
    def test_process_invalid_opportunities(self):
        """Test processing invalid opportunities."""
        from data_pipeline import BatchProcessor
        
        invalid_opps = [
            {"title": "", "url": "https://test.com", "source": "test"},  # Empty title
            {"title": "Test", "url": "invalid-url", "source": "test"},  # Invalid URL
        ]
        
        processor = BatchProcessor()
        
        with patch('data_pipeline.save_opportunity') as mock_save:
            stats = processor.process_opportunities(invalid_opps)
        
        assert stats['invalid'] > 0
    
    def test_reset_stats(self):
        """Test stats reset."""
        from data_pipeline import BatchProcessor
        
        processor = BatchProcessor()
        processor.stats['processed'] = 100
        processor.reset_stats()
        
        assert processor.stats['processed'] == 0


# ============================================
# ETL PIPELINE TESTS
# ============================================

class TestETLPipeline:
    """Tests for ETLPipeline class."""
    
    def test_transform_filters_invalid(self, sample_opportunities):
        """Test that transform filters invalid data."""
        from data_pipeline import ETLPipeline
        
        # Add an invalid opportunity
        invalid = {"title": "", "url": "", "source": ""}
        opportunities = sample_opportunities + [invalid]
        
        pipeline = ETLPipeline()
        result = pipeline.transform(opportunities)
        
        # Should filter out invalid one
        assert len(result) == len(sample_opportunities)
    
    def test_run_pipeline_success(self, sample_opportunities, tmp_path):
        """Test full pipeline run."""
        from data_pipeline import ETLPipeline
        
        # Create test file
        filepath = tmp_path / "test_data.json"
        with open(filepath, 'w') as f:
            json.dump(sample_opportunities, f)
        
        pipeline = ETLPipeline()
        
        with patch('data_pipeline.save_opportunity') as mock_save, \
             patch('data_pipeline.start_scraper_run') as mock_start, \
             patch('data_pipeline.complete_scraper_run') as mock_complete:
            
            mock_save.return_value = 1
            mock_start.return_value = 1
            
            result = pipeline.run(str(filepath), 'json')
        
        assert result['status'] == 'completed'
        assert result['extracted'] == len(sample_opportunities)


# ============================================
# ANALYTICS TESTS
# ============================================

class TestAnalytics:
    """Tests for analytics module."""
    
    def test_get_click_funnel_structure(self):
        """Test click funnel returns correct structure."""
        from analytics import OpportunityAnalytics
        
        analytics = OpportunityAnalytics()
        
        with patch.object(analytics, '_get_dataframe') as mock_df:
            import pandas as pd
            mock_df.return_value = pd.DataFrame({
                'total_sent': [100],
                'clicked': [25],
                'applied': [5]
            })
            
            result = analytics.get_click_funnel()
        
        assert 'sent' in result
        assert 'clicked' in result
        assert 'applied' in result
        assert 'click_rate' in result


# ============================================
# API TESTS
# ============================================

class TestAPI:
    """Tests for Flask API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        from app import app
        app.config['TESTING'] = True
        with app.test_client() as client:
            yield client
    
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get('/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'ok'
    
    def test_register_missing_fields(self, client):
        """Test registration with missing fields."""
        response = client.post('/register', 
            json={"firstName": "John"},
            content_type='application/json'
        )
        assert response.status_code == 400


# ============================================
# INTEGRATION TESTS
# ============================================

class TestIntegration:
    """Integration tests for the complete system."""
    
    def test_full_user_journey(self, sample_user, sample_opportunities):
        """Test complete user registration and opportunity flow."""
        from ml_classifier import RecommendationEngine, RelevanceClassifier
        from data_pipeline import DataValidator
        
        # Validate user
        is_valid, errors = DataValidator.validate_user(sample_user)
        assert is_valid
        
        # Filter relevant opportunities
        classifier = RelevanceClassifier()
        relevant = []
        for opp in sample_opportunities:
            text = f"{opp['title']} {opp.get('description', '')}"
            is_relevant, _ = classifier.predict(text)
            if is_relevant:
                relevant.append(opp)
        
        assert len(relevant) > 0
        
        # Rank for user
        engine = RecommendationEngine()
        ranked = engine.rank_opportunities(relevant, sample_user['preferences'])
        
        assert len(ranked) > 0
        assert all('recommendation_score' in o for o in ranked)


# ============================================
# PERFORMANCE TESTS
# ============================================

class TestPerformance:
    """Performance and stress tests."""
    
    def test_classifier_batch_performance(self):
        """Test classifier can handle batch of texts."""
        from ml_classifier import RelevanceClassifier
        
        classifier = RelevanceClassifier()
        texts = ["Refugee job opportunity"] * 100
        
        import time
        start = time.time()
        results = [classifier.predict(t) for t in texts]
        elapsed = time.time() - start
        
        assert len(results) == 100
        assert elapsed < 5  # Should complete in under 5 seconds
    
    def test_recommendation_engine_scale(self, sample_opportunities):
        """Test recommendation engine with many opportunities."""
        from ml_classifier import RecommendationEngine
        
        # Create 500 opportunities
        many_opps = sample_opportunities * 167  # ~500
        
        engine = RecommendationEngine()
        
        import time
        start = time.time()
        ranked = engine.rank_opportunities(many_opps, ['job', 'training'], limit=50)
        elapsed = time.time() - start
        
        assert len(ranked) == 50
        assert elapsed < 10  # Should complete in under 10 seconds


# ============================================
# RUN TESTS
# ============================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
