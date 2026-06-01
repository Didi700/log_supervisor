from flask import Blueprint, request, jsonify
from app import db
from app.models.server import Server

servers_bp = Blueprint('servers', __name__)

@servers_bp.route('/', methods=['GET'])
def get_servers():
    servers = Server.query.all()
    return jsonify([s.to_dict() for s in servers])

@servers_bp.route('/', methods=['POST'])
def add_server():
    data = request.get_json()
    server = Server(
        name=data['name'],
        host=data['host'],
        port=data.get('port', 22),
        username=data.get('username'),
        os_type=data.get('os_type', 'linux'),
        log_path=data.get('log_path'),
        local_log_path=data.get('local_log_path')
    )
    db.session.add(server)
    db.session.commit()
    return jsonify(server.to_dict()), 201

@servers_bp.route('/<int:server_id>', methods=['DELETE'])
def delete_server(server_id):
    server = Server.query.get_or_404(server_id)
    db.session.delete(server)
    db.session.commit()
    return jsonify({'message': 'Serveur supprimé'}), 200