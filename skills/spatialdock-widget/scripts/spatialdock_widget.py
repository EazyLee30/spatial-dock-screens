#!/usr/bin/env python3
"""Zero-dependency CLI for authoring, validating, previewing, uploading, and placing
SpatialDock `.sdscreen` custom widgets against SpatialDock Panel."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import math
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

FORMAT = "spatialdock.screen/1"
DEFAULT_URL = "http://127.0.0.1:28420"
MAX_BYTES = 64 * 1024
MAX_SOURCES = 4
MAX_NODES = 64
MAX_DEPTH = 6
MAX_SPARK_POINTS = 60
MAX_TEXT_CHARS = 400
MAX_URL_LEN = 2048
MIN_INTERVAL_SECS = 60
MAX_INTERVAL_SECS = 86_400
MAX_ERRORS = 32
MAX_SCREENS = 24
DEFAULT_FOV_YAW = 60.0
DEFAULT_FOV_PITCH = 30.0
DEFAULT_DISTANCE_M = 2.2
FOV_EPS = 1e-3

TOP_KEYS = frozenset(
    {"format", "id", "name", "author", "version", "description", "tags", "size", "sources", "root"}
)
SIMPLE_SOURCE_TYPES = frozenset({"system", "todos", "codex", "clock", "agents", "weather", "stocks"})
SOURCE_TYPES = SIMPLE_SOURCE_TYPES | {"http"}
HTTP_SOURCE_KEYS = frozenset({"type", "url", "intervalSecs", "headers"})
ALLOWED_HTTP_HEADERS = frozenset({"accept", "user-agent", "authorization"})
NODE_TYPES = frozenset({"row", "column", "spacer", "text", "metric", "bar", "spark", "icon", "list", "divider"})
NODE_FIELDS: dict[str, frozenset[str]] = {
    "row": frozenset({"gap", "align", "children"}),
    "column": frozenset({"gap", "align", "children"}),
    "spacer": frozenset(),
    "divider": frozenset(),
    "text": frozenset({"text", "size", "tone", "maxLines"}),
    "metric": frozenset({"label", "value", "unit"}),
    "bar": frozenset({"value", "segments"}),
    "spark": frozenset({"values"}),
    "icon": frozenset({"icon"}),
    "list": frozenset({"items", "itemText"}),
}
TONES = frozenset({"g100", "g72", "g48", "g24"})
ALIGNS = frozenset({"start", "center", "end"})
FILTERS = frozenset({"round", "fixed", "percent", "bytes", "upper", "truncate", "countdown"})
FILTER_RANGES: dict[str, tuple[int, int]] = {"fixed": (0, 6), "truncate": (1, 200)}
VALID_ICONS = frozenset(
    {
        "cursor",
        "terminal",
        "chrome",
        "codex",
        "wechat",
        "notes",
        "figma",
        "finder",
        "music",
        "mic",
        "todo",
        "calendar",
        "bolt",
        "window",
        "globe",
        "sync",
    }
)
WEEKDAYS_ZH = ("日", "一", "二", "三", "四", "五", "六")
ID_RE = re.compile(r"^[a-z0-9-]{3,40}$")
SOURCE_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,23}$")
SEGMENT_RE = re.compile(r"^[A-Za-z0-9_-]+$")
SINGLE_BINDING_RE = re.compile(r"^\{\{([^{}]*)\}\}$")
BINDING_RE = re.compile(r"\{\{([^{}]*)\}\}")


def is_num(value: Any) -> bool:
    """True for finite int/float JSON numbers (excluding bool)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def is_int(value: Any) -> bool:
    """True for JSON integer values (excluding bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def has_control_char(text: str) -> bool:
    """True if string contains Unicode control characters (mirrors Rust char::is_control)."""
    return any(ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F for ch in text)


def is_semver(version: str) -> bool:
    """Strict SemVer 2.0.0 (`MAJOR.MINOR.PATCH[-pre][+build]`)."""
    if "+" in version:
        rest, build = version.split("+", 1)
    else:
        rest, build = version, None
    if "-" in rest:
        core, pre = rest.split("-", 1)
    else:
        core, pre = rest, None

    def numeric(part: str) -> bool:
        return bool(part) and part.isascii() and part.isdigit() and (part == "0" or not part.startswith("0"))

    def ident(part: str) -> bool:
        return bool(part) and part.isascii() and all(ch.isalnum() or ch == "-" for ch in part)

    parts = core.split(".")
    if len(parts) != 3 or not all(numeric(p) for p in parts):
        return False
    if pre is not None:
        for p in pre.split("."):
            if not ident(p) or (p.isdigit() and not numeric(p)):
                return False
    if build is not None:
        if not all(ident(p) for p in build.split(".")):
            return False
    return True


def url_parts(url: str) -> tuple[bool, str] | None:
    """Parse `https://` or `http://` URL authority into `(is_https, host)`."""
    if len(url) > MAX_URL_LEN or any(ch.isspace() or has_control_char(ch) for ch in url):
        return None
    if url.startswith("https://"):
        is_https, rest = True, url[8:]
    elif url.startswith("http://"):
        is_https, rest = False, url[7:]
    else:
        return None
    authority = re.split(r"[/?#]", rest, maxsplit=1)[0]
    if not authority or "@" in authority:
        return None
    if authority.startswith("["):
        end = authority.find("]")
        if end < 0:
            return None
        host, port = authority[: end + 1], authority[end + 1 :]
    elif ":" in authority:
        host, port = authority.split(":", 1)
        port = ":" + port
    else:
        host, port = authority, ""
    if port:
        digits = port[1:]
        if not digits or len(digits) > 5 or not digits.isascii() or not digits.isdigit():
            return None
    if not host:
        return None
    if not host.startswith("["):
        if not (host.isascii() and all(ch.isalnum() or ch in ".-_" for ch in host)):
            return None
    return is_https, host


def url_allowed(url: str) -> bool:
    """True for `https://` anywhere, or `http://127.0.0.1` / `http://localhost`."""
    parts = url_parts(url)
    if parts is None:
        return False
    is_https, host = parts
    return is_https or host == "127.0.0.1" or host.lower() == "localhost"


def extract_and_strip_auth(doc: dict[str, Any]) -> dict[str, str]:
    """Strip any `headers.Authorization` from `doc['sources']` in-place; return `{source: value}`."""
    removed: dict[str, str] = {}
    sources = doc.get("sources")
    if not isinstance(sources, dict):
        return removed
    for name, spec in sources.items():
        if not isinstance(spec, dict):
            continue
        headers = spec.get("headers")
        if not isinstance(headers, dict):
            continue
        auth_keys = [k for k in list(headers.keys()) if isinstance(k, str) and k.lower() == "authorization"]
        for key in auth_keys:
            val = headers.pop(key)
            if isinstance(name, str) and isinstance(val, str):
                removed[name] = val
        if not headers:
            spec.pop("headers", None)
    return removed


def find_auth_headers(doc: Any) -> list[str]:
    """Return source names that contain an `Authorization` header."""
    found: list[str] = []
    if not isinstance(doc, dict):
        return found
    sources = doc.get("sources")
    if not isinstance(sources, dict):
        return found
    for name, spec in sources.items():
        if not isinstance(spec, dict):
            continue
        headers = spec.get("headers")
        if isinstance(headers, dict) and any(isinstance(k, str) and k.lower() == "authorization" for k in headers):
            found.append(str(name))
    return found


class ScreenValidator:
    """Mirrors `desktop-rust/src/sdscreen.rs` structural & binding validation."""

    def __init__(self, reject_auth: bool = True) -> None:
        self.reject_auth = reject_auth
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.sources: set[str] = set()
        self.hosts: list[str] = []
        self.nodes = 0
        self.max_depth = 0

    def error(self, msg: str) -> None:
        if len(self.errors) < MAX_ERRORS:
            self.errors.append(msg)

    def check_value(self, doc: Any) -> dict[str, Any]:
        compact_bytes = len(json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        if compact_bytes > MAX_BYTES:
            self.error(f"compact package size {compact_bytes} bytes exceeds 64 KB ({MAX_BYTES} bytes)")
        if not isinstance(doc, dict):
            self.error("package root must be a JSON object")
            return self._summary(doc)

        for key in doc:
            if key not in TOP_KEYS:
                self.error(f"unknown top-level key '{key}'")

        if doc.get("format") != FORMAT:
            self.error(f"format must be '{FORMAT}'")

        pkg_id = self._string(doc, "id", required=True, max_chars=40) or ""
        if pkg_id and not ID_RE.match(pkg_id):
            self.error(f"invalid id '{pkg_id}': must match ^[a-z0-9-]{{3,40}}$")

        self._string(doc, "name", required=True, max_chars=24)
        self._string(doc, "author", required=True, max_chars=40)
        version = self._string(doc, "version", required=True, max_chars=64) or ""
        if version and not is_semver(version):
            self.error(f"version '{version}' is not valid SemVer 2.0.0 (e.g. 1.0.0)")
        self._string(doc, "description", required=False, max_chars=120)
        self._tags(doc.get("tags"))
        width_m, height_m = self._size(doc.get("size"))
        self._sources(doc.get("sources"))

        if "root" not in doc:
            self.error("missing 'root' node")
        else:
            self._node(doc["root"], "root", 1)

        if width_m > 0 and height_m > 0:
            max_h = 2.0 * DEFAULT_DISTANCE_M * math.tan(math.radians(DEFAULT_FOV_PITCH))
            if height_m > max_h:
                self.warnings.append(
                    f"size.heightM ({height_m}m) exceeds {max_h:.2f}m max height for ±{DEFAULT_FOV_PITCH:.0f}° FOV at {DEFAULT_DISTANCE_M}m; place farther than {height_m / (2 * math.tan(math.radians(DEFAULT_FOV_PITCH))):.2f}m or reduce heightM"
                )
        return self._summary(doc)

    def _summary(self, doc: Any) -> dict[str, Any]:
        return {
            "ok": not self.errors,
            "id": doc.get("id") if isinstance(doc, dict) else None,
            "nodes": self.nodes,
            "maxDepth": self.max_depth,
            "hosts": self.hosts,
            "warnings": self.warnings,
            "errors": self.errors,
        }

    def _string(self, obj: dict[str, Any], key: str, *, required: bool, max_chars: int) -> str | None:
        if key not in obj:
            if required:
                self.error(f"missing '{key}'")
            return None
        val = obj[key]
        if not isinstance(val, str):
            self.error(f"'{key}' must be a string")
            return None
        if required and not val.strip():
            self.error(f"'{key}' must not be empty")
        elif len(val) > max_chars:
            self.error(f"'{key}' exceeds {max_chars} characters")
        elif has_control_char(val):
            self.error(f"'{key}' must not contain control characters")
        return val

    def _tags(self, val: Any) -> None:
        if val is None:
            return
        if not isinstance(val, list):
            self.error("'tags' must be an array of strings")
            return
        if len(val) > 6:
            self.error("'tags' supports at most 6 entries")
        for idx, item in enumerate(val):
            if not isinstance(item, str) or not item.strip() or len(item) > 16:
                self.error(f"tags[{idx}] must be a non-empty string (1..16 chars)")

    def _size(self, val: Any) -> tuple[float, float]:
        if not isinstance(val, dict):
            self.error("missing 'size' object ({ widthM, heightM })")
            return 0.0, 0.0
        for key in val:
            if key not in ("widthM", "heightM"):
                self.error(f"unknown field 'size.{key}'")

        def dim(key: str, low: float, high: float) -> float:
            raw = val.get(key)
            if is_num(raw) and low <= float(raw) <= high:
                return float(raw)
            self.error(f"size.{key} must be a number in [{low}, {high}]")
            return 0.0

        return dim("widthM", 0.2, 2.0), dim("heightM", 0.1, 1.5)

    def _sources(self, val: Any) -> None:
        if val is None:
            return
        if not isinstance(val, dict):
            self.error("'sources' must be an object")
            return
        if len(val) > MAX_SOURCES:
            self.error(f"too many sources ({len(val)}); max is {MAX_SOURCES}")
        for name, spec in val.items():
            if not isinstance(name, str) or not SOURCE_NAME_RE.match(name) or name == "item":
                self.error(
                    f"invalid source name '{name}': must match ^[A-Za-z_][A-Za-z0-9_]{{0,23}}$ and not be 'item'"
                )
            else:
                self.sources.add(name)
            self._source(str(name), spec)

    def _source(self, name: str, spec: Any) -> None:
        if not isinstance(spec, dict):
            self.error(f"sources.{name} must be an object")
            return
        kind = spec.get("type")
        if not isinstance(kind, str) or kind not in SOURCE_TYPES:
            self.error(
                f"sources.{name}.type '{kind}' invalid (expected one of {', '.join(sorted(SOURCE_TYPES))})"
            )
            return
        if kind in SIMPLE_SOURCE_TYPES:
            for key in spec:
                if key != "type":
                    self.error(f"sources.{name} ({kind}) has unknown field '{key}'")
            return
        for key in spec:
            if key not in HTTP_SOURCE_KEYS:
                self.error(f"sources.{name} (http) has unknown field '{key}'")
        url = spec.get("url")
        if not isinstance(url, str) or not url_allowed(url):
            self.error(
                f"sources.{name}.url invalid: only https:// or http://127.0.0.1 / http://localhost URLs are allowed"
            )
        else:
            parts = url_parts(url)
            if parts and parts[1] not in self.hosts:
                self.hosts.append(parts[1])
        interval = spec.get("intervalSecs")
        if not is_int(interval) or not (MIN_INTERVAL_SECS <= interval <= MAX_INTERVAL_SECS):
            self.error(
                f"sources.{name}.intervalSecs must be an integer in [{MIN_INTERVAL_SECS}, {MAX_INTERVAL_SECS}]"
            )
        headers = spec.get("headers")
        if headers is not None:
            if not isinstance(headers, dict):
                self.error(f"sources.{name}.headers must be an object")
                return
            for h_name, h_val in headers.items():
                if not isinstance(h_name, str) or h_name.lower() not in ALLOWED_HTTP_HEADERS:
                    self.error(
                        f"sources.{name}.headers['{h_name}'] not allowed (only Accept, User-Agent, Authorization)"
                    )
                    continue
                if h_name.lower() == "authorization" and self.reject_auth:
                    self.error(
                        f"sources.{name}.headers.{h_name} must not be hardcoded in .sdscreen "
                        "(pass --fix-strip-auth to strip it, or supply via 'upload --secret' / PUT /api/custom-screens/{id}/secrets)"
                    )
                if not isinstance(h_val, str) or len(h_val.encode("utf-8")) > 1024 or has_control_char(h_val):
                    self.error(
                        f"sources.{name}.headers['{h_name}'] must be a string <= 1024 bytes with no control chars"
                    )

    def _node(self, val: Any, path: str, depth: int) -> None:
        if depth > MAX_DEPTH:
            self.error(f"{path}: nesting depth exceeds {MAX_DEPTH}")
            return
        self.max_depth = max(self.max_depth, depth)
        self.nodes += 1
        if self.nodes == MAX_NODES + 1:
            self.error(f"total node count exceeds {MAX_NODES}")
        if not isinstance(val, dict):
            self.error(f"{path}: node must be an object")
            return
        kind = val.get("type")
        if not isinstance(kind, str) or kind not in NODE_TYPES:
            self.error(f"{path}: unknown node type '{kind}'")
            return
        allowed = NODE_FIELDS[kind]
        for key in val:
            if key not in ("type", "flex", "visibleIf") and key not in allowed:
                self.error(f"{path}: {kind} node does not support field '{key}'")
        if "flex" in val:
            self._number(val["flex"], path, "flex", 0.0, 12.0)
        if "visibleIf" in val:
            self._binding_field(val["visibleIf"], path, "visibleIf", single=True, allow_item=False)

        if kind in ("row", "column"):
            if "gap" in val:
                self._number(val["gap"], path, "gap", 0.0, 64.0)
            if "align" in val and val["align"] not in ALIGNS:
                self.error(f"{path}.align must be start, center, or end")
            if "children" in val:
                children = val["children"]
                if not isinstance(children, list):
                    self.error(f"{path}.children must be an array")
                else:
                    for idx, child in enumerate(children):
                        self._node(child, f"{path}.children[{idx}]", depth + 1)
        elif kind == "text":
            self._required_binding(val, path, "text", single=False, allow_item=False)
            if "size" in val and (not is_int(val["size"]) or val["size"] not in (10, 12, 24)):
                self.error(f"{path}.size must be 10, 12, or 24")
            if "tone" in val and val["tone"] not in TONES:
                self.error(f"{path}.tone must be g100, g72, g48, or g24")
            if "maxLines" in val and (not is_int(val["maxLines"]) or not (1 <= val["maxLines"] <= 4)):
                self.error(f"{path}.maxLines must be an integer in 1..4")
        elif kind == "metric":
            for opt in ("label", "unit"):
                if opt in val:
                    self._binding_field(val[opt], path, opt, single=False, allow_item=False)
            if "value" not in val:
                self.error(f"{path}: metric node missing 'value'")
            elif not is_num(val["value"]):
                self._binding_field(val["value"], path, "value", single=False, allow_item=False)
        elif kind == "bar":
            if "value" not in val:
                self.error(f"{path}: bar node missing 'value'")
            elif is_num(val["value"]):
                self._number(val["value"], path, "value", 0.0, 1.0)
            else:
                self._binding_field(val["value"], path, "value", single=True, allow_item=False)
            if "segments" in val and (not is_int(val["segments"]) or not (1 <= val["segments"] <= 40)):
                self.error(f"{path}.segments must be an integer in 1..40")
        elif kind == "spark":
            if "values" not in val:
                self.error(f"{path}: spark node missing 'values'")
            elif isinstance(val["values"], list):
                pts = val["values"]
                if len(pts) > MAX_SPARK_POINTS or not all(is_num(p) for p in pts):
                    self.error(f"{path}.values must contain at most {MAX_SPARK_POINTS} finite numbers")
            else:
                self._binding_field(val["values"], path, "values", single=True, allow_item=False)
        elif kind == "icon":
            icon_name = val.get("icon")
            if not isinstance(icon_name, str):
                self.error(f"{path}: icon node missing string 'icon'")
            elif icon_name not in VALID_ICONS:
                self.error(f"{path}.icon '{icon_name}' is not a built-in icon")
        elif kind == "list":
            self._required_binding(val, path, "items", single=True, allow_item=False)
            self._required_binding(val, path, "itemText", single=False, allow_item=True)

    def _number(self, val: Any, path: str, key: str, low: float, high: float) -> None:
        if not (is_num(val) and low <= float(val) <= high):
            self.error(f"{path}.{key} must be a number in [{low}, {high}]")

    def _required_binding(
        self, node: dict[str, Any], path: str, key: str, *, single: bool, allow_item: bool
    ) -> None:
        if key not in node:
            self.error(f"{path}: missing '{key}'")
        else:
            self._binding_field(node[key], path, key, single=single, allow_item=allow_item)

    def _binding_field(self, field: Any, path: str, key: str, *, single: bool, allow_item: bool) -> None:
        at = f"{path}.{key}"
        if not isinstance(field, str):
            self.error(f"{at} must be a string")
            return
        if len(field) > MAX_TEXT_CHARS:
            self.error(f"{at} exceeds {MAX_TEXT_CHARS} characters")
            return
        if single:
            trimmed = field.strip()
            match = SINGLE_BINDING_RE.match(trimmed)
            if not match:
                self.error(f"{at} must be a single binding like '{{{{source.path}}}}'")
                return
            self._binding_expr(match.group(1), at, allow_item)
            return
        pos = 0
        while True:
            start = field.find("{{", pos)
            if start < 0:
                break
            after = field[start + 2 :]
            end = after.find("}}")
            if end < 0:
                self.error(f"{at}: unclosed '{{{{'")
                return
            inner = after[:end]
            if "{{" in inner:
                self.error(f"{at}: nested '{{{{' in binding")
                return
            self._binding_expr(inner, at, allow_item)
            pos = start + 2 + end + 2

    def _binding_expr(self, inner: str, at: str, allow_item: bool) -> None:
        parts = [p.strip() for p in inner.split("|")]
        path = parts[0] if parts else ""
        segments = path.split(".") if path else []
        if not segments or any(not SEGMENT_RE.match(seg) for seg in segments):
            self.error(f"{at}: invalid binding path '{inner}' (expected a.b.0.c)")
            return
        head = segments[0]
        if head not in self.sources and not (allow_item and head == "item"):
            self.error(f"{at}: binding references undeclared source '{head}'")
        for raw_filter in parts[1:]:
            if ":" in raw_filter:
                fname, farg = (s.strip() for s in raw_filter.split(":", 1))
            else:
                fname, farg = raw_filter, None
            if fname not in FILTERS:
                self.error(f"{at}: unknown filter '{fname}' (allowed: {', '.join(sorted(FILTERS))})")
                continue
            bounds = FILTER_RANGES.get(fname)
            if farg is not None:
                if bounds is None:
                    self.error(f"{at}: filter '{fname}' does not accept an argument")
                elif not (farg.isascii() and farg.isdigit() and bounds[0] <= int(farg) <= bounds[1]):
                    self.error(f"{at}: filter '{fname}' argument must be an integer in {bounds[0]}..{bounds[1]}")


def validate_file(path: Path, *, fix_strip_auth: bool = False, reject_auth: bool = True) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Read, optionally strip `Authorization` in-place, and validate a `.sdscreen` file."""
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        return {"ok": False, "file": str(path), "errors": [f"cannot read file: {exc}"], "warnings": []}, None

    if len(raw_bytes) > MAX_BYTES:
        return {
            "ok": False,
            "file": str(path),
            "errors": [f"file size {len(raw_bytes)} bytes exceeds 64 KB ({MAX_BYTES} bytes)"],
            "warnings": [],
        }, None
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return {"ok": False, "file": str(path), "errors": ["file is not valid UTF-8"], "warnings": []}, None
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as exc:
        return {"ok": False, "file": str(path), "errors": [f"invalid JSON: {exc}"], "warnings": []}, None

    stripped_sources: list[str] = []
    if fix_strip_auth and isinstance(doc, dict):
        removed = extract_and_strip_auth(doc)
        if removed:
            stripped_sources = sorted(removed.keys())
            formatted = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
            path.write_text(formatted, encoding="utf-8")

    checker = ScreenValidator(reject_auth=reject_auth)
    result = checker.check_value(doc)
    result["file"] = str(path)
    result["strippedAuthorization"] = bool(stripped_sources)
    if stripped_sources:
        result["strippedSources"] = stripped_sources
    return result, doc if isinstance(doc, dict) else None


