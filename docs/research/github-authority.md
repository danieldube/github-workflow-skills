# GitHub authority experiment

[Issue #32](https://github.com/danieldube/github-workflow-skills/issues/32) covers E05, L03, L05, L06, R06 and AT08/AT11. This experiment used the operator-approved public repository `danieldube/github-workflow-skills`, the existing `danieldube` identity, and disposable refs under `architecture-fixture/authority-debc14211/`. The project’s default branch was observed at `dab0cc56b9de7cb3a3cc78ee58a5c24dad6ff944`, unprotected. The experiment applies strict rules only to a fixture branch. Keep unattended integration suspended where the equivalent gates are absent.

## Unattended GitHub writes

| Strategy | Trade-off |
| --- | --- |
| Give the agent the operator’s write-enabled `gh` session | Low setup cost. Instructions cannot constrain the repository, action or identity available to the process. Rejected. |
| Have the local controller validate proposed writes and dispatch with separately scoped credentials | Preserves local execution and lets the controller bind each operation to a role, repository, PR and revisions. It requires isolating agent execution from write credentials, including alternate shell and MCP paths, and verifying remote effects before retries. |
| Use hosted, separately permissioned write jobs | GitHub Agentic Workflows separate write execution from agent output. This provides a reference for the boundary and offers observability, but adopting hosted execution adds configuration and can move role execution off the configured local IDE. |

Select the local controller for the MVP experiment. The synthetic authority model exercises exact delegated dispatch without an approval prompt and rejects a different repository or PR, a mismatched authenticated role, a same-author approval, stale evidence and missing checks before recording an outbound action. Run `python -m pytest evaluation/github`. The model uses a list as the write sink and synthetic identities. It does not prove isolation of real credentials or grant any GitHub authority. P1 remains in effect for the interactive path. [GitHub Agentic Workflows safe outputs](https://github.github.com/gh-aw/reference/safe-outputs/)

## Independent approval

| Strategy | Trade-off |
| --- | --- |
| Reuse the author’s GitHub login in a separate Codex session | An independent agent session helps evaluate the work, but GitHub still sees the same author. A same-author approval in fixture PR #54 returned HTTP 422 with `Review Can not approve your own pull request`. Rejected for formal approval. |
| Use a separately authorized GitHub App outside the author’s environment | Installation credentials can be limited to a repository and permissions and issued for a short time. This adds an installation and role isolation to verify, including whether the app’s approval satisfies the chosen rule. |
| Use a distinct Actions reviewer identity in a narrowly scoped job | Could keep work in the repository, but requires that GitHub permit the workflow to approve PRs and that the approval satisfy the rule. In the approved test repository, `can_approve_pull_request_reviews` was `false`. Changing that repository-wide setting is outside this experiment. |

For a repository that requires formal approval, a separate repository-scoped GitHub App remains a candidate. The one-account experiment proved the same-author denial. Positive formal approval eligibility remains unverified. [GitHub App installation tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app)

## Freshness at merge time

| Strategy | Trade-off |
| --- | --- |
| Re-read the base in the controller and pass the expected head SHA to merge | Useful preflight. It cannot cover a base update between the preflight and the server’s merge operation. |
| Require strict status checks and apply the rule to the merge identity | Smallest available server-side gate for the public fixture repository. A base update can require refreshing the head and rerunning checks. Bypass grants and the externally trusted source of status are part of production qualification. |
| Use a GitHub merge queue | Tests the queued candidate against the current base and preceding queued changes. Fits repositories with frequent concurrent merges but needs queue availability and CI support for `merge_group`. |

Select strict status checks with administrator enforcement for the live fixture. [GitHub strict status checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches#require-status-checks-before-merging) · [GitHub merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)

The fixture used a synthetic commit status named `architecture-fixture/authority`. The test wrote that status explicitly, so the results prove server enforcement of freshness and check presence, not the strength or provenance of a production quality check. The fixture did not require a separate approval because only the author identity was available.

| Observation | Revision and result |
| --- | --- |
| Final observation before the race | Fixture base `debc14211177a06b80027e397277a6d8642baf04`, head `87f16c8338b0503a8fac4cf55b2a6f726b7b492c`, PR merge candidate `96387bb415414fdbbf1d555eaa6a77fb6fae9f10`, required status successful on the head, PR `clean`. |
| Base advances with head fixed | Fixture base ref advanced to `60b70760a360c331e1e4b2a96d12dc778a18f917`; head remained `87f16c8338b0503a8fac4cf55b2a6f726b7b492c`. The PR reported `behind`. Its `.base.sha` still reported the prior revision, so the experiment independently read the actual branch ref. New merge candidate `e72b174642edf4ef06cbc373d3f87b913779b959` had the advanced base and the fixed head as parents. |
| Server response to merge of fixed head | HTTP 405 requiring `architecture-fixture/authority`. The actual fixture base remained `60b70760a360c331e1e4b2a96d12dc778a18f917`; the PR stayed unmerged. |
| Refreshed head with no new status | Replaced the temporary fixture head with `b19b3a617906babb14fadfda97c75e158f1bbb28` using an exact old-head lease. GitHub returned HTTP 405 again before the synthetic status existed. |
| Refreshed head after its own successful status | The new candidate `64899f2ad0f43a5bac63c2dc9f7a4d39c2e752f7` combined the advanced base and refreshed head. GitHub merged the PR as `90f760fcb48488ac76de93eac60f6d9f9dc27858` with those two parents. Readback confirmed that only the fixture base acquired that merge commit. |

Removed the temporary rule and all three temporary branches. Verified `main` stayed unprotected at the starting revision. [Fixture PR #54](https://github.com/danieldube/github-workflow-skills/pull/54) remains as merged experiment history, along with the disposable commit statuses. The fixture PR had no formal approval. The live test shows that strict checks can close the base-freshness gap on the configured fixture branch, including for the administrator account. Actual unattended delivery still needs independently produced review evidence, trusted check identities, approved repository policy and isolation of the write path. Issue [#34](https://github.com/danieldube/github-workflow-skills/issues/34) owns the role contract and prompt-free delegated path.


## Owner-merge mode with a review comment

The operator selected a `COMMENTED` review from an independent review session, followed by a delegated owner merge where the repository does not require formal approval. A same-account submission on [fixture PR #54](https://github.com/danieldube/github-workflow-skills/pull/54#pullrequestreview-6591331168) returned `COMMENTED` on exact head `b19b3a617906babb14fadfda97c75e158f1bbb28`. The comment was submitted after the fixture merge, so the two live results establish GitHub’s ability to record the comment and to allow the owner to merge under fixture policy. The complete sequence has not been exercised end to end.

The synthetic controller accepts a comment only when owner-merge mode is explicitly selected, the review comes from a distinct review session, covers the current head and base, and has no unresolved findings. The integration role still needs passing checks on the same revisions. The tests reject a comment under a formal-approval policy, a comment without independent review evidence, unresolved findings, and a stale comment. The runner must establish review provenance outside the comment body because the GitHub author and reviewer login can be identical. See [#34](https://github.com/danieldube/github-workflow-skills/issues/34) for enforcement of the role handoff.
