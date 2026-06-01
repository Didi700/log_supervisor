import paramiko

def fetch_logs_from_server(server) -> list:
    """Récupère les logs via SSH (Linux) ou WinRM (Windows)."""
    if server.os_type == 'linux':
        return _fetch_via_ssh(server)
    # Windows : à étendre avec pywinrm si nécessaire
    return []

def _fetch_via_ssh(server) -> list:
    from app.services.log_parser import parse_log_file
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=server.host,
            port=server.port,
            username=server.username,
            timeout=10
        )
        sftp = client.open_sftp()
        with sftp.file(server.log_path, 'r') as f:
            content = f.read().decode('utf-8', errors='ignore')
        client.close()
        return parse_log_file(content, source=server.log_path)
    except Exception as e:
        print(f"Erreur SSH sur {server.host}: {e}")
        return []