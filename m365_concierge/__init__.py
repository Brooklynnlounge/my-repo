"""Microsoft 365 concierge engineer: paste a ticket, get a researched resolution."""

from .agent import Concierge, ConciergeError, Result
from .schema import Resolution

__all__ = ["Concierge", "ConciergeError", "Result", "Resolution"]
