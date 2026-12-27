"""Checks that the integration contains no Eldom API client code.

That code belongs in `pyeldom`. See CONTRIBUTING.md.
"""

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

INTEGRATION = Path(__file__).parent.parent / "custom_components" / "eldom"

HTTP_LIBRARIES = {"httpx", "requests", "urllib", "urllib3"}
PYELDOM_PACKAGES = {"eldom", "ioteldom"}
PYELDOM_INTERNALS = {"constants", "crc", "crypto", "token", "token_provider"}
HTTP_METHODS = {"delete", "get", "patch", "post", "put", "request"}


def find_client_code(source: str) -> Iterator[str]:
    """Find code that looks like it talks to the Eldom APIs."""
    for node in ast.walk(ast.parse(source)):
        match node:
            case ast.Import(names=names):
                modules = [name.name for name in names]
            case ast.ImportFrom(module=str(module), level=0, names=names):
                modules = [f"{module}.{name.name}" for name in names]
            case _:
                modules = []
        for module in modules:
            package, *rest = module.split(".")
            if package in HTTP_LIBRARIES:
                yield f"line {node.lineno}: imports the HTTP library {package}"
            if package in PYELDOM_PACKAGES and rest and rest[0] in PYELDOM_INTERNALS:
                yield f"line {node.lineno}: imports {package}.{rest[0]}"

        match node:
            case ast.Attribute(attr="raise_for_status"):
                yield f"line {node.lineno}: handles an HTTP response"
            case ast.Attribute(
                attr=method, value=ast.Name(id=name) | ast.Attribute(attr=name)
            ) if method in HTTP_METHODS and name.endswith(("session", "aiohttp")):
                yield f"line {node.lineno}: sends an HTTP request"
            case ast.Constant(value=str(text)) if "\n" not in text and (
                text.startswith("/api/") or "myeldom.com/" in text or "://" in text
            ):
                yield f"line {node.lineno}: contains a URL"


@pytest.mark.parametrize(
    "path", sorted(INTEGRATION.rglob("*.py")), ids=lambda path: path.name
)
def test_no_client_code(path: Path) -> None:
    """The integration leaves all communication with the Eldom APIs to `pyeldom`."""
    if problems := list(find_client_code(path.read_text())):
        pytest.fail(
            f"{path.name} seems to contain Eldom API client code:\n  "
            + "\n  ".join(problems)
            + "\n\nPlease move it to https://github.com/qbaware/pyeldom, and use the new"
            " pyeldom version here. CONTRIBUTING.md explains how.",
            pytrace=False,
        )


@pytest.mark.parametrize(
    "source",
    [
        "import requests",
        "from ioteldom.crypto import decrypt",
        "from ioteldom import crc",
        "await self.session.post(url)",
        "await session.get(url)",
        "response.raise_for_status()",
        "URL = 'https://myeldom.com'",
        "path = f'/api/boiler/{device_id}'",
    ],
)
def test_client_code_is_found(source: str) -> None:
    """The check above finds the usual kinds of client code."""
    assert list(find_client_code(source))
