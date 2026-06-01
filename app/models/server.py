from app import db

class Server(db.Model):
    __tablename__ = 'servers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    host = db.Column(db.String(255), nullable=False)
    port = db.Column(db.Integer, default=22)
    username = db.Column(db.String(100))
    os_type = db.Column(db.String(20))
    log_path = db.Column(db.String(500))
    local_log_path = db.Column(db.String(500))
    logs = db.relationship('LogEntry', backref='server', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'host': self.host,
            'port': self.port,
            'username': self.username,
            'os_type': self.os_type,
            'log_path': self.log_path,
            'local_log_path': self.local_log_path
        }