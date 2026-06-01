from flask import Blueprint, jsonify, request
from app.models.log_entry import LogEntry
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/stats', methods=['GET'])
def get_stats():
    server_id = request.args.get('server_id', type=int)

    query = LogEntry.query
    if server_id:
        query = query.filter_by(server_id=server_id)

    total = query.count()
    by_level = query.with_entities(
        LogEntry.level, func.count(LogEntry.id)
    ).group_by(LogEntry.level).all()

    by_day = query.with_entities(
        func.date(LogEntry.timestamp),
        func.count(LogEntry.id)
    ).group_by(func.date(LogEntry.timestamp)).order_by(
        func.date(LogEntry.timestamp)
    ).all()

    return jsonify({
        'total': total,
        'by_level': {level: count for level, count in by_level},
        'by_day': [{'date': str(d), 'count': c} for d, c in by_day]
    })