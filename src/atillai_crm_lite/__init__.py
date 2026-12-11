"""AtillAI CRM Lite — a Persian-first, zero-dependency mini CRM."""
from .fa import fa_digits, format_toman, parse_number
from .store import STAGES, CrmStore, Customer, FollowUp, Note

__version__ = "0.1.0"
__all__ = ["STAGES", "CrmStore", "Customer", "FollowUp", "Note",
           "fa_digits", "format_toman", "parse_number", "__version__"]
