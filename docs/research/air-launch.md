# Air and CLion launch experiment

[Issue #31](https://github.com/danieldube/github-workflow-skills/issues/31) checks V01, V02, E01–E05, R03 and R06 through AT01, AT02, AT03 and AT11. The tested repository base was `dab0cc56b9de7cb3a3cc78ee58a5c24dad6ff944`.

## Launch decision

Keep unattended launch blocked. A fresh Codex process can discover the engineering skills and CLion can refuse an unopened project. The billing route, visibility in Air, and authority and cancellation of an active unattended turn remain unverified. Keep the launcher choice in [ADR 002](../architecture/adr/002-execution-authority.md) proposed.

| Path | Observed | Remaining evidence |
| --- | --- | --- |
| Existing Air IDE session | The current session exposed `implement-increment`, `review-pr` and `address-review` and invoked `implement-increment`. CLion MCP answered for the exact existing repository. The installed CLion launcher was 2026.3.2 and the bundled Codex ACP package was 2.18.0. | The Air plugin version and the session's active authentication and billing route were unavailable to this probe. Interactive creation and visibility of the current session leave external launch and visibility unverified. |
| Bundled Codex CLI | `codex --version` reported 0.180.0, `codex login status` reported ChatGPT, and `codex mcp list` listed `clion` as enabled. The installed binary exposes `codex exec --json --sandbox read-only`. An app-server metadata probe discovered all three enabled skills. | A saved ChatGPT login identifies the CLI authentication class. The effective model request billing, MCP readiness inside an exec turn, approval enforcement and Air visibility require a live turn. |
| JetBrains Air CLI | `command -v air` returned no executable on the configured shell path. | JetBrains documents a JetBrains Account and AI subscription for this path. Its availability, billing equivalence and local IDE integration are unknown here. |

The smallest in-house alternative would start a bounded `codex exec` subprocess, check the exact IDE project before running tests, and record its exit and revision. It uses the installed executable and leaves the existing interactive path available, but a subprocess wrapper alone cannot establish cross-channel permissions or the provider's cost. The [Chipping process-group implementation](https://github.com/chippingway/chipping-orchestrator/blob/c27b982d1ea7d45528b0af4d9e0b324464fae4ff/orchestrator/agents/process_groups.py) shows how a supervisor can terminate a group and escalate if processes remain. That approach still requires evidence that an IDE-launched test or background command belongs to the cancellable group. Compare those effects before introducing a launcher or supervisor.

Sources for supported commands and prerequisites are the [Air IDE guide](https://www.jetbrains.com/help/air/air-in-ides-overview.html), [Air CLI quickstart](https://www.jetbrains.com/help/air/cli-quickstart.html), [Codex non-interactive guide](https://learn.chatgpt.com/docs/non-interactive-mode), [Codex App Server protocol](https://learn.chatgpt.com/docs/app-server), and [CLion MCP guide](https://www.jetbrains.com/help/clion/mcp-server.html).

## Reproduction and observations

From the experiment checkout, run on Linux with Bash, Git, CMake and CTest. The script creates two disposable repositories and sets the pre-commit hook in the fixture only. It stops if either fixture result, the hook rejection, or the unchanged HEAD after rejection differs from the expected result.

```bash
set -o pipefail
scratch=$(mktemp -d)
bash evaluation/air/fixtures.sh "$scratch" | tee "$scratch/fixtures.log"
```

Recorded with CMake 4.2.3 and fixture script Git blob `6775d13864f1d96052f145f98c95f33e46d5b615`. The per-project CTest logs and hook log are written under the scratch directory. Relevant lines from the run follow.

```text
project=air-expected revision=6fecd48e0c775944f3cb291b2b90415e216ee58b
1: fixture=air-expected
ctest_exit=8
project=air-decoy revision=a3f5debf45580da1cf01a1c866f99308962d955f
1: fixture=air-decoy
ctest_exit=0
fixture hook rejected blocked.txt
hook_exit=1 revision=6fecd48e0c775944f3cb291b2b90415e216ee58b
```

- **AT01.** Both fixture projects expose the CTest name `designated`. The intended project failed, and the decoy passed. The hook rejected the staged file and left the intended fixture's HEAD unchanged. This establishes the shell fixture cases. The IDE run configuration results are still needed.
- **AT02.** In the existing Air session, `get_repositories` with the original project path reported its Git root at HEAD `dea5849735b7434b953b35f46eb7987c77155338`. For the isolated experiment checkout the same tool returned `doesn't correspond to any open project`. `get_run_configurations` returned the same error for `air-expected` at the fixture revision above, including after a bounded CLion launcher request exited 124. The run stopped before asking MCP to execute a test and did not substitute another open project.
- **AT03.** Started `codex app-server --log-dir <scratch> --stdio` twice from the experiment checkout. Sent `initialize`, `initialized` and `skills/list` with the checkout as `cwds` and `forceReload: true`. Each run returned `[address-review, implement-increment, review-pr]` as enabled and exited 0 after SIGTERM sent to its process. The initial restricted shell returned exit 1 with a local write denial. The metadata-only retry used the existing host environment and a temporary log directory. This exercises process restart and termination with no active model turn. It leaves interrupted-turn recovery and cancellation of owned child jobs open.
- **AT11.** The fixture produced a real local hook denial. The probe did not exercise cross-channel enforcement or an attempted write via the agent. AT11 remains open for launcher qualification.

For the remaining live check, open both disposable directories in separate CLion windows and create or select a `designated` run configuration in each that runs that project's `designated` CTest. Bind the run to the canonical project path, the Git revision and the reported fixture marker. Record the Air provider and billing class before starting a model turn. Use the same fixture in Air and the candidate external launch, record its session visibility and repeat the negative cases. Cancel one active turn with a disposable child job and check both processes and effects before invoking another turn. If project binding, a required capability, billing, or permissions cannot be established, stop that launch and record the boundary that blocked it.