# ---------- API helpers ----------


def api_request(base_url: str, method: str, endpoint: str, payload: Any | None = None) -> tuple[int, Any]:
    """Perform an HTTP JSON request against SpatialDock Panel."""
    url = f"{base_url.rstrip('/')}{endpoint}"
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw) if raw.strip() else None
            except json.JSONDecodeError:
                return resp.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(raw) if raw.strip() else {"message": str(exc)}
        except json.JSONDecodeError:
            return exc.code, {"message": raw or str(exc)}
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cannot reach SpatialDock Panel at {base_url}: {exc.reason}") from exc


def ensure_panel_ready(base_url: str) -> dict[str, Any]:
    """Verify `/api/health` responds with `ok: true`."""
    status, body = api_request(base_url, "GET", "/api/health")
    if status != 200 or not isinstance(body, dict) or not body.get("ok"):
        raise RuntimeError(f"Panel health check failed ({status}): {body}")
    return body


def format_api_error(status: int, body: Any) -> str:
    """Format a Panel error response cleanly."""
    if isinstance(body, dict):
        errs = body.get("errors")
        if isinstance(errs, list) and errs:
            return f"HTTP {status}: " + "; ".join(str(e) for e in errs)
        if body.get("message"):
            return f"HTTP {status}: {body['message']}"
    return f"HTTP {status}: {body}"


