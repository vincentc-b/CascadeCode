"""Process-local worker admission state; persistence never opens this gate."""

from __future__ import annotations

import threading
from dataclasses import dataclass

from cascade.workspace.launcher_protocol import AdmissionAck, ProtocolPrerequisite


@dataclass(frozen=True)
class AdmissionSnapshot:
    transport_ready: bool
    host_observed: bool
    deployment_verified: bool
    work_admitted: bool
    prerequisite_code: str | None


class AdmissionGate:
    """One-shot gate owned by a single worker process generation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._host_observed = False
        self._deployment_verified = False
        self._work_admitted = False
        self._consumed = False
        self._prerequisite_code: str | None = "host_observation_required"

    def admit(self, acknowledgement: AdmissionAck) -> None:
        with self._lock:
            if self._consumed:
                raise ProtocolPrerequisite(
                    "admission_ack_replayed", "admission acknowledgement was already consumed"
                )
            self._consumed = True
            self._host_observed = True
            self._deployment_verified = acknowledgement["deployment_verified"]
            self._work_admitted = True
            self._prerequisite_code = None

    def refuse(self, code: str) -> None:
        with self._lock:
            self._consumed = True
            self._work_admitted = False
            self._prerequisite_code = code

    def require(self) -> None:
        with self._lock:
            if not self._work_admitted:
                raise ProtocolPrerequisite(
                    self._prerequisite_code or "work_admission_required",
                    "worker generation is not admitted for mutating work",
                )

    def snapshot(self) -> AdmissionSnapshot:
        with self._lock:
            return AdmissionSnapshot(
                transport_ready=True,
                host_observed=self._host_observed,
                deployment_verified=self._deployment_verified,
                work_admitted=self._work_admitted,
                prerequisite_code=self._prerequisite_code,
            )

