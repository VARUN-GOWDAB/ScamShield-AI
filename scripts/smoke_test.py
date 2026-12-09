"""Submit fictional evidence through a real headless Streamlit browser."""

import argparse
import io
import os
import signal
import socket
import subprocess
import sys
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
EVIDENCE = "Fictional alert: send your one-time code to claim a prize at https://prize.invalid."
STARTUP_TIMEOUT = 30


def ports() -> tuple[int, int]:
    with socket.socket() as backend, socket.socket() as frontend:
        backend.bind((HOST, 0))
        frontend.bind((HOST, 0))
        return backend.getsockname()[1], frontend.getsockname()[1]


@contextmanager
def server(module: str, args: list[str], env: dict[str, str], pid_file: Path, log: Path):
    # Windows virtual environments can run Python through a launcher process.
    # Record the actual interpreter PID so cleanup also reaches that worker.
    entry = (
        "import os, runpy, sys; from pathlib import Path; "
        "Path(sys.argv[1]).write_text(str(os.getpid()), encoding='ascii'); "
        "sys.argv = sys.argv[2:]; runpy.run_module(sys.argv[0], run_name='__main__', alter_sys=True)"
    )
    with log.open("wb") as output:
        process = subprocess.Popen(
            [sys.executable, "-c", entry, str(pid_file), module, *args],
            cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT,
        )
        try:
            yield process
        finally:
            if process.poll() is None:
                worker = process.pid
                if os.name == "nt" and pid_file.exists():
                    worker = int(pid_file.read_text(encoding="ascii"))
                if worker == process.pid:
                    process.terminate()
                else:
                    try:
                        os.kill(worker, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


def wait_ready(process: subprocess.Popen, url: str) -> None:
    deadline = time.monotonic() + STARTUP_TIMEOUT
    opener = build_opener(ProxyHandler({}))
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{url} server exited with code {process.returncode}")
        try:
            with opener.open(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError):
            pass
        time.sleep(0.2)
    raise RuntimeError(f"{url} did not become ready within {STARTUP_TIMEOUT}s")


def run(storage: Path, logs: Path, channel: str | None) -> None:
    api_port, ui_port = ports()
    api = f"http://{HOST}:{api_port}"
    ui = f"http://{HOST}:{ui_port}"
    env = dict(
        os.environ, AI_PROVIDER="mock", OPENAI_API_KEY="", OPENAI_MODEL="",
        SCAMSHIELD_API_KEY="", SCAMSHIELD_DEPLOYMENT_MODE="local", CORS_ORIGINS="",
        DATABASE_PATH=str(storage / "cases.sqlite3"), REPORTS_DIR=str(storage / "reports"),
        SCAMSHIELD_API_URL=api, NO_PROXY=HOST, no_proxy=HOST, PYTHONUNBUFFERED="1",
    )
    api_log, ui_log = logs / "backend.log", logs / "frontend.log"
    logs.mkdir(parents=True, exist_ok=True)
    for log in (api_log, ui_log):
        log.write_text("Service not started.\n", encoding="utf-8")

    try:
        with ExitStack() as services:
            backend = services.enter_context(server(
                "uvicorn", ["backend.app.main:app", "--host", HOST, "--port", str(api_port)],
                env, storage / "backend.pid", api_log,
            ))
            wait_ready(backend, api + "/health/ready")
            frontend = services.enter_context(server(
                "streamlit", [
                    "run", "frontend/app.py", "--server.address", HOST,
                    "--server.port", str(ui_port), "--server.headless", "true",
                    "--browser.gatherUsageStats", "false",
                ], env, storage / "frontend.pid", ui_log,
            ))
            wait_ready(frontend, ui + "/_stcore/health")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True, channel=channel, timeout=15000)
                try:
                    page = browser.new_page()
                    page.set_default_timeout(15000)
                    page.goto(ui, wait_until="domcontentloaded")
                    expect(page.get_by_text("Backend ready in mock mode.", exact=False)).to_be_visible(
                        timeout=15000
                    )
                    page.get_by_role("textbox", name="Evidence text").fill(EVIDENCE)
                    page.get_by_role("button", name="Preserve and analyze").click()
                    expect(page.get_by_text("Evidence preserved. The advisory result is below.")).to_be_visible(
                        timeout=15000
                    )
                    expect(page.get_by_role("heading", name="Not assessed by mock provider")).to_be_visible()
                    expect(page.get_by_text("INCONCLUSIVE", exact=True)).to_be_visible()
                    page.get_by_role("button", name="Open this investigation", exact=True).click()
                    expect(page.get_by_role("button", name="Verify integrity", exact=True)).to_be_visible()
                    expect(page.get_by_text("AI analysis provenance", exact=True)).to_be_visible()
                    expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state", "notRunning")
                    page.get_by_role("button", name="Verify integrity", exact=True).click()
                    expect(page.get_by_text("VERIFIED", exact=True)).to_be_visible()
                    expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state", "notRunning")
                    page.get_by_role("button", name="Generate PDF report", exact=True).click()
                    download_button = page.get_by_role("button", name="Download latest generated PDF", exact=True)
                    expect(download_button).to_be_visible()
                    expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state", "notRunning")
                    with page.expect_download() as pending_download:
                        download_button.click()
                    download = pending_download.value
                    downloaded = Path(download.path()).read_bytes()
                    if not downloaded.startswith(b"%PDF"):
                        raise AssertionError("Downloaded report is not a PDF.")
                    reader = PdfReader(io.BytesIO(downloaded))
                    text = "\n".join(part.extract_text() or "" for part in reader.pages)
                    if not reader.pages or "Fictional alert" not in text:
                        raise AssertionError("Downloaded PDF does not include the submitted evidence.")
                finally:
                    browser.close()
    except BaseException:
        for log in (api_log, ui_log):
            print(f"\n--- {log.name} ---\n{log.read_text(encoding='utf-8', errors='replace')}",
                  file=sys.stderr)
        raise
    print("Browser smoke passed: fictional submission, case provenance, integrity verification, and readable PDF download.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log-dir", type=Path, help="Keep server logs in this directory.")
    parser.add_argument("--browser-channel", help="Use an installed browser channel, such as chrome.")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="scamshield-smoke-") as directory:
        storage = Path(directory)
        run(storage, args.log_dir or storage, args.browser_channel)


if __name__ == "__main__":
    main()