# ---------- Binding simulation for `preview` ----------


def _format_bytes(v: float) -> str:
    units = ("B", "KB", "MB", "GB", "TB")
    n = abs(v)
    idx = 0
    while n >= 1024 and idx < len(units) - 1:
        n /= 1024.0
        idx += 1
    s = str(round(n)) if n >= 100 or idx == 0 else f"{n:.1f}"
    return f"{'-' if v < 0 else ''}{s} {units[idx]}"


def _format_countdown(unix_secs: float, now_ts: float) -> str:
    left = math.floor(unix_secs - now_ts)
    if left <= 0:
        return "已重置"
    mins = left // 60
    if left >= 86400:
        return f"{left // 86400}d"
    if left >= 3600:
        return f"{mins // 60}h{mins % 60}m"
    return f"{max(1, mins)}m"


def _resolve_path(scope: dict[str, Any], path: str) -> Any:
    cur: Any = scope
    for seg in path.split("."):
        if isinstance(cur, list):
            if not seg.isdigit():
                return None
            idx = int(seg)
            if idx < 0 or idx >= len(cur):
                return None
            cur = cur[idx]
        elif isinstance(cur, dict):
            if seg not in cur:
                return None
            cur = cur[seg]
        else:
            return None
    return cur


def _apply_filter(val: Any, name: str, arg: str | None, now_ts: float) -> Any:
    if val is None:
        return None
    num = float(val) if is_num(val) else None
    if num is None and isinstance(val, str) and val.strip():
        try:
            parsed = float(val)
            if math.isfinite(parsed):
                num = parsed
        except ValueError:
            pass
    if name == "round":
        return str(round(num)) if num is not None else None
    if name == "fixed":
        n = int(arg) if arg is not None else 0
        return f"{num:.{n}f}" if num is not None else None
    if name == "percent":
        return f"{round(num)}%" if num is not None else None
    if name == "bytes":
        return _format_bytes(num) if num is not None else None
    if name == "upper":
        return str(val).upper()
    if name == "truncate":
        n = int(arg) if arg is not None else 12
        text = str(val)
        return text[: max(0, n - 1)] + "…" if len(text) > n else text
    if name == "countdown":
        return _format_countdown(num, now_ts) if num is not None else None
    return None


