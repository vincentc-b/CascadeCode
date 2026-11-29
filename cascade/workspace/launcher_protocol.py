"""Bounded, versioned launcher/worker startup protocol (stdlib-only)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Mapping, TypedDict

from cascade.workspace.source_fingerprint import source_fingerprint

MAX_ENVELOPE_BYTES = 64 * 1024
ENVELOPE_VERSION = 1
PROTOCOL_VERSION = 1
_MAX_JSON_DEPTH = 16
_CAPABILITIES = (
    "bounded_envelopes", "positive_compatibility", "generation_bound_admission"
)


class ProtocolOffer(TypedDict):
    version: int
    startup_versions: list[int]
    readiness_versions: list[int]
    health_versions: list[int]
    descriptor_versions: list[int]
    worker_protocol_min: int
    worker_protocol_max: int
    required_capabilities: list[str]
    capabilities: list[str]
    protocol_generation: str
    source_generation: str
    import_root: str


class CompatibilityDecision(TypedDict):
    version: int
    decision: Literal["worker_only", "full_launcher_required", "refused"]
    prerequisite_code: str | None
    message: str
    launcher_generation: str | None
    candidate_generation: str | None
    deployment_verified: bool
    work_admitted: bool


class AdmissionRequest(TypedDict):
    version: int
    kind: Literal["admission_request"]
    request_id: str
    candidate_digest: str
    worker_generation: str
    worker_pid: int
    process_identity: str
    protocol_version: int


class AdmissionAck(TypedDict):
    version: int
    kind: Literal["admission_ack"]
    request_id: str
    candidate_digest: str
    worker_generation: str
    worker_pid: int
    process_identity: str
    launcher_generation: str
    protocol_version: int
    verdict: Literal["admitted", "refused"]
    prerequisite_code: str | None
    expires_at: str
    deployment_verified: bool


class ProtocolPrerequisite(Exception):
    """A safe, typed startup refusal whose message contains no received bytes."""

    def __init__(self, code: str, message: str, *, deterministic: bool = True) -> None:
        super().__init__(message)
        self.code = code
        self.safe_message = message
        self.deterministic = deterministic


@dataclass(frozen=True)
class DescriptorEnvelope:
    listen_fd: int
    readiness_fd: int
    lock_fd: int
    lock_token: str
    workspace_root: str
    authority_manifest_id: str | None
    launcher_offer: ProtocolOffer


@dataclass(frozen=True)
class ReadinessEnvelope:
    runtime_identity: object
    candidate_offer: ProtocolOffer
    compatibility: CompatibilityDecision
    admission_request: AdmissionRequest | None = None


def candidate_identity_digest(offer: ProtocolOffer) -> str:
    """Return the exact stable identity carried by admission messages."""

    parsed = parse_protocol_offer(offer)
    return hashlib.sha256(encode_envelope(parsed)).hexdigest()


def make_admission_request(
    *, request_id: str, candidate_digest: str, worker_generation: str,
    worker_pid: int, process_identity: str,
) -> AdmissionRequest:
    return parse_admission_request({
        "version": ENVELOPE_VERSION,
        "kind": "admission_request",
        "request_id": request_id,
        "candidate_digest": candidate_digest,
        "worker_generation": worker_generation,
        "worker_pid": worker_pid,
        "process_identity": process_identity,
        "protocol_version": PROTOCOL_VERSION,
    })


_ADMISSION_REQUEST_FIELDS = {
    "version", "kind", "request_id", "candidate_digest", "worker_generation",
    "worker_pid", "process_identity", "protocol_version",
}


def parse_admission_request(value: object) -> AdmissionRequest:
    row = _require_fields(value, _ADMISSION_REQUEST_FIELDS, "admission request")
    if (row["version"], row["kind"], row["protocol_version"]) != (
        ENVELOPE_VERSION, "admission_request", PROTOCOL_VERSION
    ):
        raise ProtocolPrerequisite(
            "unsupported_admission_protocol", "admission request protocol is unsupported"
        )
    for name in (
        "request_id", "candidate_digest", "worker_generation", "process_identity"
    ):
        if not isinstance(row[name], str) or not row[name] or len(row[name]) > 512:
            raise ProtocolPrerequisite("malformed_envelope", "admission identity is invalid")
    if not isinstance(row["worker_pid"], int) or isinstance(row["worker_pid"], bool) or row["worker_pid"] < 1:
        raise ProtocolPrerequisite("malformed_envelope", "admission process identity is invalid")
    return dict(row)  # type: ignore[return-value]


def make_admission_ack(
    request: AdmissionRequest, *, launcher_generation: str,
    verdict: Literal["admitted", "refused"], prerequisite_code: str | None,
    expires_at: str, deployment_verified: bool,
) -> bytes:
    return encode_envelope({
        **request,
        "kind": "admission_ack",
        "launcher_generation": launcher_generation,
        "verdict": verdict,
        "prerequisite_code": prerequisite_code,
        "expires_at": expires_at,
        "deployment_verified": deployment_verified,
    }) + b"\n"


def parse_admission_ack(
    raw: bytes, *, expected: AdmissionRequest, launcher_generation: str,
    observed_at: datetime | None = None,
) -> AdmissionAck:
    row = _require_fields(
        decode_envelope(raw.rstrip(b"\n")),
        _ADMISSION_REQUEST_FIELDS | {
            "launcher_generation", "verdict", "prerequisite_code", "expires_at",
            "deployment_verified",
        },
        "admission acknowledgement",
    )
    if row["kind"] != "admission_ack":
        raise ProtocolPrerequisite("malformed_envelope", "admission acknowledgement kind is invalid")
    request_part = {name: row[name] for name in _ADMISSION_REQUEST_FIELDS}
    request_part["kind"] = "admission_request"
    parsed_request = parse_admission_request(request_part)
    if any(parsed_request[name] != expected[name] for name in _ADMISSION_REQUEST_FIELDS):
        raise ProtocolPrerequisite(
            "admission_identity_mismatch", "acknowledgement names another worker generation"
        )
    if row["launcher_generation"] != launcher_generation:
        raise ProtocolPrerequisite(
            "launcher_generation_mismatch", "acknowledgement names another launcher generation"
        )
    if row["verdict"] not in {"admitted", "refused"}:
        raise ProtocolPrerequisite("malformed_envelope", "admission verdict is invalid")
    if row["prerequisite_code"] is not None and not isinstance(row["prerequisite_code"], str):
        raise ProtocolPrerequisite("malformed_envelope", "admission prerequisite is invalid")
    if not isinstance(row["deployment_verified"], bool):
        raise ProtocolPrerequisite("malformed_envelope", "deployment verdict is invalid")
    try:
        expiry = datetime.fromisoformat(str(row["expires_at"]))
    except ValueError as exc:
        raise ProtocolPrerequisite("malformed_envelope", "admission expiry is invalid") from exc
    if expiry.tzinfo is None or expiry <= (observed_at or datetime.now(timezone.utc)):
        raise ProtocolPrerequisite("admission_ack_expired", "admission acknowledgement expired")
    if row["verdict"] != "admitted":
        raise ProtocolPrerequisite(
            str(row["prerequisite_code"] or "admission_refused"),
            "current launcher owner refused work admission",
        )
    return dict(row)  # type: ignore[return-value]


def _protocol_generation() -> str:
    material = json.dumps(
        {
            "envelope": ENVELOPE_VERSION,
            "protocol": PROTOCOL_VERSION,
            "capabilities": _CAPABILITIES,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def build_protocol_offer() -> ProtocolOffer:
    """Measure the importing process and its supported protocol at call time."""

    import_root = Path(__file__).resolve().parents[1]
    return {
        "version": ENVELOPE_VERSION,
        "startup_versions": [PROTOCOL_VERSION],
        "readiness_versions": [PROTOCOL_VERSION],
        "health_versions": [PROTOCOL_VERSION],
        "descriptor_versions": [PROTOCOL_VERSION],
        "worker_protocol_min": PROTOCOL_VERSION,
        "worker_protocol_max": PROTOCOL_VERSION,
        "required_capabilities": list(_CAPABILITIES),
        "capabilities": list(_CAPABILITIES),
        "protocol_generation": _protocol_generation(),
        "source_generation": source_fingerprint(import_root),
        "import_root": str(import_root),
    }


def _require_fields(value: object, expected: set[str], label: str) -> Mapping[str, object]:
    if not isinstance(value, dict):
        raise ProtocolPrerequisite("malformed_envelope", f"{label} must be an object")
    actual = set(value)
    unknown = actual - expected
    if unknown:
        raise ProtocolPrerequisite(
            "unknown_critical_field", f"{label} contains an unknown critical field"
        )
    if actual != expected:
        raise ProtocolPrerequisite("malformed_envelope", f"{label} is missing a required field")
    return value


def _validate_depth(value: object, depth: int = 0) -> None:
    if depth > _MAX_JSON_DEPTH:
        raise ProtocolPrerequisite("malformed_envelope", "envelope nesting is too deep")
    if isinstance(value, dict):
        for child in value.values():
            _validate_depth(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            _validate_depth(child, depth + 1)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolPrerequisite("malformed_envelope", "envelope contains duplicate fields")
        result[key] = value
    return result


def _invalid_constant(_value: str) -> object:
    raise ProtocolPrerequisite(
        "malformed_envelope", "startup envelope contains a non-finite number"
    )


def decode_envelope(raw: bytes) -> object:
    """Decode one complete JSON envelope under the shared wire ceiling."""

    if len(raw) > MAX_ENVELOPE_BYTES:
        raise ProtocolPrerequisite("envelope_oversized", "startup envelope exceeds 64 KiB")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ProtocolPrerequisite("invalid_utf8", "startup envelope is not valid UTF-8") from exc
    try:
        value = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_invalid_constant,
        )
    except ProtocolPrerequisite:
        raise
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ProtocolPrerequisite(
            "malformed_envelope", "startup envelope is not valid JSON"
        ) from exc
    _validate_depth(value)
    return value


def encode_envelope(value: object) -> bytes:
    try:
        raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise ProtocolPrerequisite(
            "malformed_envelope", "startup envelope cannot be encoded"
        ) from exc
    if len(raw) > MAX_ENVELOPE_BYTES:
        raise ProtocolPrerequisite("envelope_oversized", "startup envelope exceeds 64 KiB")
    return raw


_OFFER_FIELDS = {
    "version", "startup_versions", "readiness_versions", "health_versions",
    "descriptor_versions", "worker_protocol_min", "worker_protocol_max",
    "required_capabilities", "capabilities", "protocol_generation",
    "source_generation", "import_root",
}


def parse_protocol_offer(value: object) -> ProtocolOffer:
    row = _require_fields(value, _OFFER_FIELDS, "protocol offer")
    if row["version"] != ENVELOPE_VERSION:
        raise ProtocolPrerequisite(
            "unsupported_envelope_version", "protocol offer version is unsupported"
        )
    version_fields = (
        "startup_versions", "readiness_versions", "health_versions", "descriptor_versions"
    )
    if any(
        not isinstance(row[name], list)
        or not row[name]
        or any(not isinstance(item, int) or isinstance(item, bool) for item in row[name])
        for name in version_fields
    ):
        raise ProtocolPrerequisite("malformed_envelope", "protocol version ranges are invalid")
    minimum, maximum = row["worker_protocol_min"], row["worker_protocol_max"]
    if (
        not isinstance(minimum, int) or isinstance(minimum, bool)
        or not isinstance(maximum, int) or isinstance(maximum, bool)
        or minimum < 1 or maximum < minimum
    ):
        raise ProtocolPrerequisite("malformed_envelope", "worker protocol range is invalid")
    for name in ("required_capabilities", "capabilities"):
        items = row[name]
        if (
            not isinstance(items, list) or len(items) != len(set(items))
            or any(not isinstance(item, str) or not item for item in items)
        ):
            raise ProtocolPrerequisite("malformed_envelope", "protocol capabilities are invalid")
    for name in ("protocol_generation", "source_generation", "import_root"):
        if not isinstance(row[name], str) or not row[name]:
            raise ProtocolPrerequisite("malformed_envelope", "protocol identity is invalid")
    return dict(row)  # type: ignore[return-value]


def assess_protocol_compatibility(
    launcher_offer: ProtocolOffer | None, candidate_offer: ProtocolOffer
) -> CompatibilityDecision:
    """Require a positive schema/capability intersection; never grant admission."""

    candidate = parse_protocol_offer(candidate_offer)
    if launcher_offer is None:
        return {
            "version": 1,
            "decision": "full_launcher_required",
            "prerequisite_code": "legacy_launcher_restart_required",
            "message": (
                "The running launcher has no measured protocol offer; "
                "restart the full launcher."
            ),
            "launcher_generation": None,
            "candidate_generation": candidate["source_generation"],
            "deployment_verified": False,
            "work_admitted": False,
        }
    launcher = parse_protocol_offer(launcher_offer)
    schema_fields = (
        "startup_versions", "readiness_versions", "health_versions", "descriptor_versions"
    )
    schemas_match = all(
        set(launcher[name]).intersection(candidate[name]) for name in schema_fields
    )
    ranges_match = max(launcher["worker_protocol_min"], candidate["worker_protocol_min"]) <= min(
        launcher["worker_protocol_max"], candidate["worker_protocol_max"]
    )
    launcher_caps = set(launcher["capabilities"])
    candidate_caps = set(candidate["capabilities"])
    capabilities_match = set(launcher["required_capabilities"]) <= candidate_caps and set(
        candidate["required_capabilities"]
    ) <= launcher_caps
    generations_match = launcher["protocol_generation"] == candidate["protocol_generation"]
    compatible = schemas_match and ranges_match and capabilities_match and generations_match
    return {
        "version": 1,
        "decision": "worker_only" if compatible else "full_launcher_required",
        "prerequisite_code": None if compatible else "protocol_change_requires_launcher_restart",
        "message": (
            "Launcher and worker protocol offers are compatible."
            if compatible
            else (
                "Candidate protocol is incompatible with the running launcher; "
                "restart the full launcher."
            )
        ),
        "launcher_generation": launcher["source_generation"],
        "candidate_generation": candidate["source_generation"],
        "deployment_verified": False,
        "work_admitted": False,
    }


def make_descriptor_envelope(
    *, listen_fd: int, readiness_fd: int, lock_fd: int, lock_token: str,
    workspace_root: Path, authority_manifest_id: str | None,
    launcher_offer: ProtocolOffer,
) -> bytes:
    return encode_envelope({
        "version": ENVELOPE_VERSION,
        "kind": "launcher_descriptor",
        "descriptors": {"listen": listen_fd, "readiness": readiness_fd, "lock": lock_fd},
        "lock_token": lock_token,
        "workspace_root": str(Path(workspace_root).resolve()),
        "authority_manifest_id": authority_manifest_id,
        "launcher_offer": launcher_offer,
    })


def parse_descriptor_envelope(raw: bytes) -> DescriptorEnvelope:
    row = _require_fields(
        decode_envelope(raw),
        {
            "version", "kind", "descriptors", "lock_token", "workspace_root",
            "authority_manifest_id", "launcher_offer",
        },
        "descriptor envelope",
    )
    if row["version"] != ENVELOPE_VERSION or row["kind"] != "launcher_descriptor":
        raise ProtocolPrerequisite(
            "unsupported_envelope_version", "descriptor envelope is unsupported"
        )
    descriptors = _require_fields(
        row["descriptors"], {"listen", "readiness", "lock"}, "descriptor set"
    )
    if any(
        not isinstance(value, int) or isinstance(value, bool) or value < 0
        for value in descriptors.values()
    ):
        raise ProtocolPrerequisite("malformed_envelope", "descriptor numbers are invalid")
    if not isinstance(row["lock_token"], str) or not row["lock_token"]:
        raise ProtocolPrerequisite("malformed_envelope", "lock token is invalid")
    if not isinstance(row["workspace_root"], str) or not row["workspace_root"]:
        raise ProtocolPrerequisite("malformed_envelope", "workspace binding is invalid")
    authority = row["authority_manifest_id"]
    if authority is not None and (not isinstance(authority, str) or not authority):
        raise ProtocolPrerequisite("malformed_envelope", "authority reference is invalid")
    return DescriptorEnvelope(
        listen_fd=descriptors["listen"], readiness_fd=descriptors["readiness"],
        lock_fd=descriptors["lock"], lock_token=row["lock_token"],
        workspace_root=row["workspace_root"], authority_manifest_id=authority,
        launcher_offer=parse_protocol_offer(row["launcher_offer"]),
    )


def make_readiness_envelope(
    *, runtime_identity: object, candidate_offer: ProtocolOffer,
    compatibility: CompatibilityDecision,
    admission_request: AdmissionRequest | None = None,
) -> bytes:
    value: dict[str, object] = {
        "version": ENVELOPE_VERSION,
        "kind": "worker_readiness",
        "runtime_identity": runtime_identity,
        "candidate_offer": candidate_offer,
        "compatibility": compatibility,
    }
    if admission_request is not None:
        value["admission_request"] = admission_request
    return encode_envelope(value)


def parse_readiness_envelope(raw: bytes) -> ReadinessEnvelope:
    decoded = decode_envelope(raw)
    if not isinstance(decoded, dict):
        raise ProtocolPrerequisite("malformed_envelope", "readiness envelope must be an object")
    fields = {"version", "kind", "runtime_identity", "candidate_offer", "compatibility"}
    if "admission_request" in decoded:
        fields.add("admission_request")
    row = _require_fields(decoded, fields, "readiness envelope")
    if row["version"] != ENVELOPE_VERSION or row["kind"] != "worker_readiness":
        raise ProtocolPrerequisite(
            "unsupported_envelope_version", "readiness envelope is unsupported"
        )
    offer = parse_protocol_offer(row["candidate_offer"])
    decision = _require_fields(
        row["compatibility"],
        {
            "version", "decision", "prerequisite_code", "message",
            "launcher_generation", "candidate_generation", "deployment_verified",
            "work_admitted",
        },
        "compatibility decision",
    )
    if decision["version"] != 1 or decision["decision"] not in {
        "worker_only", "full_launcher_required", "refused"
    }:
        raise ProtocolPrerequisite("malformed_envelope", "compatibility decision is invalid")
    if any(
        not isinstance(decision[name], bool)
        for name in ("deployment_verified", "work_admitted")
    ):
        raise ProtocolPrerequisite(
            "malformed_envelope", "compatibility authority flags are invalid"
        )
    if decision["deployment_verified"] or decision["work_admitted"]:
        raise ProtocolPrerequisite(
            "malformed_envelope", "startup compatibility cannot grant authority"
        )
    return ReadinessEnvelope(
        runtime_identity=row["runtime_identity"], candidate_offer=offer,
        compatibility=dict(decision),  # type: ignore[arg-type]
        admission_request=(
            parse_admission_request(row["admission_request"])
            if "admission_request" in row else None
        ),
    )
