# SignalScope Lab

[![Tests](https://github.com/emirhankaya-AFK/signalscope-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/emirhankaya-AFK/signalscope-lab/actions/workflows/ci.yml)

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

The tests cover demo data, CSV import, invalid-input recovery, JSON downloads, canvas rendering, mobile layout down to 320 px, maximum-size input, keyboard controls and absence of external requests. Set `SIGNALSCOPE_URL` to test a deployed instance instead of the local server. Playwright is a test-only dependency.

## CSV format
```csv
time,value
0,0
0.001,0.3
0.002,0.6
0.003,0.9
0.004,0.6
0.005,0.3
0.006,0
0.007,-0.3
```
Provide 8–65,536 samples with timestamps increasing and sample intervals within 1% of the mean interval. Files are limited to 5 MB. Frequency estimates are FFT-bin estimates, not calibrated measurements; zero padding does not improve intrinsic frequency resolution. The spectrum is single-sided and window-amplitude corrected. Do not use this educational tool for safety-critical instrumentation.

## Numerical method and performance

The sample rate is estimated from the first and last timestamps. RMS is computed using scaled squares to reduce underflow and overflow; the mean uses compensated summation. The spectrum subtracts the mean, applies a Hann window, pads to the next power of two, and uses an iterative radix-2 FFT. Single-sided amplitudes divide by the window sum, with the DC and Nyquist bins not doubled. The dominant frequency is the non-DC bin with the largest raw DFT magnitude before one-sided display scaling, not necessarily the fundamental. This avoids incorrectly ranking adjacent window leakage above a Nyquist tone. Uniform sampling is required; aliasing above the Nyquist frequency cannot be recovered.

For N input samples and M FFT points (next power of two), analysis uses O(N + M log M) time and O(N + M) memory. Dense charts retain per-pixel minimum and maximum values for display; calculations always use the complete signal. Device pixel ratio is capped at 3 and resize redraws are coalesced. These are design bounds, not measured latency claims.

## Independent numerical validation

The test-only NumPy reference implementation compares every frequency bin, single-sided amplitude, dominant frequency and summary metric. Seven deterministic cases cover harmonics, zero padding, Nyquist, DC, seeded noise, and two real ECG excerpts (including 65,536 samples). The real recording is the publicly documented [MIT-BIH Arrhythmia Database record 208, MLII lead](https://docs.scipy.org/doc/scipy/reference/generated/scipy.datasets.electrocardiogram.html), sampled at 360 Hz. SciPy's dataset registry verifies its checksum. This project does not interpret ECGs clinically.

Run the independent check with Python 3.12 and Node.js 22:

```sh
python -m pip install numpy==2.4.1 scipy==1.17.0 pooch==1.8.2
python tests/reference_test.py
```

This optional validation downloads public test data during CI; the production app remains offline-capable once loaded, without third-party runtime dependencies. The test prints measured elapsed time for CSV parsing, Node startup, analysis and serialization together; this is not browser latency or a performance guarantee.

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
Static hosting such as GitHub Pages is sufficient. After pushing to a repository, enable Pages from the main branch root in repository settings. GitHub Actions runs numerical and Chromium smoke tests on pushes and pull requests. [Public demo (requires GitHub Pages activation)](https://emirhankaya-afk.github.io/signalscope-lab/).

## License
MIT. See [LICENSE](LICENSE).