def _eval_binding(expr: str, scope: dict[str, Any], now_ts: float) -> Any:
    parts = [p.strip() for p in expr.split("|")]
    val = _resolve_path(scope, parts[0])
    for flt in parts[1:]:
        if val is None:
            break
        name, arg = (s.strip() for s in flt.split(":", 1)) if ":" in flt else (flt, None)
        val = _apply_filter(val, name, arg, now_ts)
    return val


def _bind_text(field: Any, scope: dict[str, Any], now_ts: float) -> str:
    if field is None:
        return ""
    if not isinstance(field, str):
        return str(field)

    def repl(match: re.Match[str]) -> str:
        val = _eval_binding(match.group(1), scope, now_ts)
        if val is None or isinstance(val, (dict, list)):
            return "--"
        if isinstance(val, bool):
            return "true" if val else "false"
        if isinstance(val, float):
            return str(int(val)) if val.is_integer() else str(round(val * 100) / 100)
        return str(val)

    return BINDING_RE.sub(repl, field)


def _bind_value(field: Any, scope: dict[str, Any], now_ts: float) -> Any:
    if not isinstance(field, str):
        return field
    m = SINGLE_BINDING_RE.match(field.strip())
    if m:
        return _eval_binding(m.group(1), scope, now_ts)
    return _bind_text(field, scope, now_ts)


def _truthy(val: Any) -> bool:
    if isinstance(val, list):
        return len(val) > 0
    return bool(val) and val != "--"


def render_preview_lines(template: dict[str, Any], data: dict[str, Any]) -> list[str]:
    """Produce a concise text simulation of resolved widget nodes."""
    now = dt.datetime.now()
    now_ts = now.timestamp()
    # Python weekday(): Monday=0..Sunday=6; JS getDay(): Sunday=0..Saturday=6
    js_day = (now.weekday() + 1) % 7
    scope = dict(data or {})
    scope["clock"] = {
        "hh": f"{now.hour:02d}",
        "mm": f"{now.minute:02d}",
        "date": f"{now.month:02d}/{now.day:02d}",
        "weekday": f"周{WEEKDAYS_ZH[js_day]}",
    }
    lines: list[str] = []

    def walk(node: dict[str, Any], indent: int = 0) -> None:
        if "visibleIf" in node and not _truthy(_bind_value(node["visibleIf"], scope, now_ts)):
            return
        pad = "  " * indent
        kind = node.get("type")
        if kind in ("row", "column"):
            for child in node.get("children") or []:
                if isinstance(child, dict):
                    walk(child, indent + 1)
        elif kind == "text":
            lines.append(f"{pad}[text/{node.get('size', 12)}/{node.get('tone', 'g72')}] {_bind_text(node.get('text'), scope, now_ts)}")
        elif kind == "metric":
            lbl = _bind_text(node.get("label", ""), scope, now_ts)
            val = _bind_text(node.get("value"), scope, now_ts)
            unit = _bind_text(node.get("unit", ""), scope, now_ts)
            lines.append(f"{pad}[metric] {lbl}: {val}{unit}".strip())
        elif kind == "bar":
            raw = _bind_value(node.get("value"), scope, now_ts)
            lines.append(f"{pad}[bar] {raw}")
        elif kind == "spark":
            raw = _bind_value(node.get("values"), scope, now_ts)
            if isinstance(raw, list):
                pts = [p for p in raw if is_num(p)]
                summary = f"{len(pts)} pts (min={min(pts):.2g}, max={max(pts):.2g}, last={pts[-1]:.2g})" if pts else "empty"
            else:
                summary = "--"
            lines.append(f"{pad}[spark] {summary}")
        elif kind == "icon":
            lines.append(f"{pad}[icon] {node.get('icon')}")
        elif kind == "list":
            items = _bind_value(node.get("items"), scope, now_ts)
            if not isinstance(items, list) or not items:
                lines.append(f"{pad}[list] --")
            else:
                lines.append(f"{pad}[list] ({min(6, len(items))}/{len(items)} items):")
                for item in items[:6]:
                    item_scope = {**scope, "item": item}
                    lines.append(f"{pad}  - {_bind_text(node.get('itemText'), item_scope, now_ts)}")

    root = template.get("root") if isinstance(template, dict) else None
    if isinstance(root, dict):
        walk(root)
    return lines


