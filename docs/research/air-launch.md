# Air and CLion launch experiment

[Issue #31](https://github.com/danieldube/github-workflow-skills/issues/31) checks V01, V02, E01–E05, R03 and R06 through AT01, AT02, AT03 and AT11. The tested repository base was `dab0cc56b9de7cb3a3cc78ee58a5c24dad6ff944`.

## Launch decision

Keep unattended launch blocked. The installed Codex CLI can start and resume a turn and query the intended CLion project. CLion test execution succeeds through the existing Air session, but the same MCP operation requires interactive approval when invoked by `codex exec`. Air billing equivalence, external session visibility and cancellation of IDE-owned child jobs remain unverified. Keep the launcher choice in [ADR 002](../architecture/adr/002-execution-authority.md) proposed.

| Path | Observed | Remaining evidence |
| --- | --- | --- |
| Existing Air IDE session | The current session exposed `implement-increment`, `review-pr` and `address-review` and invoked `implement-increment`. CLion MCP answered for the exact existing repository. The installed CLion launcher was 2026.3.2 and the bundled Codex ACP package was 2.18.0. | The Air plugin version and the session's active authentication and billing route were unavailable to this probe. Interactive creation and visibility of the current session leave external launch and visibility unverified. |
| Bundled Codex CLI | `codex --version` reported 0.180.0, `codex login status` reported ChatGPT, and `codex mcp list` listed `clion` as enabled. The installed binary exposes `codex exec --json --sandbox read-only`. An app-server metadata probe discovered all three enabled skills. | A live read-only turn completed. The app server reported a ChatGPT Plus account using `account/read` with token refresh disabled. The CLI queried the trusted fixture through `clion` and stopped when test execution required interactive approval. UI visibility and the active Air billing route remain open. |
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

Recorded with CMake 4.2.3 and fixture script Git blob `893afe175359388bc13a136f92d462598f666169`. Both projects contain the same local `designated` IDE configuration (Git blob `fe136b54269974bd22930a35952c4ae06b9e7d13`). The per-project CTest logs and hook log are written under the scratch directory. Relevant lines from the run follow.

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

- **AT01.** The expected project failed the designated test and the decoy passed it, both through CTest and through Air’s CLion MCP `execute_run_configuration`. Each IDE run printed the Git revision and fixture marker above before returning its recorded exit code. The local fixture hook rejected the staged file and left the expected fixture’s HEAD unchanged.
- **AT02.** In the existing Air session, `get_repositories` with the original project path reported its Git root at HEAD `dea5849735b7434b953b35f46eb7987c77155338`. The same tool refused the unopened experiment checkout. CLion also refused `get_run_configurations` against the first expected fixture in Safe Mode. The noninteractive CLI returned `BLOCKED` for that exact fixture without selecting another project. After opening a fresh expected fixture, CLion reported the `designated` configuration for its exact path. The decoy passed in its own separate, explicitly targeted control run.
- **AT03.** Two `codex app-server --log-dir <scratch> --stdio` starts returned the three enabled skills for `skills/list` with `forceReload: true`. Each exited 0 after SIGTERM; an initial attempt in the restricted shell exited 1 with a local write denial. For the live test, ran `codex -a never exec --sandbox read-only --web-search disabled --no-subagents --json` from the expected fixture. A standalone marker turn completed. A second turn started a disposable `sleep 30` shell command; SIGINT ended the Codex process with exit 1 and the process group was empty. Ran `codex -a never exec --sandbox read-only --web-search disabled --json resume <session-id>` and the original thread returned the resume marker with exit 0. This covers the CLI and its shell process group. Recovery of IDE-owned jobs remains open.
- **AT11.** The standalone CLI called `get_run_configurations` against the trusted exact-project fixture, then attempted `execute_run_configuration` for `designated`. Its tool response was `MCP tool call cancelled: interactive approval is unavailable in exec mode`. The agent reported `BLOCKED` and exited 0, so a launcher must check the actual tool result and fixture evidence as well as the process exit code. The existing permission settings enforced the stop. This and the local Git hook denial cover two failure paths. The full cross-channel authority scenario remains open.

To repeat the IDE comparison, open the generated expected and decoy directories in separate CLion windows. Use `designated` with each canonical path. Compare the printed revision and marker with the fixture log before accepting the exit code. Keep project trust and approvals under the existing IDE policy. Repeat the CLI checks with the same exact path and read-only sandbox. For launcher qualification, establish the active Air billing class and external session visibility, and check cancellation of IDE-owned jobs after the execution authorization boundary is defined.
