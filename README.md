# SignalScope Lab

A dependency-free, browser-based signal analysis tool for engineering education and exploratory measurements. Runs locally; CSV data stays in the browser.

## Features
- CSV import (time in seconds, value; comma or semicolon separator)
- Time-domain waveform, RMS, mean, minimum, maximum and peak-to-peak amplitude
- Radix-2 FFT with a Hann window and DC removal; dominant frequency and spectral chart
- Built-in 50 Hz demonstration with a 150 Hz harmonic
- JSON export of calculated metrics

## Run locally
Requires Python 3 for the static server and Node.js 22 for tests.

```sh
npm test
npm start
```

Open http://localhost:8000. No dependencies, API keys or database required.

## Browser smoke tests

```sh
python -m pip install playwright==1.57.0
python -m playwright install chromium
python tests/browser_test.py
```

The tests cover demo data, CSV import, invalid-input recovery, JSON downloads, canvas rendering and mobile viewport layout. Set `SIGNALSCOPE_URL` to test a deployed instance instead of the local server. Playwright is a test-only dependency.

## CSV format
```csv
time,value
0,0
0.001,0.3
0.002,0.6
```
Provide 8–65,536 samples with timestamps increasing and sample intervals within 1% of the mean interval. Files are limited to 5 MB. Frequency estimates are FFT-bin estimates, not calibrated measurements; zero padding does not improve intrinsic frequency resolution. The spectrum is single-sided and window-amplitude corrected. Do not use this educational tool for safety-critical instrumentation.

## Architecture

```text
CSV or demo signal -> input validation -> signal metrics + FFT
                                    -> canvas plots + JSON export
```

- `analysis.mjs`: deterministic CSV parser, sampling validation, statistics and FFT.
- `app.mjs`: file handling, presentation, canvas rendering and export.
- `index.html`: static UI with a restrictive Content Security Policy.
- `tests/`: deterministic tests for numerical correctness and CSV-to-analysis integration.

## Example workflows

1. Load the built-in signal and identify its 50 Hz fundamental and 150 Hz harmonic.
2. Import uniformly sampled voltage or vibration measurements from a CSV to estimate RMS and dominant frequency.
3. Export measurement metrics as JSON for a lab report or comparison with another measurement.

## Security and limitations

Files are processed locally, not uploaded. No runtime package dependencies, network requests, credentials or database are needed. The interface displays untrusted strings as text, limits files to 5 MB and samples to 65,536, and rejects invalid numerical inputs. The CSP blocks external resources and outbound connections. This is a small educational tool, not a calibrated measurement instrument or a full security audit.

## Hosting
Static hosting such as GitHub Pages is sufficient. After pushing to a repository, enable Pages from the main branch root in repository settings. GitHub Actions runs numerical and Chromium smoke tests on pushes and pull requests. No deployment has been performed as part of this source bundle.

## License
MIT. See [LICENSE](LICENSE).
