# Project notes

freecode reads this file before every change. Add anything it should always remember about this project.

## Speed gauge (Python)

- Local venv: `.venv`; deps are pinned in `requirements.txt` (speedtest-cli, plotly).
- `speed_gauge.py` runs a real download test and writes `speed_gauge.html`; use
  `--demo MBPS` to render the gauge when the network test is unavailable.
- Charts must be written to HTML (`fig.write_html`) rather than `fig.show()`, which
  does nothing in a headless session.
- Headless screenshot check: Chromium at `/usr/lib/chromium/chromium-headless-shell`,
  driven with `/opt/freecode-tools/node_modules/playwright`.

## Web GUI (Flask)

- `speed_gui.py` serves the GUI from `templates/index.html`, `static/style.css`,
  `static/app.js`; start with `.venv/bin/python speed_gui.py --host 0.0.0.0 --port $PORT`.
- Tests run the test in a background thread and expose `/api/test` (202/409),
  `/api/status`, `/api/export` (standalone HTML) and `/healthz`. Only one test at a time.
- `--demo` simulates results; UI copy must say so when it is on.
- The live page leaves the server label to the readings row; exports include it.
- `speed_gauge.build_gauge` is shared by both entry points, so styling stays in one place.
- Playwright check needs `executablePath: '/usr/lib/chromium/chromium-headless-shell'`.