# ---------- Spatial FOV & Placement ----------


def half_angle_deg(size_m: float, distance_m: float) -> float:
    return math.degrees(math.atan((size_m / 2.0) / distance_m))


def screen_bounds(screen: dict[str, Any]) -> tuple[float, float, float, float]:
    hw = half_angle_deg(float(screen["widthM"]), float(screen["distanceM"]))
    hh = half_angle_deg(float(screen["heightM"]), float(screen["distanceM"]))
    yaw = float(screen["yawDeg"])
    pitch = float(screen["pitchDeg"])
    return yaw - hw, yaw + hw, pitch - hh, pitch + hh


def rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], tol: float = 0.0) -> bool:
    return a[0] < b[1] - tol and a[1] > b[0] + tol and a[2] < b[3] - tol and a[3] > b[2] + tol


def check_center_clear(
    yaw: float,
    pitch: float,
    distance_m: float,
    width_m: float,
    height_m: float,
    layout: dict[str, Any],
) -> list[str]:
    clear_yaw = float(layout.get("centerClearHalfYawDeg", 20.0))
    clear_pmin = float(layout.get("centerClearPitchMinDeg", -10.0))
    clear_pmax = float(layout.get("centerClearPitchMaxDeg", 12.0))
    if clear_yaw <= 0 or clear_pmax <= clear_pmin:
        return []
    hw = half_angle_deg(width_m, distance_m)
    hh = half_angle_deg(height_m, distance_m)
    box = (yaw - hw, yaw + hw, pitch - hh, pitch + hh)
    clear_box = (-clear_yaw, clear_yaw, clear_pmin, clear_pmax)
    if rects_overlap(box, clear_box, FOV_EPS):
        return [
            f"panel span [{yaw - hw:.1f}°, {yaw + hw:.1f}°] × [{pitch - hh:.1f}°, {pitch + hh:.1f}°] "
            f"overlaps center-clear zone (±{clear_yaw:.1f}° × [{clear_pmin:.1f}°, {clear_pmax:.1f}°])"
        ]
    return []


def check_fov_bounds(
    yaw: float,
    pitch: float,
    distance_m: float,
    width_m: float,
    height_m: float,
    fov_yaw: float,
    fov_pitch: float,
) -> list[str]:
    errs: list[str] = []
    if not (0.8 <= distance_m <= 4.0):
        errs.append(f"distanceM ({distance_m}) must be in [0.8, 4.0]")
    if not (0.2 <= width_m <= 2.0):
        errs.append(f"widthM ({width_m}) must be in [0.2, 2.0]")
    if not (0.1 <= height_m <= 1.5):
        errs.append(f"heightM ({height_m}) must be in [0.1, 1.5]")
    if errs:
        return errs
    hw = half_angle_deg(width_m, distance_m)
    hh = half_angle_deg(height_m, distance_m)
    if yaw - hw < -fov_yaw - FOV_EPS or yaw + hw > fov_yaw + FOV_EPS:
        errs.append(
            f"horizontal span [{yaw - hw:.1f}°, {yaw + hw:.1f}°] exceeds ±{fov_yaw:.1f}° FOV "
            f"(allowed yaw center: [{-fov_yaw + hw:.1f}°, {fov_yaw - hw:.1f}°])"
        )
    if pitch - hh < -fov_pitch - FOV_EPS or pitch + hh > fov_pitch + FOV_EPS:
        errs.append(
            f"vertical span [{pitch - hh:.1f}°, {pitch + hh:.1f}°] exceeds ±{fov_pitch:.1f}° FOV "
            f"(allowed pitch center: [{-fov_pitch + hh:.1f}°, {fov_pitch - hh:.1f}°])"
        )
    return errs


def choose_free_spot(
    existing_screens: list[dict[str, Any]],
    layout: dict[str, Any],
    distance_m: float,
    width_m: float,
    height_m: float,
    fixed_yaw: float | None = None,
    fixed_pitch: float | None = None,
) -> tuple[float, float]:
    """Find a valid FOV spot, strongly preferring non-overlapping & strictly outside center-clear."""
    fov_yaw = float(layout.get("fovYawMaxDeg", DEFAULT_FOV_YAW))
    fov_pitch = float(layout.get("fovPitchMaxDeg", DEFAULT_FOV_PITCH))
    snap = max(1, int(layout.get("snapDeg", 4)))
    clear_yaw = float(layout.get("centerClearHalfYawDeg", 20.0))
    clear_pmin = float(layout.get("centerClearPitchMinDeg", -10.0))
    clear_pmax = float(layout.get("centerClearPitchMaxDeg", 12.0))
    clear_box = (-clear_yaw, clear_yaw, clear_pmin, clear_pmax)
    has_clear = clear_yaw > 0 and clear_pmax > clear_pmin

    hw = half_angle_deg(width_m, distance_m)
    hh = half_angle_deg(height_m, distance_m)
    max_yaw = fov_yaw - hw
    max_pitch = fov_pitch - hh
    if max_yaw < -FOV_EPS or max_pitch < -FOV_EPS:
        raise RuntimeError(
            f"Widget ({width_m}m × {height_m}m at {distance_m}m = ±{hw:.1f}° × ±{hh:.1f}°) "
            f"is larger than FOV (±{fov_yaw:.1f}° × ±{fov_pitch:.1f}°). Increase --distance or reduce size."
        )

    other_boxes = [screen_bounds(s) for s in existing_screens]

    def axis_values(limit: float, step: int, fixed: float | None) -> list[float]:
        if fixed is not None:
            return [fixed]
        limit_pos = max(0.0, limit)
        vals: set[float] = {0.0}
        k = step
        while k <= limit_pos + FOV_EPS:
            vals.add(float(k))
            vals.add(float(-k))
            k += step
        # Include exact boundary clamps for tight fits and clear-zone edges
        vals.add(round(limit_pos, 2))
        vals.add(round(-limit_pos, 2))
        vals.add(round(clear_pmax + hh, 2))
        vals.add(round(clear_pmin - hh, 2))
        vals.add(round(clear_yaw + hw, 2))
        vals.add(round(-clear_yaw - hw, 2))
        return sorted(v for v in vals if -limit_pos - FOV_EPS <= v <= limit_pos + FOV_EPS)

    for step in (snap, 1):
        yaws = axis_values(max_yaw, step, fixed_yaw)
        pitches = axis_values(max_pitch, step, fixed_pitch)
        best: tuple[tuple[int, int, float, int, float, float], float, float] | None = None
        for p in pitches:
            for y in yaws:
                if check_fov_bounds(y, p, distance_m, width_m, height_m, fov_yaw, fov_pitch):
                    continue
                box = (y - hw, y + hw, p - hh, p + hh)
                if has_clear and rects_overlap(box, clear_box, 0.0):
                    continue
                overlap_count = sum(1 for ob in other_boxes if rects_overlap(box, ob))
                # Prefer 0 overlap, upper band or side wings, moderate yaw, comfortable pitch near clear boundary
                band = 0 if (not has_clear or p - hh >= clear_pmax - FOV_EPS or abs(y) - hw >= clear_yaw - FOV_EPS) else 1
                score = (overlap_count, band, abs(y), 0 if p >= 0 else 1, abs(p), y)
                if best is None or score < best[0]:
                    best = (score, y, p)
        if best is not None and best[0][0] == 0:
            return round(best[1], 2), round(best[2], 2)

    # Fallback: allow overlap if canvas is crowded, pick minimal overlap outside center-clear inside FOV
    yaws = axis_values(max_yaw, 1, fixed_yaw)
    pitches = axis_values(max_pitch, 1, fixed_pitch)
    best_fb: tuple[tuple[float, float, float], float, float] | None = None
    for p in pitches:
        for y in yaws:
            if check_fov_bounds(y, p, distance_m, width_m, height_m, fov_yaw, fov_pitch):
                continue
            box = (y - hw, y + hw, p - hh, p + hh)
            if has_clear and rects_overlap(box, clear_box, 0.0):
                continue
            overlap_area = 0.0
            for ob in other_boxes:
                ox = max(0.0, min(box[1], ob[1]) - max(box[0], ob[0]))
                oy = max(0.0, min(box[3], ob[3]) - max(box[2], ob[2]))
                overlap_area += ox * oy
            score = (round(overlap_area, 4), abs(y), abs(p))
            if best_fb is None or score < best_fb[0]:
                best_fb = (score, y, p)
    if best_fb is None:
        raise RuntimeError("No valid placement inside FOV bounds and outside center-clear zone.")
    return round(best_fb[1], 2), round(best_fb[2], 2)


