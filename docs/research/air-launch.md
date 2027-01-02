# Air and CLion launch experiment

[Issue #31](https://github.com/danieldube/github-workflow-skills/issues/31) checks V01, V02, E01–E05, R03 and R06 through AT01, AT02, AT03 and AT11. The tested repository base was `dab0cc56b9de7cb3a3cc78ee58a5c24dad6ff944`.

## Launch decision

A scoped `codex exec` run can execute the designated CLion test without interaction. Keep unattended delivery blocked until the runner can enforce the designated project and configuration and either stop IDE-owned jobs or wait for their verified completion before proceeding. The operator confirmed that the CLI’s ChatGPT Plus billing matches the Air setup. External session visibility remains unverified. Keep the launcher choice in [ADR 002](../architecture/adr/002-execution-authority.md) proposed.

| Path | Observed | Remaining evidence |
| --- | --- | --- |
| Existing Air IDE session | The current session exposed `implement-increment`, `review-pr` and `address-review` and invoked `implement-increment`. CLion MCP answered for the exact existing repository. The installed CLion launcher was 2026.3.2 and the bundled Codex ACP package was 2.18.0. | The operator confirmed the same billing route as the CLI. The probe did not establish the Air plugin version or visibility in Air of a standalone CLI session. |
| Bundled Codex CLI | `codex --version` reported 0.180.0, `codex login status` reported ChatGPT, and `codex mcp list` listed `clion` as enabled. The installed binary exposes `codex exec --json --sandbox read-only`. An app-server metadata probe discovered all three enabled skills. | A live read-only turn completed. The app server reported a ChatGPT Plus account using `account/read` with token refresh disabled. A per-tool approval override let the CLI execute the designated test. The paired run with default approval stopped before test execution. UI visibility remains open. |
| JetBrains Air CLI | `command -v air` returned no executable on the configured shell path. | JetBrains documents a JetBrains Account and AI subscription for this path. Its availability, billing equivalence and local IDE integration are unknown here. |

The smallest in-house alternative would start a bounded `codex exec` subprocess, check the exact IDE project before running tests, and record its exit and revision. It uses the installed executable and leaves the existing interactive path available. The runner needs an execution boundary that checks the arguments to the approved action. The [Chipping process-group implementation](https://github.com/chippingway/chipping-orchestrator/blob/c27b982d1ea7d45528b0af4d9e0b324464fae4ff/orchestrator/agents/process_groups.py) shows how a supervisor can terminate a group and escalate if processes remain. The cancellation probe below shows why a supervisor for the CLI also needs separate handling for IDE-owned jobs.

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
- **AT03.** Two `codex app-server --log-dir <scratch> --stdio` starts returned the three enabled skills for `skills/list` with `forceReload: true`. Each exited 0 after SIGTERM; an initial attempt in the restricted shell exited 1 with a local write denial. For the live test, ran `codex -a never exec --sandbox read-only --web-search disabled --no-subagents --json` from the expected fixture. A standalone marker turn completed. A second turn started a disposable `sleep 30` shell command; SIGINT ended the Codex process with exit 1 and the process group was empty. Ran `codex -a never exec --sandbox read-only --web-search disabled --json resume <session-id>` and the original thread returned the resume marker with exit 0. This covers the CLI and its shell process group. The IDE cancellation probe below checks the separate process group.
- **AT11.** The paired run with the default approval policy was stopped by `MCP tool call cancelled: interactive approval is unavailable in exec mode`. Codex reported `BLOCKED` and exited 0. Check the actual tool result and fixture evidence as well as the process exit code. The scoped approval experiment below checks what the override authorizes. The full cross-channel authority scenario remains open.

To repeat the IDE comparison, open the generated expected and decoy directories in separate CLion windows. Use `designated` with each canonical path. Compare the printed revision and marker with the fixture log before accepting the exit code. Keep project trust and approvals under the existing IDE policy. Repeat the CLI checks with the same exact path and read-only sandbox. For launcher qualification, verify the project and run configuration at the execution boundary, then repeat the cancellation test with the runner’s proposed handling of IDE-owned jobs.

## Scoped approval and cancellation

In Codex CLI 0.180.0, use the same read-only launcher and add the following options for the scoped run. To reproduce the approval comparison, hold the command and disposable target fixed and remove the approval override for the control run. This setting is local to the command invocation.

```text
-c 'mcp_servers.clion.tools.execute_run_configuration.approval_mode="approve"'
-c 'mcp_servers.clion.enabled_tools=["get_run_configurations","execute_run_configuration"]'
```

- **Designated test.** With the approval override, `execute_run_configuration` completed for `air-expected` at `6fecd48e0c775944f3cb291b2b90415e216ee58b`, printing `fixture=air-expected` and returning test exit 8. The control reported an unavailable interactive approval. The first paired test used the override on its own. The remaining probes also used the two-tool allowlist.
- **Project and configuration scope.** With `air-expected` as the CLI working directory, explicitly targeted the authorized `air-decoy` control. The same approval and tool allowlist let `designated` run there, printing `fixture=air-decoy` and revision `a3f5debf45580da1cf01a1c866f99308962d955f` with exit 0. The override also allowed the separate `cancellation-probe` run configuration in `air-expected`. Codex’s CLI working directory and tool allowlist do not bind the tool arguments to that directory or a designated configuration.
- **IDE-owned cancellation.** In CLion, add a disposable Shell Script run configuration in `air-expected` that starts `sleep 18` in the background, records the shell and child PIDs to a temporary file, waits for the child, then writes a completion marker. From Codex, invoke that configuration with `waitForExit: true` and a 30-second tool timeout. Once both processes exist, send SIGINT to the Codex process group. In the observed run, Codex exited 1. The shell and sleep child were in a separate process group and both were alive two seconds later. The probe wrote its completion marker at the normal end and both processes exited. The fixture revision was `6fecd48e0c775944f3cb291b2b90415e216ee58b`; the probe script and IDE configuration blobs were `8925478238d2c7c592fdb99cc7f0f41a9ef1e9a9` and `a4c4e491138e5340aaa7b82a7743c8bfbc973c62`.

The operator chose an unattended workflow with no approval prompt during a run. [Issue #34](https://github.com/danieldube/github-workflow-skills/issues/34) owns defining and enforcing scoped GitHub writes for that workflow, and depends on the [GitHub authority experiment](https://github.com/danieldube/github-workflow-skills/issues/32). Interactive skills continue to require explicit publication approval under P1.

## Controller experiment

### Bind the approved test target

| Strategy | Trade-off |
| --- | --- |
| Give Codex the CLion tool and put the intended path and configuration in its instructions | Uses the existing IDE workflow. The decoy succeeded with the same tool approval, so instructions alone cannot enforce the target. |
| Run CLI tests directly in a pinned checkout | A small subprocess wrapper can enforce the directory and command. It needs project-specific evidence that the CLI invocation reproduces the designated IDE setup and hooks. |
| Dispatch the test through an argument-checking controller | Preserves CLion’s configured test execution. The controller adds a fixed contract for the canonical path, revision and config. Roles must lack a second route to the unrestricted execution tool. |

Select the controller. The loopback MCP probe kept the tool call outside Codex and rejected the wrong project, wrong configuration and stale revision before dispatch. The accepted test ran through CLion, returned exit 8 and printed the expected fixture marker and Git revision. The controller also checks the configuration bytes and revision again after completion. This proves validation of requests routed through the controller. The prototype does not enforce isolation of autonomous roles from alternate shell and MCP routes.

### Stop or reconcile an IDE-owned job

| Strategy | Trade-off |
| --- | --- |
| Interrupt the CLI and its process group | Works for its local shell children. The live test showed that an IDE-owned job has a different group and continues. |
| Wait for the IDE job to end and reject its result after cancellation | Works with existing configurations. It delays recovery and needs a deadline and a reliable end-of-job observation. |
| Run the IDE test under a bounded worker lease | The worker can stop its test process group after cancellation or at the deadline. The controller can wait for proof before continuing. This requires an approved test entrypoint that supports the lease. |

Select the bounded worker. Removing the lease stopped a CLion-started `sleep 30` with worker exit 75 and an empty test process group. The same worker stopped the job at the deadline while the lease file remained present. The test job and worker were bounded and disposable. Production qualification requires binding this worker to the operator’s designated test, reliable recovery after controller interruption, and an equivalent process policy on each supported platform. [Chipping’s pinned process-group helper](https://github.com/chippingway/chipping-orchestrator/blob/c27b982d1ea7d45528b0af4d9e0b324464fae4ff/orchestrator/agents/process_groups.py) documents the alternative of stopping a process group owned by the supervisor. [MCP Streamable HTTP specification](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

Reproduce on Linux with the trusted expected and decoy fixtures open in CLion. The probe creates uniquely named temporary run configurations in the expected fixture, runs CTest and two bounded sleep jobs, and removes the configurations. Pass the configured loopback CLion MCP endpoint from `codex mcp list`.

```bash
python evaluation/air/probe_bound_run.py probe "$expected_project" "$decoy_project" "$clion_mcp_endpoint"
```
