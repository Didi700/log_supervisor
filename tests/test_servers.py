def test_add_server(client):
    response = client.post('/api/servers/', json={
        'name': 'Serveur Linux',
        'host': '192.168.1.10',
        'os_type': 'linux',
        'log_path': '/var/www/html/storage/logs/laravel.log'
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data['name'] == 'Serveur Linux'

def test_get_servers(client):
    response = client.get('/api/servers/')
    assert response.status_code == 200
    assert isinstance(response.get_json(), list)

def test_delete_server(client):
    res = client.post('/api/servers/', json={'name': 'S', 'host': '10.0.0.1'})
    sid = res.get_json()['id']
    response = client.delete(f'/api/servers/{sid}')
    assert response.status_code == 200