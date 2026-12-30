"""SlowAPI rate limiter instance (in-memory for single-worker dev/course setup)."""

from slowapi import Limiter
from slowapi.util import get_remote_address

# Note for production behind Nginx: configure trusted proxy IP handling before Phase 8
# so clients do not share a single 127.0.0.1 rate-limit bucket.
limiter = Limiter(key_func=get_remote_address)