def make_screen_id(custom_id: str, existing_screens: list[dict[str, Any]], override_id: str | None = None) -> str:
    """Create a unique `Screen.id` matching `^[a-z0-9-]{1,32}$`."""
    if override_id is not None:
        if not re.match(r"^[a-z0-9-]{1,32}$", override_id):
            raise RuntimeError(f"Invalid --screen-id '{override_id}': must match ^[a-z0-9-]{{1,32}}$")
        return override_id
    base = f"scr-{custom_id}"[:32].rstrip("-")
    used_other = {
        s.get("id")
        for s in existing_screens
        if not (s.get("kind") == "custom" and s.get("customId") == custom_id)
    }
    if base not in used_other:
        return base
    for i in range(2, 100):
        suffix = f"-{i}"
        cand = base[: 32 - len(suffix)].rstrip("-") + suffix
        if cand not in used_other:
            return cand
    raise RuntimeError("Unable to allocate unique screen ID")


def parse_secrets(raw_items: list[str] | None) -> dict[str, str]:
    """Parse `--secret source=value` pairs."""
    out: dict[str, str] = {}
    for item in raw_items or []:
        if "=" not in item:
            raise RuntimeError(f"Invalid --secret '{item}': expected SOURCE=VALUE")
        src, val = item.split("=", 1)
        src = src.strip()
        if not src:
            raise RuntimeError(f"Invalid --secret '{item}': empty source name")
        out[src] = val
    return out


def install_and_apply_secrets(
    base_url: str,
    doc: dict[str, Any],
    cli_secrets: dict[str, str],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Strip embedded Authorization, install via POST, then PUT secrets if any."""
    payload = copy.deepcopy(doc)
    embedded_auth = extract_and_strip_auth(payload)
    merged_secrets = {**embedded_auth, **cli_secrets}

    pkg_id = payload["id"]
    status, resp = api_request(base_url, "POST", "/api/custom-screens", payload)
    if status not in (200, 201):
        raise RuntimeError(f"Install failed ({format_api_error(status, resp)})")

    if merged_secrets:
        s_status, s_resp = api_request(base_url, "PUT", f"/api/custom-screens/{pkg_id}/secrets", merged_secrets)
        if s_status != 200:
            raise RuntimeError(f"Setting secrets failed ({format_api_error(s_status, s_resp)})")
    return resp, merged_secrets


def place_custom_screen(
    base_url: str,
    custom_id: str,
    *,
    yaw: float | None = None,
    pitch: float | None = None,
    distance: float | None = None,
    width: float | None = None,
    height: float | None = None,
    title: str | None = None,
    screen_id: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Append or update a `kind: "custom"` screen on Panel and push `PUT /api/screens`."""
    c_status, custom_list = api_request(base_url, "GET", "/api/custom-screens")
    if c_status != 200 or not isinstance(custom_list, list):
        raise RuntimeError(f"Failed to query custom screens ({format_api_error(c_status, custom_list)})")
    pkg_meta = next((item for item in custom_list if item.get("id") == custom_id), None)
    if not pkg_meta:
        raise RuntimeError(f"Custom screen '{custom_id}' is not installed on Panel")
    if not pkg_meta.get("valid", True):
        raise RuntimeError(f"Custom screen '{custom_id}' is invalid: {pkg_meta.get('errors')}")

    st_status, state = api_request(base_url, "GET", "/api/state")
    if st_status != 200 or not isinstance(state, dict):
        raise RuntimeError(f"Failed to query state ({format_api_error(st_status, state)})")
    layout = state.get("layout") if isinstance(state.get("layout"), dict) else {}
    fov_yaw = float(layout.get("fovYawMaxDeg", DEFAULT_FOV_YAW))
    fov_pitch = float(layout.get("fovPitchMaxDeg", DEFAULT_FOV_PITCH))

    sc_status, screens = api_request(base_url, "GET", "/api/screens")
    if sc_status != 200 or not isinstance(screens, list):
        raise RuntimeError(f"Failed to query screens ({format_api_error(sc_status, screens)})")

    existing_idx = next(
        (
            i
            for i, s in enumerate(screens)
            if (screen_id and s.get("id") == screen_id)
            or (not screen_id and s.get("kind") == "custom" and s.get("customId") == custom_id)
        ),
        None,
    )
    existing = screens[existing_idx] if existing_idx is not None else None
    other_screens = [s for i, s in enumerate(screens) if i != existing_idx]

    pkg_size = pkg_meta.get("size") or {"widthM": 0.9, "heightM": 0.22}
    use_dist = float(distance if distance is not None else (existing.get("distanceM") if existing else DEFAULT_DISTANCE_M))
    use_w = float(width if width is not None else pkg_size["widthM"])
    use_h = float(height if height is not None else pkg_size["heightM"])

    if yaw is not None and pitch is not None:
        use_yaw, use_pitch = float(yaw), float(pitch)
    elif existing is not None and yaw is None and pitch is None:
        ey, ep = float(existing["yawDeg"]), float(existing["pitchDeg"])
        if not check_fov_bounds(ey, ep, use_dist, use_w, use_h, fov_yaw, fov_pitch) and not check_center_clear(
            ey, ep, use_dist, use_w, use_h, layout
        ):
            use_yaw, use_pitch = ey, ep
        else:
            use_yaw, use_pitch = choose_free_spot(other_screens, layout, use_dist, use_w, use_h)
    else:
        use_yaw, use_pitch = choose_free_spot(
            other_screens,
            layout,
            use_dist,
            use_w,
            use_h,
            fixed_yaw=yaw,
            fixed_pitch=pitch,
        )

    fov_errors = check_fov_bounds(use_yaw, use_pitch, use_dist, use_w, use_h, fov_yaw, fov_pitch)
    if fov_errors:
        raise RuntimeError("Placement outside FOV bounds: " + "; ".join(fov_errors))
    clear_errors = check_center_clear(use_yaw, use_pitch, use_dist, use_w, use_h, layout)
    if clear_errors:
        raise RuntimeError("Placement occludes center-clear zone: " + "; ".join(clear_errors))

    if existing is None and len(screens) >= MAX_SCREENS:
        raise RuntimeError(f"Cannot add screen: already at max {MAX_SCREENS} screens")

    resolved_id = (
        screen_id
        or (existing.get("id") if existing else None)
        or make_screen_id(custom_id, screens)
    )
    use_title = title if title is not None else (existing.get("title") if existing else pkg_meta.get("name"))
    if isinstance(use_title, str) and len(use_title) > 24:
        use_title = use_title[:24]

    screen_obj = {
        "id": resolved_id,
        "slot": "free",
        "kind": "custom",
        "title": use_title,
        "yawDeg": use_yaw,
        "pitchDeg": use_pitch,
        "distanceM": use_dist,
        "widthM": use_w,
        "heightM": use_h,
        "deckPageIndex": None,
        "noteText": None,
        "customId": custom_id,
        "widgets": None,
    }
    next_screens = list(screens)
    if existing_idx is not None:
        next_screens[existing_idx] = screen_obj
    else:
        next_screens.append(screen_obj)

    put_status, put_resp = api_request(base_url, "PUT", "/api/screens", next_screens)
    if put_status != 200:
        raise RuntimeError(f"PUT /api/screens failed ({format_api_error(put_status, put_resp)})")
    return screen_obj, {"fovYawMaxDeg": fov_yaw, "fovPitchMaxDeg": fov_pitch}


# ---------- Subcommands ----------


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.file)
    result, _ = validate_file(path, fix_strip_auth=args.fix_strip_auth, reject_auth=True)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if result.get("strippedAuthorization"):
            print(f"Stripped Authorization header(s) from {path}: {', '.join(result.get('strippedSources', []))}")
        if result["ok"]:
            hosts = ", ".join(result.get("hosts") or []) or "none"
            print(f"OK: {path} (id={result['id']}, nodes={result['nodes']}, depth={result['maxDepth']}, hosts={hosts})")
        else:
            print(f"INVALID: {path}")
            for err in result["errors"]:
                print(f"  - {err}")
        for warn in result.get("warnings") or []:
            print(f"  ! warning: {warn}")
    return 0 if result["ok"] else 1


