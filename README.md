# SignalScope Lab

[![Tests](https://github.com/emirhankaya-AFK/signalscope-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/emirhankaya-AFK/signalscope-lab/actions/workflows/ci.yml)

A dependency-free, browser-based signal analysis tool for engineering education and exploratory measurements. Runs locally; CSV data stays in the browser.

## Engineering portfolio

SignalScope Lab is a small, auditable measurement-analysis application, not a general-purpose audio editor. It demonstrates numerical programming, digital signal processing, input validation, browser graphics, accessible interaction, test automation and reproducible independent numerical validation in a single end-to-end workflow.

| Related tool | Documented purpose | SignalScope Lab's focus |
| --- | --- | --- |
| [Audacity Plot Spectrum](https://manual.audacityteam.org/man/plot_spectrum.html) | Frequency analysis of selected audio, with adjustable FFT settings and text export | Direct time/value CSV measurements, engineering statistics, waveform and linear-amplitude spectrum, JSON summary |
| [Falstad DFT applet](https://www.falstad.com/fft/directions.html) | Interactive demonstration of the discrete Fourier transform | Analysis of imported measurements with sampling validation and reproducible numerical tests |
| [fft.js](https://github.com/indutny/fft.js/) | JavaScript FFT library | Complete local-first measurement workflow, rather than a library API |

These are complementary tools, not an exhaustive market comparison. No claim of a novel FFT algorithm, superior speed, or exclusive features is made. The differentiator is the combination of a dependency-free application, transparent DSP implementation, independent reference checks and measured-data validation.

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

### Recorded validation evidence

[GitHub Actions run 49149218754](https://github.com/emirhankaya-AFK/signalscope-lab/actions/runs/49149218754), commit `334fbebca33d4cf27adaa0509597ea5f9677d581`: 19 numerical tests, 9 Chromium tests, and 7 independent NumPy comparisons passed.

| Reference case | Samples | Sample rate (Hz) | Maximum absolute spectrum error |
| --- | ---: | ---: | ---: |
| Mixed harmonic | 1,024 | 1,024 | 8.882e-16 |
| Non-power-of-two | 1,001 | 1,024 | 2.220e-16 |
| Nyquist | 1,024 | 1,024 | 8.882e-16 |
| Constant | 512 | 512 | 0 |
| Seeded noise | 2,048 | 2,048 | 9.714e-17 |
| Measured ECG | 3,601 | 360 | 6.106e-16 |
| Measured ECG (maximum input) | 65,536 | 360 | 3.331e-15 |

The maximum-size measured-data case took 157.3 ms for CSV transfer, Node startup, analysis and serialization combined on that CI runner. These are historical results from one execution, not universal accuracy or speed guarantees.

The browser suite also measures the time from an actual CSV input change event until two animation frames after successful analysis and chart updates, using the browser's monotonic clock. It reports three repetitions and their median at desktop and mobile viewport sizes; emulated viewport sizes are not physical mobile-device benchmarks. See the latest CI log for the measurements.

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

For an oscilloscope or sensor export, convert the time column to seconds, retain the original measurement unit in the value column, and check the timestamp spacing. A vibration measurement can reveal a dominant periodic component; voltage data can support RMS and ripple comparisons. The tool cannot identify a fault or its cause from a spectral peak alone. For real-data reproduction, the ECG excerpts in the reference suite are a non-clinical validation of the numerical pipeline.

## Security and limitations

Files are processed locally, not uploaded. No runtime package dependencies, network requests, credentials or database are needed. The interface displays untrusted strings as text, limits files to 5 MB and samples to 65,536, and rejects invalid numerical inputs. The CSP blocks external resources and outbound connections. This is a small educational tool, not a calibrated measurement instrument or a full security audit.

## Hosting
Static hosting such as GitHub Pages is sufficient. After pushing to a repository, enable Pages from the main branch root in repository settings. GitHub Actions runs numerical and Chromium smoke tests on pushes and pull requests. [Public demo (requires GitHub Pages activation)](https://emirhankaya-afk.github.io/signalscope-lab/).

## License
MIT. See [LICENSE](LICENSE).
