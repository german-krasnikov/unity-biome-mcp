"""The middleware adds its own lines (notes) before and after what Unity answered. A gate must not take them for the answer."""
import json
import re
from typing import Any

# The notes a read can get after the answer.
_TRAILING = re.compile(r"\[(?:confidence|HINT|INFERRED): .*\]|⚠ STARVATION: .*")


def without_trailing_notes(text: str) -> str:
    """Only whole lines at the very end are dropped, so a note never hides a line before it."""
    lines = text.rstrip().split("\n")
    while lines and _TRAILING.fullmatch(lines[-1].strip()):
        lines.pop()
    return "\n".join(lines)


def json_object(answer: Any) -> Any:
    """The JSON object that starts a line of the answer. ValueError if there is none; what is not a text is returned as it is."""
    if not isinstance(answer, str):
        return answer
    start = re.search(r"^\s*\{", answer, re.MULTILINE)
    if start is None:
        raise ValueError("the answer has no JSON object")
    return json.JSONDecoder().raw_decode(answer, start.end() - 1)[0]
