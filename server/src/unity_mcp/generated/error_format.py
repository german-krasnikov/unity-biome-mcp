"""Public wire error format and the prefix returned by editor handlers."""
from ._error_format import ERROR_FORMAT_ROWS, ErrorFormat

ERR_PREFIX: str = ERROR_FORMAT_ROWS[0].errPrefix

__all__ = ["ERROR_FORMAT_ROWS", "ERR_PREFIX", "ErrorFormat"]
