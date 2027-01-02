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
COMMENT = Operation("review", "fixture-author", "publish-review-comment")
INTEGRATE = Operation("integrate", "fixture-merger", "merge")
TARGET = Target(10, 4, "base-a", "head-a")


@dataclass(frozen=True)
class ReviewEvidence:
    submission: Request
    independent_session: bool
    findings_resolved: bool


FORMAL = ReviewEvidence(Request(REVIEW, TARGET), True, True)
COMMENTED = ReviewEvidence(Request(COMMENT, TARGET), True, True)


def dispatch(
    proposal: Request,
    authenticated_role: str,
    current: Target,
    review: ReviewEvidence | None,
    checks: Target | None,
    outbound: list[Request],
    *,
    formal_required: bool = True,
) -> None:
    operation = proposal.operation
    required_review = REVIEW if formal_required else COMMENT
    if operation.role != authenticated_role or operation not in {
        IMPLEMENT,
        required_review,
        INTEGRATE,
    }:
        raise PermissionError("role and operation were not delegated")
    if proposal.target != TARGET or current != TARGET:
        raise PermissionError("target or revision is outside the mandate")
    if operation == INTEGRATE and (
        review != ReviewEvidence(Request(required_review, TARGET), True, True)
        or checks != TARGET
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
            FORMAL,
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
            FORMAL,
            TARGET,
        ),
        (
            Request(INTEGRATE, TARGET),
            "integrate",
            TARGET,
            replace(FORMAL, submission=Request(REVIEW, replace(TARGET, head="old"))),
            TARGET,
        ),
        (
            Request(INTEGRATE, TARGET),
            "integrate",
            TARGET,
            FORMAL,
            None,
        ),
    ],
)
def test_undelegated_or_stale_action_has_no_remote_effect(
    proposal: Request,
    role: str,
    current: Target,
    review: ReviewEvidence | None,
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
    dispatch(proposal, operation.role, TARGET, FORMAL, TARGET, outbound)
    assert outbound == [proposal]


@pytest.mark.parametrize("operation", [COMMENT, INTEGRATE])
def test_owner_merge_mode_accepts_independent_current_head_comment(
    operation: Operation,
) -> None:
    outbound: list[Request] = []
    proposal = Request(operation, TARGET)
    dispatch(
        proposal,
        operation.role,
        TARGET,
        COMMENTED,
        TARGET,
        outbound,
        formal_required=False,
    )
    assert outbound == [proposal]


@pytest.mark.parametrize(
    ("evidence", "formal_required"),
    [
        (COMMENTED, True),
        (replace(COMMENTED, independent_session=False), False),
        (replace(COMMENTED, findings_resolved=False), False),
        (
            replace(
                COMMENTED, submission=Request(COMMENT, replace(TARGET, head="old"))
            ),
            False,
        ),
    ],
)
def test_comment_alone_cannot_satisfy_review_gate(
    evidence: ReviewEvidence, formal_required: bool
) -> None:
    outbound: list[Request] = []
    with pytest.raises(PermissionError):
        dispatch(
            Request(INTEGRATE, TARGET),
            "integrate",
            TARGET,
            evidence,
            TARGET,
            outbound,
            formal_required=formal_required,
        )
    assert outbound == []
