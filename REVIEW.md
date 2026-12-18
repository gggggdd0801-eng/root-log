# v0.7 review / BLACK ROOT × LABORATORY

This change is based on v0.6 (`4a505244976e0e00b361c37393c209521ff46467`). The storage key, record format, sort preference, backup format, photo processing, write guard and forecast/geocoding providers are unchanged. The current forecast additionally requests the existing provider's precipitation field. Charts use the existing three-day forecast and leave missing data blank. The desktop/mobile design remains a single-page, offline-capable PWA.

Do not merge into the production branch until the owner approves. Browser QA uses synthetic records on loopback, not production or an existing device's data. Physical iPhone testing is separate.

`python tests/redesign.py` (requires Python Playwright with Chromium and Pillow). To use a custom Chromium executable, set `ROOTLOG_BROWSER_PATH`.
