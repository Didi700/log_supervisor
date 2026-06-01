import re

LARAVEL_PATTERN = re.compile(
    r'\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]\s+\w+\.(\w+):\s+(.*)'
)

def parse_log_file(content: str, source: str = 'unknown') -> list:
    entries = []
    current_entry = None

    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue

        match = LARAVEL_PATTERN.match(line)
        if match:
            if current_entry:
                entries.append(current_entry)

            timestamp_str, level, message = match.groups()

            current_entry = {
                'timestamp': timestamp_str,
                'level': normalize_level(level),
                'message': message[:2000],
                'source': source,
                'raw_line': line[:5000]
            }

    if current_entry:
        entries.append(current_entry)

    return entries

def normalize_level(level: str) -> str:
    level = level.upper()
    if level in ('ERROR', 'CRITICAL', 'EMERGENCY', 'ALERT'):
        return 'ERROR'
    if level in ('WARNING', 'NOTICE'):
        return 'WARNING'
    return 'INFO'