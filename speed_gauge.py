#!/usr/bin/env python3
"""Measure download speed and display it on a Plotly gauge.

Usage:
    python speed_gauge.py                  # real test, writes speed_gauge.html
    python speed_gauge.py --show           # also open it in your browser
    python speed_gauge.py --demo 84.4      # draw the gauge without a network test
    python speed_gauge.py -o out.html --self-contained
"""

from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Callable
from pathlib import Path

import plotly.graph_objects as go
import speedtest

DEFAULT_OUTPUT = Path("speed_gauge.html")
FONT_STACK = "Space Grotesk, system-ui, -apple-system, Segoe UI, sans-serif"


def measure_download_mbps(
    progress: Callable[[str], None] | None = None,
) -> tuple[float, str]:
    """Run a download test and return (megabits per second, server label).

    ``progress`` receives short stage names ("server", "download") so a GUI can
    show what is happening while the test runs.
    """
    note = progress or (lambda _stage: None)

    note("server")
    client = speedtest.Speedtest(secure=True)
    client.get_best_server()

    note("download")
    # download() returns bits per second, so /1e6 gives Mbps.
    speed_mbps = round(client.download() / 1e6, 2)
    server = client.best or {}
    label = f"{server.get('sponsor', 'unknown')} — {server.get('name', '?')}"
    return speed_mbps, label


def build_gauge(
    speed_mbps: float,
    *,
    max_mbps: float = 300,
    server: str | None = None,
    title: str = "Download speed",
    height: int = 460,
) -> go.Figure:
    """Build the gauge figure for a given speed in Mbps."""
    # Keep the requested scale, but grow it if the reading would overflow.
    upper = max_mbps
    if speed_mbps > upper:
        upper = math.ceil(speed_mbps * 1.2 / 50) * 50
    third = upper / 3
    steps = [
        {"range": [0, third], "color": "#fee2e2"},
        {"range": [third, 2 * third], "color": "#fef3c7"},
        {"range": [2 * third, upper], "color": "#dcfce7"},
    ]

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=speed_mbps,
            number={
                "valueformat": ".1f",
                "suffix": " Mbps",
                "font": {"size": 46, "color": "#0f172a", "family": FONT_STACK},
            },
            title={"text": title, "font": {"size": 20, "color": "#334155", "family": FONT_STACK}},
            gauge={
                "axis": {
                    "range": [0, upper],
                    "tickwidth": 1,
                    "tickcolor": "#64748b",
                },
                "bar": {"color": "#0f766e", "thickness": 0.35},
                "bgcolor": "#f8fafc",
                "borderwidth": 1,
                "bordercolor": "#e2e8f0",
                "steps": steps,
            },
        )
    )

    annotations = []
    if server:
        annotations.append(
            {
                "text": f"Server: {server}",
                "x": 0.5,
                "y": -0.08,
                "xref": "paper",
                "yref": "paper",
                "showarrow": False,
                "font": {"size": 12, "color": "#64748b"},
            }
        )

    fig.update_layout(
        paper_bgcolor="#ffffff",
        font={"family": FONT_STACK},
        margin={"l": 40, "r": 40, "t": 90, "b": 60},
        height=height,
        annotations=annotations,
    )
    return fig


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plot your download speed on a gauge.")
    parser.add_argument(
        "--demo",
        type=float,
        metavar="MBPS",
        help="skip the network test and draw this value instead",
    )
    parser.add_argument(
        "--max",
        dest="max_mbps",
        type=float,
        default=300,
        metavar="MBPS",
        help="upper end of the dial in Mbps (default: 300)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"where to write the HTML file (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--self-contained",
        action="store_true",
        help="embed Plotly in the HTML so the file also works offline",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="open the gauge in your default browser when done",
    )
    args = parser.parse_args(argv)

    if args.demo is not None:
        if args.demo < 0:
            parser.error("--demo must be zero or a positive number")
        speed, server = args.demo, "demo value — no network test was run"
    else:
        try:
            speed, server = measure_download_mbps()
        except (speedtest.SpeedtestException, OSError, ValueError) as exc:
            print(
                f"Speed test failed: {exc}\n"
                "Check your connection, or render the gauge without testing:\n"
                "  python speed_gauge.py --demo 84.4",
                file=sys.stderr,
            )
            return 1

    fig = build_gauge(speed, max_mbps=args.max_mbps, server=server)
    fig.write_html(
        args.output,
        include_plotlyjs=True if args.self_contained else "cdn",
        full_html=True,
    )

    print(f"Download speed: {speed:.2f} Mbps")
    print(f"Saved interactive gauge to {args.output.resolve()}")
    if args.show:
        fig.show()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
