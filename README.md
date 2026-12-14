# Download speed gauge

Runs an internet download test with `speedtest-cli` and draws the result as an
interactive Plotly gauge.

## Setup

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## Web GUI

```sh
python speed_gui.py          # open http://127.0.0.1:8000
python speed_gui.py --demo   # simulated results, no network test
```

Press **Run speed test**; the page shows which stage is running, then redraws the
gauge when the result arrives. **Save gauge** downloads a standalone HTML copy
with Plotly embedded, so it still opens offline. The last result also loads when
you reload the page.

Flags: `--host`, `--port` (default 8000), `--demo`, `--debug`.

## Run the command line version

```sh
python speed_gauge.py                  # real test -> speed_gauge.html
python speed_gauge.py --show           # open the result in a browser
python speed_gauge.py --demo 84.4      # draw the gauge without a network test
python speed_gauge.py --max 500        # change the top of the dial
```

## Tests

```sh
pip install -r requirements-dev.txt
python -m pytest tests --junitxml=test-results/junit.xml
```

Covers gauge scaling, the page render, a simulated GUI run, HTML export, the
"already running" conflict, and the failed-test message.

## What was wrong in the original snippet

| Original | Problem | Fix |
| --- | --- | --- |
| `import speedtest` | The package on PyPI is `speedtest-cli`, not `speedtest` | `pip install speedtest-cli` |
| `go.figure(...)` | Plotly classes are capitalised; there is no `go.figure` | `go.Figure(...)` |
| `Value=speed` | Argument names are lowercase, so Plotly raised a `TypeError` | `value=speed` |
| `fig.show()` | Opens a browser window; in a terminal or on a server it does nothing visible | write `speed_gauge.html`, use `--show` locally |

Also added: a best-server lookup, error handling for failed tests, a readable
number suffix, and a dial that grows when the speed is above the range.
## Powered By Zetaking125
