import pytest
from app import create_app, db
from app.models.server import Server
from app.models.log_entry import LogEntry
from app.services.log_parser import parse_log_file, normalize_level

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def test_normalize_level():
    assert normalize_level('ERROR') == 'ERROR'
    assert normalize_level('critical') == 'ERROR'
    assert normalize_level('WARNING') == 'WARNING'
    assert normalize_level('notice') == 'WARNING'
    assert normalize_level('INFO') == 'INFO'
    assert normalize_level('debug') == 'INFO'

def test_parse_laravel_log():
    content = "[2024-01-15 10:23:45] local.ERROR: Something went wrong"
    entries = parse_log_file(content, source='laravel.log')
    assert len(entries) == 1
    assert entries[0]['level'] == 'ERROR'
    assert 'Something went wrong' in entries[0]['message']

def test_import_log_file(client, app):
    with app.app_context():
        server = Server(name='Test', host='localhost', os_type='linux')
        db.session.add(server)
        db.session.commit()
        sid = server.id

    data = {
        'file': (b"[2024-01-15 10:00:00] local.INFO: Hello\n", 'test.log'),
        'server_id': str(sid)
    }
    response = client.post('/api/logs/import', data=data, content_type='multipart/form-data')
    assert response.status_code == 201
    assert response.get_json()['message'] == '1 entrées importées'