import csv
import io
import os
from flask import Blueprint, request, jsonify, make_response
from app import db
from app.models.log_entry import LogEntry
from app.services.log_parser import parse_log_file
from app.services.log_fetcher import fetch_logs_from_server

logs_bp = Blueprint('logs', __name__)

@logs_bp.route('/', methods=['GET'])
def get_logs():
    server_id = request.args.get('server_id', type=int)
    level = request.args.get('level')
    search = request.args.get('search')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 100, type=int)

    query = LogEntry.query
    if server_id:
        query = query.filter_by(server_id=server_id)
    if level:
        query = query.filter_by(level=level.upper())
    if search:
        query = query.filter(LogEntry.message.ilike(f'%{search}%'))

    query = query.order_by(LogEntry.timestamp.desc())
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'logs': [l.to_dict() for l in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': page
    })

@logs_bp.route('/import', methods=['POST'])
def import_log_file():
    if 'file' not in request.files:
        return jsonify({'error': 'Aucun fichier fourni'}), 400

    file = request.files['file']
    server_id = request.form.get('server_id', type=int)

    if not server_id:
        return jsonify({'error': 'server_id requis'}), 400

    content = file.read().decode('utf-8', errors='ignore')
    entries = parse_log_file(content, source=file.filename)

    count = 0
    for entry in entries:
        log = LogEntry(server_id=server_id, **entry)
        db.session.add(log)
        count += 1

    db.session.commit()
    return jsonify({'message': f'{count} entrées importées'}), 201

@logs_bp.route('/watch', methods=['POST'])
def watch_log_file():
    data = request.get_json()
    file_path = data.get('file_path')
    server_id = data.get('server_id')

    if not file_path or not server_id:
        return jsonify({'error': 'file_path et server_id requis'}), 400

    if not os.path.exists(file_path):
        return jsonify({'error': f'Fichier introuvable : {file_path}'}), 404

    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()

    entries = parse_log_file(content, source=os.path.basename(file_path))

    LogEntry.query.filter_by(server_id=server_id).delete()
    db.session.commit()

    count = 0
    for entry in entries:
        log = LogEntry(server_id=server_id, **entry)
        db.session.add(log)
        count += 1

    db.session.commit()
    return jsonify({'message': f'{count} entrées synchronisées', 'count': count}), 200

@logs_bp.route('/fetch/<int:server_id>', methods=['POST'])
def fetch_logs(server_id):
    from app.models.server import Server
    server = Server.query.get_or_404(server_id)
    entries = fetch_logs_from_server(server)

    count = 0
    for entry in entries:
        log = LogEntry(server_id=server_id, **entry)
        db.session.add(log)
        count += 1

    db.session.commit()
    return jsonify({'message': f'{count} entrées récupérées'}), 200

@logs_bp.route('/export', methods=['GET'])
def export_logs_csv():
    server_id = request.args.get('server_id', type=int)
    level = request.args.get('level')
    search = request.args.get('search')

    query = LogEntry.query
    if server_id:
        query = query.filter_by(server_id=server_id)
    if level:
        query = query.filter_by(level=level.upper())
    if search:
        query = query.filter(LogEntry.message.ilike(f'%{search}%'))

    logs = query.order_by(LogEntry.timestamp.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Serveur ID', 'Timestamp', 'Niveau', 'Message', 'Source', 'Ligne brute'])
    for log in logs:
        writer.writerow([
            log.id,
            log.server_id,
            log.timestamp.isoformat(),
            log.level,
            log.message,
            log.source,
            log.raw_line
        ])

    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = 'attachment; filename=logs_export.csv'
    return response