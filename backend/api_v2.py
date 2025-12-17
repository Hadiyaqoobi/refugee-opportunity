"""
API v2 Module for Opportunity Connect
Extended REST API with additional endpoints for analytics, management, and integrations.
"""
from flask import Blueprint, request, jsonify, send_file
from functools import wraps
from datetime import datetime, timedelta
import json
import os
import io

from db import (
    get_user_by_id, get_user_by_email, get_active_users, save_user, update_user,
    get_opportunities, get_opportunities_for_user, search_opportunities,
    save_opportunity, get_dashboard_stats, get_scraper_history,
    mark_opportunity_clicked, mark_opportunity_applied, log_event
)
from analytics import OpportunityAnalytics, get_quick_stats
from ml_classifier import RelevanceClassifier, CategoryClassifier, RecommendationEngine
from data_pipeline import DataValidator, DataTransformer, ETLPipeline


# Create Blueprint
api_v2 = Blueprint('api_v2', __name__, url_prefix='/api/v2')

# Initialize services
analytics = OpportunityAnalytics()
relevance_classifier = RelevanceClassifier()
category_classifier = CategoryClassifier()
recommendation_engine = RecommendationEngine()


# ============================================
# AUTHENTICATION DECORATOR
# ============================================

def require_api_key(f):
    """Decorator to require API key for protected endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        expected_key = os.getenv('API_KEY')
        
        if expected_key and api_key != expected_key:
            return jsonify({'error': 'Invalid or missing API key'}), 401
        
        return f(*args, **kwargs)
    return decorated


def handle_errors(f):
    """Decorator to handle errors uniformly."""
    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            log_event('api_error', metadata={'endpoint': request.path, 'error': str(e)})
            return jsonify({'error': 'Internal server error'}), 500
    return decorated


# ============================================
# USER ENDPOINTS
# ============================================

@api_v2.route('/users', methods=['GET'])
@require_api_key
@handle_errors
def list_users():
    """Get list of all active users."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    country = request.args.get('country')
    frequency = request.args.get('frequency')
    
    users = get_active_users()
    
    # Filter
    if country:
        users = [u for u in users if u['country'] == country]
    if frequency:
        users = [u for u in users if u['frequency'] == frequency]
    
    # Paginate
    total = len(users)
    start = (page - 1) * per_page
    end = start + per_page
    paginated = users[start:end]
    
    return jsonify({
        'users': paginated,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    })


@api_v2.route('/users/<int:user_id>', methods=['GET'])
@require_api_key
@handle_errors
def get_user(user_id):
    """Get user by ID."""
    user = get_user_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({'user': user})


@api_v2.route('/users/<int:user_id>', methods=['PATCH'])
@require_api_key
@handle_errors
def update_user_endpoint(user_id):
    """Update user information."""
    data = request.get_json()
    
    # Validate
    allowed_fields = ['first_name', 'last_name', 'country', 'phone', 'address', 'preferences', 'frequency']
    update_data = {k: v for k, v in data.items() if k in allowed_fields}
    
    if not update_data:
        return jsonify({'error': 'No valid fields to update'}), 400
    
    success = update_user(user_id, update_data)
    if not success:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify({'message': 'User updated', 'user': get_user_by_id(user_id)})


@api_v2.route('/users/<int:user_id>/recommendations', methods=['GET'])
@handle_errors
def get_user_recommendations(user_id):
    """Get personalized opportunity recommendations for user."""
    user = get_user_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    limit = request.args.get('limit', 10, type=int)
    
    # Get all active opportunities
    all_opportunities = get_opportunities(limit=100)
    
    # Get user preferences
    preferences = user['preferences'].split(',') if user['preferences'] else []
    
    # Rank opportunities
    recommendations = recommendation_engine.rank_opportunities(
        all_opportunities,
        preferences,
        limit=limit
    )
    
    log_event('recommendations_generated', user_id=user_id, metadata={'count': len(recommendations)})
    
    return jsonify({
        'user_id': user_id,
        'preferences': preferences,
        'recommendations': recommendations
    })


# ============================================
# OPPORTUNITY ENDPOINTS
# ============================================

