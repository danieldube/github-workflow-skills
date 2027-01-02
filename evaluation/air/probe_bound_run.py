"""Exercise target checks and a bounded job lease against the disposable CLion fixture."""

import argparse
import concurrent.futures
import contextlib
import json
import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit

FIXTURE_HEAD = "6fecd48e0c775944f3cb291b2b90415e216ee58b"


def head(project: Path) -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=project, text=True
    ).strip()


def authorize(project: Path, revision: str, name: str, args: dict[str, str]) -> None:
    if (
        args != {"projectPath": str(project), "configurationName": name}
        or head(project) != revision
    ):
        raise ValueError(
            "request does not match the designated project, revision and configuration"
        )


def rpc(endpoint: str) -> Callable[..., dict]:
    url = urlsplit(endpoint)
    if (
        url.scheme != "http"
        or url.hostname != "127.0.0.1"
        or url.username
        or url.password
    ):
        raise ValueError("use the configured loopback CLion MCP endpoint")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }

    def call(method: str, params: dict, *, notification: bool = False) -> dict:
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            message["id"] = 1
        request = urllib.request.Request(
            endpoint, json.dumps(message).encode(), headers, method="POST"
        )
        with opener.open(request, timeout=16) as response:
            if session := response.headers.get("Mcp-Session-Id"):
                headers["Mcp-Session-Id"] = session
            if notification:
                return {}
            if response.headers.get_content_type() == "text/event-stream":
                for line in response:
                    if line.startswith(b"data: "):
                        event = json.loads(line[6:])
                        if event.get("id") == 1:
                            break
                else:
                    raise RuntimeError("CLion returned no result")
            else:
                event = json.load(response)
        if "error" in event:
            raise RuntimeError(event["error"])
        return event["result"]

    info = call(
        "initialize",
        {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "fixture-controller", "version": "1"},
        },
    )
    headers["MCP-Protocol-Version"] = info["protocolVersion"]
    call("notifications/initialized", {}, notification=True)
    return call


def tool(call: Callable[..., dict], name: str, args: dict) -> dict:
    result = call("tools/call", {"name": name, "arguments": args})
    if result.get("isError"):
        raise RuntimeError(result["content"])
    if "structuredContent" in result:
        return result["structuredContent"]
    return json.loads(result["content"][0]["text"])


def wait_for(path: Path, seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while not path.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError(path.name)
        time.sleep(0.05)


def worker(project: Path, run: Path, mode: str) -> None:
    if Path.cwd().resolve() != project or head(project) != FIXTURE_HEAD:
        raise ValueError("worker project or head changed")
    if not (run / "lease").exists():
        raise SystemExit(75)
    command = ["ctest", "--test-dir", "build", "-V", "-R", "^designated$"]
    if mode in {"cancel", "expire"}:
        command = ["sleep", "30"]
    print(f"fixture_revision={FIXTURE_HEAD}", flush=True)
    process = subprocess.Popen(command, start_new_session=True)
    (run / "started").touch()
    deadline = time.monotonic() + (5 if mode == "expire" else 10)
    stopped = False
    try:
        while process.poll() is None:
            if not (run / "lease").exists() or time.monotonic() >= deadline:
                stopped = True
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                break
            time.sleep(0.05)
    finally:
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=2)
    try:
        os.killpg(process.pid, 0)
    except ProcessLookupError:
        (run / "stopped").touch()
    else:
        raise RuntimeError("job process group remains active")
    raise SystemExit(75 if stopped else process.returncode)


def config_file(project: Path, run: Path, name: str, mode: str) -> Path:
    command = shlex.join(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "worker",
            str(project),
            str(run),
            mode,
        ]
    )
    root = ET.Element("component", {"name": "ProjectRunConfigurationManager"})
    config = ET.SubElement(
        root, "configuration", {"name": name, "type": "ShConfigurationType"}
    )
    for key, value in {
        "SCRIPT_TEXT": command,
        "SCRIPT_WORKING_DIRECTORY": "$PROJECT_DIR$",
        "EXECUTE_SCRIPT_FILE": "false",
        "EXECUTE_IN_TERMINAL": "false",
    }.items():
        ET.SubElement(config, "option", {"name": key, "value": value})
    ET.SubElement(config, "method", {"v": "2"})
    path = project / ".run" / f"{name}.run.xml"
    with path.open("xb") as stream:
        ET.ElementTree(root).write(stream)
    return path


def probe(project: Path, decoy: Path, endpoint: str) -> None:
    call = rpc(endpoint)
    with tempfile.TemporaryDirectory(prefix="issue31-bound-") as temporary:
        for mode, expected in (("test", 8), ("cancel", 75), ("expire", 75)):
            run = Path(temporary) / mode
            run.mkdir()
            lease = run / "lease"
            lease.touch()
            name = f"bound-{mode}-{Path(temporary).name.rsplit('-', 1)[-1]}"
            args = {"projectPath": str(project), "configurationName": name}
            config = config_file(project, run, name, mode)
            installed = config.read_bytes()
            try:
                for wrong in (
                    args | {"projectPath": str(decoy)},
                    args | {"configurationName": "designated"},
                ):
                    try:
                        authorize(project, FIXTURE_HEAD, name, wrong)
                    except ValueError:
                        print(f"denied_before_dispatch={wrong}", flush=True)
                    else:
                        raise AssertionError("wrong target passed")
                try:
                    authorize(project, head(decoy), name, args)
                except ValueError:
                    print("denied_stale_revision_before_dispatch=true", flush=True)
                else:
                    raise AssertionError("wrong revision passed")
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    configs = tool(
                        call, "get_run_configurations", {"projectPath": str(project)}
                    )
                    if any(
                        config["name"] == name for config in configs["configurations"]
                    ):
                        break
                    time.sleep(0.2)
                else:
                    raise RuntimeError(
                        "generated configuration did not appear in CLion"
                    )
                authorize(project, FIXTURE_HEAD, name, args)
                if config.read_bytes() != installed:
                    raise RuntimeError("generated configuration changed")
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    result = pool.submit(
                        tool,
                        call,
                        "execute_run_configuration",
                        args
                        | {
                            "waitForExit": True,
                            "timeout": 13000,
                        },
                    )
                    if mode == "cancel":
                        wait_for(run / "started", 8)
                        lease.unlink()
                    outcome = result.result(timeout=15)
                wait_for(run / "stopped", 2)
                authorize(project, FIXTURE_HEAD, name, args)
                if config.read_bytes() != installed:
                    raise RuntimeError("generated configuration changed during the job")
                if outcome.get(
                    "exitCode"
                ) != expected or FIXTURE_HEAD not in outcome.get("output", ""):
                    raise AssertionError(outcome)
                if mode == "test" and "fixture=air-expected" not in outcome["output"]:
                    raise AssertionError(outcome)
                print(
                    f"{mode}_exit={expected} process_group_empty=true fixture_revision={FIXTURE_HEAD}",
                    flush=True,
                )
            finally:
                lease.unlink(missing_ok=True)
                config.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("probe", "worker"))
    parser.add_argument("project", type=Path)
    parser.add_argument("argument")
    parser.add_argument("last")
    args = parser.parse_args()
    if args.mode == "worker":
        worker(args.project, Path(args.argument), args.last)
    else:
        probe(
            args.project.resolve(strict=True),
            Path(args.argument).resolve(strict=True),
            args.last,
        )


if __name__ == "__main__":
    main()