def cmd_preview(args: argparse.Namespace) -> int:
    target = args.target
    secrets = parse_secrets(args.secret)
    candidate = Path(target)
    installed_meta = None
    if candidate.is_file():
        doc_res, doc = validate_file(candidate, fix_strip_auth=False, reject_auth=False)
        if not doc_res["ok"] or doc is None:
            raise RuntimeError("Local validation failed:\n  - " + "\n  - ".join(doc_res["errors"]))
        ensure_panel_ready(args.url)
        installed_meta, _ = install_and_apply_secrets(args.url, doc, secrets)
        custom_id = doc["id"]
    elif target.endswith(".sdscreen") or "/" in target or "\\" in target:
        raise RuntimeError(f"File not found: {target}")
    else:
        ensure_panel_ready(args.url)
        custom_id = target

    status, preview = api_request(args.url, "POST", f"/api/custom-screens/{custom_id}/preview")
    if status != 200 or not isinstance(preview, dict):
        raise RuntimeError(f"Preview failed ({format_api_error(status, preview)})")

    if args.json:
        out = dict(preview)
        if installed_meta is not None:
            out["installed"] = installed_meta
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    print(f"Preview: {custom_id}")
    errors = preview.get("errors") or []
    if errors:
        print("Source errors:")
        for err in errors:
            print(f"  - {err}")
    data = preview.get("data") or {}
    print("Resolved source data:")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    rendered = render_preview_lines(preview.get("template") or {}, data)
    if rendered:
        print("Simulated template output:")
        for line in rendered:
            print(f"  {line}")
    return 0


