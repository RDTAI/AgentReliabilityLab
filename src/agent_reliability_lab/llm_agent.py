"""Provider-neutral model boundary; no SDK import or network access here."""

from collections.abc import Callable, Sequence
from typing import Any

from .agents import Agent
from .models import Action, Termination, TraceEvent


class ModelProtocolError(ValueError):
    """The model response does not represent exactly one supported decision."""


class LLMAgent(Agent):
    """Inject a transport returning normalized decisions; transport owns API details.

    Request data deliberately excludes expected_state and environment internals.
    Construct a separate instance/transport for each independent evaluation run.
    """

    def __init__(self, transport: Callable[[dict[str, Any]], dict[str, Any]]):
        self.transport = transport

    def next_action(self, instruction: str, trace: Sequence[TraceEvent]):
        request = {
            "instruction": instruction,
            "trace": [{"step": e.step, "kind": e.kind, "payload": e.payload} for e in trace],
        }
        response = self.transport(request)
        if not isinstance(response, dict):
            raise ModelProtocolError("response must be an object")
        kind = response.get("type")
        if (
            kind == "action"
            and set(response) == {"type", "tool", "arguments"}
            and isinstance(response["tool"], str)
            and response["tool"].strip()
            and isinstance(response["arguments"], dict)
        ):
            return Action(response["tool"], response["arguments"])
        if (
            kind == "termination"
            and set(response) == {"type", "status", "message"}
            and response["status"] in ("completed", "failed", "needs_clarification")
            and isinstance(response["message"], str)
        ):
            return Termination(response["status"], response["message"])
        raise ModelProtocolError("expected exactly one action or structured termination")
