def filter_logs(logs, level=None, search=None):
    if level:
        logs = [l for l in logs if l.level == level.upper()]
    if search:
        logs = [l for l in logs if search.lower() in (l.message or '').lower()]
    return logs