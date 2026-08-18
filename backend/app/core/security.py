import html, re, time
from collections import defaultdict, deque

URL_RE = re.compile(r"https?://|www\\.", re.I)
BUCKETS = defaultdict(deque)

def escape_text(s: str) -> str:
    return html.escape(s or "", quote=True)

def has_link(s: str) -> bool:
    return bool(URL_RE.search(s or ""))

def check_rate(key: str, limit: int = 60, window: int = 60) -> bool:
    now = time.time(); q = BUCKETS[key]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True
