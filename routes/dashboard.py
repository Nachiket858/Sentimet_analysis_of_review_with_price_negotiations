from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from models.analysis import Analysis
from models.database import analyses_collection
from bson.objectid import ObjectId

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    analysis_result = None
    if request.method == 'POST':
        # Handle analysis
        product_name = request.form['product_name']
        product_price = request.form['product_price']
        reviews = [request.form[f'review{i}'] for i in range(1, 6) if request.form.get(f'review{i}')]
        if len(reviews) < 2:
            flash('At least 2 reviews are required')
            return render_template('dashboard.html')
        sentiment, feedback = Analysis.analyze_sentiment(product_name, product_price, reviews)
        analysis_id = Analysis.save_analysis(session['user_id'], product_name, product_price, reviews)

        # Get the saved analysis to include lowest_price and url
        saved_analysis = analyses_collection.find_one({'_id': ObjectId(analysis_id)})

        analysis_result = {
            'product_name': product_name,
            'product_price': product_price,
            'reviews': reviews,
            'sentiment': sentiment,
            'feedback': feedback,
            'lowest_price': saved_analysis.get('lowest_price'),
            'lowest_price_url': saved_analysis.get('lowest_price_url')
        }
        flash('Analysis completed and saved successfully')
    return render_template('dashboard.html', analysis_result=analysis_result)

@dashboard_bp.route('/negotiate', methods=['POST'])
def negotiate():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    try:
        data = request.get_json()
        offer = float(data['offer'])
        lowest_price = float(data['lowest_price'])
        is_accepted, message = Analysis.negotiate_price(lowest_price, offer)
        return jsonify({
            'is_accepted': is_accepted,
            'message': message,
            'offer': offer
        })
    except (ValueError, KeyError, TypeError):
        return jsonify({'error': 'Invalid input'}), 400