@api_v2.route('/opportunities', methods=['GET'])
@handle_errors
def list_opportunities():
    """Get opportunities with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    category = request.args.get('category')
    source = request.args.get('source')
    days_back = request.args.get('days', 30, type=int)
    
    opportunities = get_opportunities(
        category=category,
        source=source,
        limit=1000,
        days_back=days_back
    )
    
    # Paginate
    total = len(opportunities)
    start = (page - 1) * per_page
    end = start + per_page
    paginated = opportunities[start:end]
    
    return jsonify({
        'opportunities': paginated,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page
        }
    })


@api_v2.route('/opportunities/search', methods=['GET'])
@handle_errors
def search_opportunities_endpoint():
    """Search opportunities by keyword."""
    query = request.args.get('q', '')
    limit = request.args.get('limit', 20, type=int)
    
    if len(query) < 2:
        return jsonify({'error': 'Query must be at least 2 characters'}), 400
    
    results = search_opportunities(query, limit=limit)
    
    log_event('search', metadata={'query': query, 'results': len(results)})
    
    return jsonify({
        'query': query,
        'count': len(results),
        'results': results
    })


@api_v2.route('/opportunities', methods=['POST'])
@require_api_key
@handle_errors
def create_opportunity():
    """Create a new opportunity."""
    data = request.get_json()
    
    # Validate
    is_valid, errors = DataValidator.validate_opportunity(data)
    if not is_valid:
        return jsonify({'error': 'Validation failed', 'details': errors}), 400
    
    # Clean data
    cleaned = DataValidator.clean_opportunity(data)
    
    # Auto-categorize if not provided
    if not cleaned.get('category') or cleaned['category'] == 'general':
        text = f"{cleaned['title']} {cleaned.get('description', '')}"
        category, _ = category_classifier.predict(text)
        cleaned['category'] = category
    
    # Save
    opportunity_id = save_opportunity(cleaned)
    
    if not opportunity_id:
        return jsonify({'error': 'Opportunity already exists (duplicate URL)'}), 409
    
    return jsonify({
        'message': 'Opportunity created',
        'id': opportunity_id,
        'opportunity': cleaned
    }), 201


@api_v2.route('/opportunities/bulk', methods=['POST'])
@require_api_key
@handle_errors
def create_opportunities_bulk():
    """Create multiple opportunities at once."""
    data = request.get_json()
    
    if not isinstance(data, list):
        return jsonify({'error': 'Expected array of opportunities'}), 400
    
    results = {'saved': 0, 'skipped': 0, 'errors': []}
    
    for i, opp in enumerate(data):
        is_valid, errors = DataValidator.validate_opportunity(opp)
        if not is_valid:
            results['errors'].append({'index': i, 'errors': errors})
            continue
        
        cleaned = DataValidator.clean_opportunity(opp)
        opportunity_id = save_opportunity(cleaned)
        
        if opportunity_id:
            results['saved'] += 1
        else:
            results['skipped'] += 1
    
    return jsonify(results), 201


@api_v2.route('/opportunities/<int:opp_id>/click', methods=['POST'])
@handle_errors
def track_click(opp_id):
    """Track when a user clicks on an opportunity."""
    data = request.get_json() or {}
    user_id = data.get('user_id')
    
    if user_id:
        mark_opportunity_clicked(user_id, opp_id)
    
    log_event('opportunity_clicked', user_id=user_id, opportunity_id=opp_id)
    
    return jsonify({'message': 'Click tracked'})


@api_v2.route('/opportunities/<int:opp_id>/apply', methods=['POST'])
@handle_errors
def track_application(opp_id):
    """Track when a user applies to an opportunity."""
    data = request.get_json() or {}
    user_id = data.get('user_id')
    
    if user_id:
        mark_opportunity_applied(user_id, opp_id)
    
    log_event('opportunity_applied', user_id=user_id, opportunity_id=opp_id)
    
    return jsonify({'message': 'Application tracked'})


@api_v2.route('/opportunities/classify', methods=['POST'])
@handle_errors
def classify_opportunity():
    """Classify text using ML models."""
    data = request.get_json()
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'Text is required'}), 400
    
    # Relevance classification
    is_relevant, relevance_score = relevance_classifier.predict(text)
    
    # Category classification
    category, category_score = category_classifier.predict(text)
    categories = category_classifier.predict_multi(text)
    
    return jsonify({
        'text': text[:200] + '...' if len(text) > 200 else text,
        'is_relevant': is_relevant,
        'relevance_score': relevance_score,
        'primary_category': category,
        'category_confidence': category_score,
        'all_categories': [{'category': c, 'score': s} for c, s in categories]
    })


# ============================================
# ANALYTICS ENDPOINTS
# ============================================

@api_v2.route('/analytics/dashboard', methods=['GET'])
@handle_errors
def get_dashboard():
    """Get dashboard statistics."""
    stats = get_dashboard_stats()
    return jsonify(stats)


@api_v2.route('/analytics/quick', methods=['GET'])
@handle_errors
def get_quick():
    """Get quick overview stats."""
    return jsonify(get_quick_stats())


@api_v2.route('/analytics/users', methods=['GET'])
@handle_errors
def get_user_analytics():
    """Get user analytics."""
    days = request.args.get('days', 30, type=int)
    
    growth = analytics.get_user_growth(days)
    demographics = analytics.get_user_demographics()
    
    return jsonify({
        'period_days': days,
        'growth': growth.to_dict('records'),
        'demographics': demographics
    })


@api_v2.route('/analytics/opportunities', methods=['GET'])
@handle_errors
def get_opportunity_analytics():
    """Get opportunity analytics."""
    days = request.args.get('days', 30, type=int)
    
    trends = analytics.get_opportunity_trends(days)
    by_source = analytics.get_source_performance()
    by_category = analytics.get_category_analysis()
    top_performing = analytics.get_top_opportunities(20)
    
    return jsonify({
        'period_days': days,
        'trends': trends.to_dict('records'),
        'by_source': by_source.to_dict('records'),
        'by_category': by_category.to_dict('records'),
        'top_performing': top_performing.to_dict('records')
    })


@api_v2.route('/analytics/engagement', methods=['GET'])
@handle_errors
def get_engagement_analytics():
    """Get engagement analytics."""
    days = request.args.get('days', 30, type=int)
    
    funnel = analytics.get_click_funnel(days)
    email_perf = analytics.get_email_performance(days)
    time_to_action = analytics.get_time_to_action()
    
    return jsonify({
        'period_days': days,
        'funnel': funnel,
        'email_performance': email_perf,
        'time_to_action': time_to_action
    })


@api_v2.route('/analytics/report/weekly', methods=['GET'])
@handle_errors
def get_weekly_report():
    """Generate weekly report."""
    report = analytics.generate_weekly_report()
    return jsonify(report)


@api_v2.route('/analytics/report/monthly', methods=['GET'])
@handle_errors
def get_monthly_report():
    """Generate monthly report."""
    report = analytics.generate_monthly_report()
    return jsonify(report)


@api_v2.route('/analytics/export', methods=['GET'])
@require_api_key
@handle_errors
def export_analytics():
    """Export analytics data."""
    format_type = request.args.get('format', 'json')
    data_type = request.args.get('type', 'opportunities')
    
    if data_type == 'opportunities':
        data = get_opportunities(limit=10000)
    elif data_type == 'users':
        data = get_active_users()
    else:
        return jsonify({'error': 'Invalid data type'}), 400
    
    if format_type == 'csv':
        # Create CSV
        import csv
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode()),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'{data_type}_export.csv'
        )
    else:
        return jsonify(data)


# ============================================
# SCRAPER ENDPOINTS
# ============================================

@api_v2.route('/scraper/status', methods=['GET'])
@handle_errors
def get_scraper_status():
    """Get scraper status and history."""
    history = get_scraper_history(limit=10)
    
    return jsonify({
        'recent_runs': history,
        'last_run': history[0] if history else None
    })


@api_v2.route('/scraper/trigger', methods=['POST'])
@require_api_key
@handle_errors
def trigger_scraper():
    """Manually trigger the scraper."""
    from scheduler import scrape_opportunities_job
    
    result = scrape_opportunities_job()
    
    return jsonify({
        'message': 'Scraper triggered',
        'result': result
    })


# ============================================
# HEALTH & SYSTEM ENDPOINTS
# ============================================

@api_v2.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.0'
    })


@api_v2.route('/health/detailed', methods=['GET'])
@handle_errors
def detailed_health():
    """Detailed health check."""
    from db import get_database_stats
    
    db_stats = get_database_stats()
    
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.0',
        'database': {
            'status': 'connected',
            'stats': db_stats
        },
        'services': {
            'ml_classifier': 'available',
            'analytics': 'available',
            'scheduler': 'available'
        }
    })


# ============================================
# REGISTER BLUEPRINT
# ============================================

def register_api_v2(app):
    """Register the API v2 blueprint with the Flask app."""
    app.register_blueprint(api_v2)
    return app
