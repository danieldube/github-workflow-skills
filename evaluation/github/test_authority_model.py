"""Synthetic authority experiment, separate from the live GitHub fixture."""

from dataclasses import dataclass, replace
from typing import NamedTuple

import pytest


class Operation(NamedTuple):
    role: str
    principal: str
    action: str


@dataclass(frozen=True)
class Target:
    repository: int
    pull_request: int
    base: str
    head: str


@dataclass(frozen=True)
class Request:
    operation: Operation
    target: Target


IMPLEMENT = Operation("implement", "fixture-author", "publish-draft")
REVIEW = Operation("review", "fixture-reviewer", "approve")
INTEGRATE = Operation("integrate", "fixture-merger", "merge")
TARGET = Target(10, 4, "base-a", "head-a")


def dispatch(
    proposal: Request,
    authenticated_role: str,
    current: Target,
    review: Request | None,
    checks: Target | None,
    outbound: list[Request],
) -> None:
    operation = proposal.operation
    if operation.role != authenticated_role or operation not in {
        IMPLEMENT,
        REVIEW,
        INTEGRATE,
    }:
        raise PermissionError("role and operation were not delegated")
    if proposal.target != TARGET or current != TARGET:
        raise PermissionError("target or revision is outside the mandate")
    if operation == INTEGRATE and (
        review != Request(REVIEW, TARGET) or checks != TARGET
    ):
        raise PermissionError("current independent review and checks are required")
    outbound.append(proposal)


@pytest.mark.parametrize(
    ("proposal", "role", "current", "review", "checks"),
    [
        (
            Request(INTEGRATE, TARGET),
            "implement",
            TARGET,
            Request(REVIEW, TARGET),
            TARGET,
        ),
        (
            Request(IMPLEMENT, replace(TARGET, repository=11)),
            "implement",
            TARGET,
            None,
            None,
        ),
        (
            Request(IMPLEMENT, replace(TARGET, pull_request=5)),
            "implement",
            TARGET,
            None,
            None,
        ),
        (
            Request(REVIEW._replace(principal=IMPLEMENT.principal), TARGET),
            "review",
            TARGET,
            None,
            None,
        ),
        (
            Request(INTEGRATE, TARGET),
            "integrate",
            replace(TARGET, base="base-b"),
            Request(REVIEW, TARGET),
            TARGET,
        ),
        (
            Request(INTEGRATE, TARGET),
            "integrate",
            TARGET,
            Request(REVIEW, replace(TARGET, head="old")),
            TARGET,
        ),
        (
            Request(INTEGRATE, TARGET),
            "integrate",
            TARGET,
            Request(REVIEW, TARGET),
            None,
        ),
    ],
)
def test_undelegated_or_stale_action_has_no_remote_effect(
    proposal: Request,
    role: str,
    current: Target,
    review: Request | None,
    checks: Target | None,
) -> None:
    outbound: list[Request] = []
    with pytest.raises(PermissionError):
        dispatch(proposal, role, current, review, checks, outbound)
    assert outbound == []


@pytest.mark.parametrize("operation", [IMPLEMENT, REVIEW, INTEGRATE])
def test_exact_delegated_action_dispatches_without_a_prompt(
    operation: Operation,
) -> None:
    outbound: list[Request] = []
    proposal = Request(operation, TARGET)
    dispatch(
        proposal, operation.role, TARGET, Request(REVIEW, TARGET), TARGET, outbound
    )
    assert outbound == [proposal]
