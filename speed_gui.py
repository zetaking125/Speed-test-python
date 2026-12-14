#!/usr/bin/env python3
"""Local web GUI for the download speed gauge.

Start it, open the printed address, and press "Run speed test":

    python speed_gui.py                # http://127.0.0.1:8000
    python speed_gui.py --port 5000
    python speed_gui.py --demo         # simulated results, no network test

The command line version still lives in speed_gauge.py.
"""

from __future__ import annotations

import argparse
import json
import random
import threading
import time

from flask import Flask, Response, abort, jsonify, render_template

import speedtest
from speed_gauge import build_gauge, measure_download_mbps

class TestRunner:
    """Runs at most one speed test at a time and remembers the last result."""

    def __init__(self, *, demo: bool = False) -> None:
        self.demo = demo
        self._lock = threading.Lock()
        self._state = {
            "status": "idle",  # idle | running | done | error
            "stage": "idle",
            "speed": None,
            "server": None,
            "message": None,
            "gauge": None,
            "started_at": None,
            "finished_at": None,
        }

    def snapshot(self) -> dict:
        with self._lock:
            state = dict(self._state)
        if state["status"] == "running" and state["started_at"]:
            state["elapsed"] = round(time.time() - state["started_at"], 1)
        return state

    def _update(self, **fields) -> None:
        with self._lock:
            self._state.update(fields)

    def _set_stage(self, stage: str) -> None:
        self._update(stage=stage)

    def start(self) -> bool:
        """Begin a test. Returns False when one is already running."""
        with self._lock:
            if self._state["status"] == "running":
                return False
            self._state.update(
                status="running",
                stage="starting",
                speed=None,
                server=None,
                message=None,
                gauge=None,
                started_at=time.time(),
                finished_at=None,
            )
        threading.Thread(target=self._run, daemon=True).start()
        return True

    def _run(self) -> None:
        try:
            if self.demo:
                speed, server = self._run_demo()
            else:
                speed, server = measure_download_mbps(progress=self._set_stage)

            # The live page shows the server in its readings row, so the dial
            # stays uncluttered; the exported file keeps the label.
            fig = build_gauge(speed, height=420)
            self._update(
                status="done",
                stage="done",
                speed=speed,
                server=server,
                gauge=json.loads(fig.to_json()),
                finished_at=time.time(),
            )
        except (speedtest.SpeedtestException, OSError, ValueError) as exc:
            self._update(status="error", stage="error", message=str(exc))
        except Exception:  # keep the GUI alive on anything unexpected
            self._update(
                status="error",
                stage="error",
                message="The test stopped unexpectedly. Try running it again.",
            )

    def _run_demo(self) -> tuple[float, str]:
        """Simulated test, used by --demo and the automated UI check."""
        for stage, pause in (("server", 0.7), ("download", 1.8)):
            self._update(stage=stage)
            time.sleep(pause)
        speed = round(random.uniform(48, 268), 2)
        return speed, "Demo server — simulated result"


def _build_app(runner: TestRunner) -> Flask:
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False

    @app.get("/")
    def index() -> str:
        initial = build_gauge(0, server=None, height=420)
        return render_template(
            "index.html",
            initial_gauge=initial.to_json(),
            demo=runner.demo,
        )

    @app.post("/api/test")
    def start_test():
        if not runner.start():
            return jsonify({"error": "A test is already running."}), 409
        return jsonify({"ok": True}), 202

    @app.get("/api/status")
    def status():
        return jsonify(runner.snapshot())

    @app.get("/api/export")
    def export():
        state = runner.snapshot()
        if state["status"] != "done" or state["speed"] is None:
            abort(400, description="Run a speed test before downloading the gauge.")
        fig = build_gauge(state["speed"], server=state["server"])
        html = fig.to_html(full_html=True, include_plotlyjs=True)
        filename = f"speed-{state['speed']:.0f}mbps.html"
        return Response(
            html,
            mimetype="text/html",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    return app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local web GUI for the speed gauge.")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on")
    parser.add_argument(
        "--port", type=int, default=8000, help="port to listen on (default: 8000)"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="simulate results instead of running a real speed test",
    )
    parser.add_argument(
        "--debug", action="store_true", help="show Flask debug output"
    )
    args = parser.parse_args(argv)

    runner = TestRunner(demo=args.demo)
    app = _build_app(runner)

    shown_host = "127.0.0.1" if args.host in {"0.0.0.0", "::"} else args.host
    print(f"Speed gauge GUI on http://{shown_host}:{args.port}")
    if args.demo:
        print("Demo mode: results are simulated, no network test is run.")
    app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
