from app import db

class LogEntry(db.Model):
    __tablename__ = 'log_entries'

    id = db.Column(db.Integer, primary_key=True)
    server_id = db.Column(db.Integer, db.ForeignKey('servers.id'), nullable=False)
    timestamp = db.Column(db.String(30))
    level = db.Column(db.String(20))
    message = db.Column(db.Text)
    source = db.Column(db.String(255))
    raw_line = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'server_id': self.server_id,
            'timestamp': self.timestamp,
            'level': self.level,
            'message': self.message,
            'source': self.source,
            'raw_line': self.raw_line
        }