"""Protocol version negotiation and BridgeState definitions.

Extracted from bridge/__init__.py for P22 compliance (≤400 lines).
"""

import enum
import json
import logging
import os
import re
from dataclasses import dataclass

from unity_mcp.generated.timing_constants import TIMING_ROWS

from .heartbeat import BACKOFF_MIN_S

logger = logging.getLogger(__name__)

PROTOCOL_VERSION = 3

_NEW_FMT = re.compile(r"proto:(\d+)(?:\|plugin:([^|]*))?(?:\|stamp:(.*))?")
_OLD_FMT = re.compile(r"[\d.]+(?:\|stamp:(.*))?")


@dataclass
class VersionInfo:
    proto: int = 0
    plugin: str = ""
    stamp: str = ""


@dataclass
class ClientHelloPayload:
    role: str
    session_id: str
    lock_token: str
    bridge_pid: int
    bridge_parent_pid: int
    agent_id: str
    display_name: str
    bridge_version: str
    cwd: str
    started_at_utc: str


def parse_version_string(s: str) -> VersionInfo:
    """Parse both `proto:3|plugin:X|stamp:Y` (new) and `1.0|stamp:Y` (old)."""
    m = _NEW_FMT.fullmatch(s)
    if m:
        return VersionInfo(
            proto=int(m.group(1)),
            plugin=m.group(2) or "",
            stamp=m.group(3) or "",
        )
    m = _OLD_FMT.fullmatch(s)
    if m:
        return VersionInfo(proto=1, stamp=m.group(1) or "")
    return VersionInfo()


def check_protocol_version(python_proto: int, unity_proto: int) -> None:
    """Warn or raise on proto mismatch."""
    if python_proto > unity_proto:
        logger.warning(
            "Unity plugin is outdated (proto %d < %d). "
            "Upgrade the Unity Biome MCP plugin package.", unity_proto, python_proto
        )
    elif python_proto < unity_proto:
        raise ConnectionError(
            f"Python MCP server must upgrade: Unity proto {unity_proto} > Python proto {python_proto}. "
            "Run: pip install --upgrade unity-biome-mcp"
        )


_TIMING = TIMING_ROWS[0]

CONNECT_TIMEOUT = float(os.environ.get("UNITY_MCP_CONNECT_TIMEOUT", "5.0"))
MAX_RETRIES = int(os.environ.get("UNITY_MCP_MAX_RETRIES", "3"))
MIN_RECONNECT_INTERVAL = float(os.environ.get("UNITY_MCP_MIN_RECONNECT_INTERVAL", "5.0"))
STARTUP_GRACE_S = float(os.environ.get("UNITY_MCP_STARTUP_GRACE", str(_TIMING.startupGraceS)))
_CAPACITY_RETRY_AFTER_DEFAULT_S = BACKOFF_MIN_S


class BridgeState(enum.Enum):
    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    DOMAIN_RELOADING = "domain_reloading"
    FAILED = "failed"
    DORMANT = "dormant"
    WAKING = "waking"


_STATE_FACT = {
    BridgeState.DISCONNECTED: "disconnected",
    BridgeState.CONNECTED: "connected",
    BridgeState.DOMAIN_RELOADING: "domainReloading",
    BridgeState.FAILED: "failed",
    BridgeState.DORMANT: "dormant",
    BridgeState.WAKING: "waking",
}

_UNGUARDED_TARGETS: frozenset[BridgeState] = frozenset({
    BridgeState.FAILED, BridgeState.DOMAIN_RELOADING, BridgeState.CONNECTED,
})
_GUARDED_EDGES: frozenset[tuple[BridgeState, BridgeState]] = frozenset({
    (BridgeState.CONNECTED, BridgeState.DORMANT),
    (BridgeState.DORMANT, BridgeState.WAKING),
})


def _with_retry_op_id(payload: bytes, op_id: str) -> bytes:
    """P-322: rebuild payload with 'retry_op_id' for C# DedupRegistry."""
    raw = json.loads(payload.decode("utf-8"))
    raw["retry_op_id"] = op_id
    return json.dumps(raw, ensure_ascii=False).encode("utf-8")