def cmd_upload(args: argparse.Namespace) -> int:
    path = Path(args.file)
    cli_secrets = parse_secrets(args.secret)
    doc_res, doc = validate_file(path, fix_strip_auth=False, reject_auth=False)
    if not doc_res["ok"] or doc is None:
        if args.json:
            print(json.dumps(doc_res, ensure_ascii=False, indent=2))
        else:
            print(f"INVALID: {path}")
            for err in doc_res["errors"]:
                print(f"  - {err}")
        return 1

    ensure_panel_ready(args.url)
    auth_sources = find_auth_headers(doc)
    resp, applied_secrets = install_and_apply_secrets(args.url, doc, cli_secrets)
    pkg_id = doc["id"]

    placed_screen = None
    fov_info = None
    if args.place or args.yaw is not None or args.pitch is not None or args.distance is not None:
        placed_screen, fov_info = place_custom_screen(
            args.url,
            pkg_id,
            yaw=args.yaw,
            pitch=args.pitch,
            distance=args.distance,
            title=args.title,
        )

    if args.json:
        out = {
            "ok": True,
            "package": resp.get("package"),
            "hosts": resp.get("hosts", []),
            "strippedAuthorization": bool(auth_sources),
            "appliedSecrets": sorted(applied_secrets.keys()),
            "placed": placed_screen,
            "fov": fov_info,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"Uploaded '{pkg_id}' (hosts: {', '.join(resp.get('hosts') or []) or 'none'})")
        if auth_sources:
            print(
                f"Note: stripped Authorization from package source(s) [{', '.join(auth_sources)}] "
                "and saved via PUT /secrets"
            )
        if applied_secrets:
            print(f"Secrets configured for source(s): {', '.join(sorted(applied_secrets.keys()))}")
        if placed_screen:
            hw = half_angle_deg(placed_screen["widthM"], placed_screen["distanceM"])
            hh = half_angle_deg(placed_screen["heightM"], placed_screen["distanceM"])
            print(
                f"Placed screen '{placed_screen['id']}' (slot={placed_screen['slot']}): "
                f"yaw={placed_screen['yawDeg']}° (±{hw:.1f}°), pitch={placed_screen['pitchDeg']}° (±{hh:.1f}°), "
                f"dist={placed_screen['distanceM']}m, size={placed_screen['widthM']}×{placed_screen['heightM']}m"
            )
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    health = ensure_panel_ready(args.url)
    c_status, custom_list = api_request(args.url, "GET", "/api/custom-screens")
    s_status, screens = api_request(args.url, "GET", "/api/screens")
    st_status, state = api_request(args.url, "GET", "/api/state")
    if c_status != 200 or s_status != 200 or st_status != 200:
        raise RuntimeError("Failed to fetch Panel lists")
    layout = state.get("layout") if isinstance(state, dict) else {}
    fov_yaw = layout.get("fovYawMaxDeg", DEFAULT_FOV_YAW)
    fov_pitch = layout.get("fovPitchMaxDeg", DEFAULT_FOV_PITCH)

    if args.json:
        print(
            json.dumps(
                {
                    "health": health,
                    "fov": {"fovYawMaxDeg": fov_yaw, "fovPitchMaxDeg": fov_pitch},
                    "customScreens": custom_list,
                    "screens": screens,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    print(f"Panel v{health.get('version')} at {args.url} (FOV ±{fov_yaw}° × ±{fov_pitch}°)")
    print(f"\nInstalled custom packages ({len(custom_list)}):")
    for item in custom_list:
        tag = "builtin" if item.get("builtin") else "custom"
        hidden = " [hidden]" if item.get("hidden") else ""
        sz = item.get("size") or {}
        sec = ", ".join(item.get("secrets") or [])
        sec_info = f" secrets=[{sec}]" if sec else ""
        print(
            f"  - {item.get('id')} ({item.get('name')}) v{item.get('version')} [{tag}{hidden}] "
            f"{sz.get('widthM')}×{sz.get('heightM')}m{sec_info}"
        )
    print(f"\nPlaced screens ({len(screens)}/{MAX_SCREENS}):")
    for s in screens:
        hw = half_angle_deg(float(s["widthM"]), float(s["distanceM"]))
        hh = half_angle_deg(float(s["heightM"]), float(s["distanceM"]))
        extra = f" customId={s['customId']}" if s.get("customId") else ""
        print(
            f"  - {s['id']} kind={s['kind']} slot={s.get('slot', 'free')}{extra} "
            f"yaw={s['yawDeg']}°(±{hw:.1f}°) pitch={s['pitchDeg']}°(±{hh:.1f}°) "
            f"d={s['distanceM']}m {s['widthM']}×{s['heightM']}m"
        )
    return 0


def cmd_place(args: argparse.Namespace) -> int:
    ensure_panel_ready(args.url)
    screen_obj, fov_info = place_custom_screen(
        args.url,
        args.custom_id,
        yaw=args.yaw,
        pitch=args.pitch,
        distance=args.distance,
        width=args.width,
        height=args.height,
        title=args.title,
        screen_id=args.screen_id,
    )
    if args.json:
        print(json.dumps({"ok": True, "screen": screen_obj, "fov": fov_info}, ensure_ascii=False, indent=2))
    else:
        hw = half_angle_deg(screen_obj["widthM"], screen_obj["distanceM"])
        hh = half_angle_deg(screen_obj["heightM"], screen_obj["distanceM"])
        print(
            f"Placed '{screen_obj['customId']}' as '{screen_obj['id']}' (slot={screen_obj['slot']}): "
            f"yaw={screen_obj['yawDeg']}° (±{hw:.1f}°), pitch={screen_obj['pitchDeg']}° (±{hh:.1f}°), "
            f"dist={screen_obj['distanceM']}m, size={screen_obj['widthM']}×{screen_obj['heightM']}m"
        )
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    ensure_panel_ready(args.url)
    status, resp = api_request(args.url, "DELETE", f"/api/custom-screens/{args.custom_id}")
    if status != 200:
        raise RuntimeError(f"Delete failed ({format_api_error(status, resp)})")
    if args.json:
        print(json.dumps(resp, ensure_ascii=False, indent=2))
    else:
        print(f"Deleted '{args.custom_id}' (removedScreens={resp.get('removedScreens', 0)})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="spatialdock_widget.py",
        description="Validate, preview, upload, and place SpatialDock .sdscreen custom widgets.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate a .sdscreen package locally")
    p_val.add_argument("file", help="Path to .sdscreen JSON file")
    p_val.add_argument(
        "--fix-strip-auth",
        action="store_true",
        help="Strip any headers.Authorization in-place before validating",
    )
    p_val.add_argument("--json", action="store_true", help="Output JSON")
    p_val.set_defaults(func=cmd_validate)

    p_prev = sub.add_parser("preview", help="Preview resolved data and simulated layout via Panel")
    p_prev.add_argument("target", help="Installed custom-id OR path to .sdscreen file to install & preview")
    p_prev.add_argument("--url", default=DEFAULT_URL, help=f"SpatialDock Panel URL (default {DEFAULT_URL})")
    p_prev.add_argument("--secret", action="append", help="Secret SOURCE=AuthorizationValue (repeatable)")
    p_prev.add_argument("--json", action="store_true", help="Output JSON")
    p_prev.set_defaults(func=cmd_preview)

    p_up = sub.add_parser("upload", help="Validate, upload, configure secrets, and optionally place widget")
    p_up.add_argument("file", help="Path to .sdscreen JSON file")
    p_up.add_argument("--url", default=DEFAULT_URL, help=f"SpatialDock Panel URL (default {DEFAULT_URL})")
    p_up.add_argument("--secret", action="append", help="Secret SOURCE=AuthorizationValue (repeatable)")
    p_up.add_argument("--place", action="store_true", help="Also place onto SpatialDock canvas inside FOV")
    p_up.add_argument("--yaw", type=float, help="Target yaw in degrees")
    p_up.add_argument("--pitch", type=float, help="Target pitch in degrees")
    p_up.add_argument("--distance", type=float, help="Target distance in meters (0.8..4.0)")
    p_up.add_argument("--title", help="Optional display title override (<= 24 chars)")
    p_up.add_argument("--json", action="store_true", help="Output JSON")
    p_up.set_defaults(func=cmd_upload)

    p_list = sub.add_parser("list", help="List installed custom packages and placed spatial screens")
    p_list.add_argument("--url", default=DEFAULT_URL, help=f"SpatialDock Panel URL (default {DEFAULT_URL})")
    p_list.add_argument("--json", action="store_true", help="Output JSON")
    p_list.set_defaults(func=cmd_list)

    p_place = sub.add_parser("place", help="Place or move an installed custom widget in spatial FOV")
    p_place.add_argument("custom_id", help="Installed custom screen ID")
    p_place.add_argument("--url", default=DEFAULT_URL, help=f"SpatialDock Panel URL (default {DEFAULT_URL})")
    p_place.add_argument("--yaw", type=float, help="Target yaw in degrees")
    p_place.add_argument("--pitch", type=float, help="Target pitch in degrees")
    p_place.add_argument("--distance", type=float, help="Distance in meters (0.8..4.0)")
    p_place.add_argument("--width", type=float, help="Width override in meters (0.2..2.0)")
    p_place.add_argument("--height", type=float, help="Height override in meters (0.1..1.5)")
    p_place.add_argument("--title", help="Optional display title override (<= 24 chars)")
    p_place.add_argument("--screen-id", help="Optional placed Screen.id override (^[a-z0-9-]{1,32}$)")
    p_place.add_argument("--json", action="store_true", help="Output JSON")
    p_place.set_defaults(func=cmd_place)

    p_del = sub.add_parser("delete", help="Uninstall a custom widget and remove its placed screens")
    p_del.add_argument("custom_id", help="Installed custom screen ID")
    p_del.add_argument("--url", default=DEFAULT_URL, help=f"SpatialDock Panel URL (default {DEFAULT_URL})")
    p_del.add_argument("--json", action="store_true", help="Output JSON")
    p_del.set_defaults(func=cmd_delete)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except RuntimeError as exc:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
