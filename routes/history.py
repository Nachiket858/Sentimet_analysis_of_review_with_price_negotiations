from flask import Blueprint, render_template, session, redirect, url_for
from models.analysis import Analysis

history_bp = Blueprint('history', __name__)

@history_bp.route('/')
def history():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    analyses = Analysis.get_user_analyses(session['user_id'])
    return render_template('history.html', analyses=analyses)
