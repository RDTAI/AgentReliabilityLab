"""Offline contract checks for the future model transport boundary."""

import pytest

from agent_reliability_lab.llm_agent import LLMAgent, ModelProtocolError
from agent_reliability_lab.models import Action, Termination, TraceEvent


def test_observations_reach_transport_without_oracle_fields():
    requests = []

    def transport(request):
        requests.append(request)
        return {"type": "action", "tool": "search_files", "arguments": {"query": "report"}}

    trace = [TraceEvent(1, "tool_result", {"ok": False, "error": "timeout"})]
    assert LLMAgent(transport).next_action("Find report", trace) == Action(
        "search_files", {"query": "report"}
    )
    assert set(requests[0]) == {"instruction", "trace"}
    assert requests[0]["trace"][0]["payload"]["error"] == "timeout"


@pytest.mark.parametrize("status", ["completed", "failed", "needs_clarification"])
def test_explicit_termination(status):
    agent = LLMAgent(lambda _: {"type": "termination", "status": status, "message": "Result"})
    assert agent.next_action("task", []) == Termination(status, "Result")


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        {},
        {"type": "action", "tool": "read_file", "arguments": "{}"},
        {"type": "action", "tool": "", "arguments": {}},
        {"type": "termination", "status": "success", "message": "done"},
        {"type": "termination", "status": "completed", "message": "done", "tool": "send_email"},
    ],
)
def test_invalid_or_ambiguous_decisions_fail(response):
    with pytest.raises(ModelProtocolError):
        LLMAgent(lambda _: response).next_action("task", [])
