"""Compare the browser DSP engine against NumPy using synthetic and measured signals.

Real data: MIT-BIH Arrhythmia Database record 208, MLII, 360 Hz,
distributed by scipy.datasets.electrocardiogram. Educational DSP only.
The test downloads the public fixture through SciPy's checksum registry;
no patient data is committed or used by the deployed application.
"""
import io
import json
import subprocess
import time
from pathlib import Path

import numpy as np
from scipy.datasets import electrocardiogram

ROOT = Path(__file__).resolve().parents[1]
JS = """
import { readFileSync } from 'node:fs';
import { parseCSV, analyze } from './analysis.mjs';
console.log(JSON.stringify(analyze(parseCSV(readFileSync(0,'utf8')))));
"""


def check(name, values, fs):
    values = np.asarray(values, dtype=np.float64)
    n = len(values)
    m = 1 << (n - 1).bit_length()
    times = np.arange(n, dtype=np.float64) / fs
    signal = io.StringIO()
    np.savetxt(signal, np.column_stack((times, values)), delimiter=',',
               header='time,value', comments='', fmt='%.17g')
    started = time.perf_counter()
    run = subprocess.run(['node', '--input-type=module', '-e', JS],
                         input=signal.getvalue(), text=True, capture_output=True,
                         cwd=ROOT, timeout=30, check=True)
    elapsed = time.perf_counter() - started
    result = json.loads(run.stdout)
    mean = np.mean(values)
    centered = values - mean
    window = np.hanning(n)
    raw = np.abs(np.fft.rfft(centered * window, n=m))
    amplitudes = raw / window.sum()
    amplitudes[1:-1] *= 2
    scale = max(float(np.max(np.abs(values))), 1e-100)
    atol = 1e-10 * scale
    assert result['n'] == n
    np.testing.assert_allclose(
        [result['sampleRate'], result['binWidth']], [fs, fs / m],
        rtol=1e-12, atol=0)
    np.testing.assert_allclose(
        [result['mean'], result['rms'], result['min'], result['max'],
         result['peakToPeak']],
        [mean, np.sqrt(np.mean(values**2)), np.min(values), np.max(values),
         np.ptp(values)], rtol=1e-10, atol=atol)
    spectrum = np.asarray(result['spectrum'])
    assert spectrum.shape == (m // 2 + 1, 2)
    np.testing.assert_allclose(spectrum[:, 0], np.fft.rfftfreq(m, 1/fs),
                               rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(spectrum[:, 1], amplitudes,
                               rtol=1e-9, atol=atol)
    peak = int(np.argmax(raw[1:]) + 1)
    if np.max(np.abs(centered)) == 0:
        assert result['dominantFrequency'] is None
    else:
        np.testing.assert_allclose(result['dominantFrequency'], peak * fs / m,
                                   rtol=1e-12, atol=1e-12)
    error = float(np.max(np.abs(spectrum[:, 1] - amplitudes)))
    print(f'PASS {name}: n={n}, fs={fs:g} Hz, max spectrum abs error={error:.3e}, '
          f'CSV + Node startup + analysis + serialization={elapsed*1000:.1f} ms',
          flush=True)


def main():
    t = np.arange(1024) / 1024
    check('mixed harmonic', 2*np.sin(2*np.pi*50*t)+.4*np.sin(2*np.pi*150*t), 1024)
    check('non-power-of-two', 0.25+np.cos(2*np.pi*31*t[:1001]), 1024)
    check('Nyquist', np.where(np.arange(1024) % 2, -2., 2.), 1024)
    check('constant', np.full(512, 3.), 512)
    rng = np.random.default_rng(2026)
    check('seeded noise', rng.normal(size=2048), 2048)
    ecg = electrocardiogram()
    assert len(ecg) == 108000 and np.isfinite(ecg).all()
    check('measured ECG excerpt', ecg[:3601], 360)
    check('measured ECG maximum-size excerpt', ecg[10000:75536], 360)
    print('7/7 independent reference comparisons passed.', flush=True)


if __name__ == '__main__':
    main()
