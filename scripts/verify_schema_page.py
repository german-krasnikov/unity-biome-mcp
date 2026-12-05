"""Check that the built schema page contains a heading for every exported tool."""
import argparse
import pathlib
from html.parser import HTMLParser

from generate_schema_page import _load_tools


class SchemaHeadings(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tool_ids: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "h3" and (anchor := dict(attrs).get("id")):
            self.tool_ids.add(anchor)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", type=pathlib.Path, required=True)
    parser.add_argument("html_page", type=pathlib.Path)
    args = parser.parse_args()
    expected = {tool["name"] for tool in _load_tools(args.tools)}
    html = args.html_page.read_text(encoding="utf-8")
    headings = SchemaHeadings()
    headings.feed(html)
    headings.close()
    missing = expected - headings.tool_ids
    if missing:
        parser.exit(1, f"Missing tool anchors: {', '.join(sorted(missing))}\n")
    if not html.rstrip().endswith("</html>"):
        parser.exit(1, "Schema page did not reach the closing HTML tag.\n")
    print(f"Verified {len(expected)} schema tool anchors.")


if __name__ == "__main__":
    main()
