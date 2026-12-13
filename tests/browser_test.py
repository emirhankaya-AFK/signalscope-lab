"""Chromium smoke tests against the real static application."""
import json
import math
import os
from statistics import median
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import unittest
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]

class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
        Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = os.environ.get('SIGNALSCOPE_URL', f'http://127.0.0.1:{cls.server.server_port}/')
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.context = self.browser.new_context(accept_downloads=True, viewport={'width': 1280, 'height': 900})
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        response = self.page.goto(self.url)
        self.assertEqual(response.status, 200)
        expect(self.page.locator('#status')).to_have_text('Signal analyzed successfully.')

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def metric(self, name):
        return self.page.locator('.metric').filter(has=self.page.get_by_text(name, exact=True)).locator('strong')

    def upload(self, content):
        self.page.locator('#file').set_input_files({'name': 'test.csv', 'mimeType': 'text/csv', 'buffer': content.encode()})

    def test_demo(self):
        expect(self.metric('Dominant frequency')).to_have_text('50 Hz')
        expect(self.metric('Samples')).to_have_text('1024')
        expect(self.page.locator('#export')).to_be_enabled()

    def test_csv_import(self):
        self.upload('time,value\n' + '\n'.join(f'{i/256},{math.sin(2*math.pi*16*i/256)}' for i in range(256)))
        expect(self.metric('Dominant frequency')).to_have_text('16 Hz')
        expect(self.metric('Samples')).to_have_text('256')

    def test_invalid_csv_and_recovery(self):
        self.upload('time,value\n0,invalid')
        expect(self.page.locator('#status')).to_contain_text('Invalid row')
        expect(self.page.locator('#export')).to_be_disabled()
        expect(self.page.locator('.metric')).to_have_count(0)
        self.page.locator('#demo').click()
        expect(self.metric('Dominant frequency')).to_have_text('50 Hz')

    def test_export(self):
        with self.page.expect_download() as event:
            self.page.locator('#export').click()
        download = event.value
        self.assertEqual(download.suggested_filename, 'signal-metrics.json')
        metrics = json.loads(download.path().read_text())
        self.assertEqual(metrics['dominantFrequency'], 50)
        self.assertNotIn('spectrum', metrics)

    def test_chart_rendering(self):
        for element in ['#wave', '#fft']:
            canvas = self.page.locator(element)
            self.assertTrue(canvas.evaluate('c => c.width > 0 && c.height > 0 && c.getContext("2d").getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4===3&&v>0)'))

    def test_mobile_viewport(self):
        for width in (320, 375, 768):
            self.page.set_viewport_size({'width': width, 'height': 812})
            expect(self.page.locator('#export')).to_be_visible()
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), width)

    def test_maximum_samples(self):
        self.upload('time,value\n' + '\n'.join(f'{i/1024},{math.sin(2*math.pi*50*i/1024)}' for i in range(65536)))
        expect(self.metric('Samples')).to_have_text('65536')
        expect(self.metric('Dominant frequency')).to_have_text('50 Hz')
        expect(self.page.locator('#export')).to_be_enabled()

    def test_no_external_requests(self):
        requests = []
        self.page.on('request', lambda req: requests.append(req.url))
        self.page.reload()
        expect(self.metric('Dominant frequency')).to_have_text('50 Hz')
        self.page.locator('#demo').click()
        self.assertTrue(all(url.startswith(self.url) for url in requests), requests)

    def test_keyboard_demo_control(self):
        self.page.locator('#demo').focus()
        self.page.keyboard.press('Enter')
        expect(self.metric('Dominant frequency')).to_have_text('50 Hz')
        expect(self.page.locator('#demo')).to_be_focused()

    def test_browser_import_performance(self):
        content = 'time,value\n' + '\n'.join(f'{i/1024},{math.sin(2*math.pi*50*i/1024)}' for i in range(65536))
        for width, height in ((1280, 900), (375, 812)):
            self.page.set_viewport_size({'width': width, 'height': height})
            times = []
            for _ in range(3):
                self.page.locator('#demo').click()
                self.page.evaluate("""() => {
                    window.importTiming = new Promise(resolve => {
                        const input = document.getElementById('file');
                        input.addEventListener('change', () => {
                            const start = performance.now();
                            const status = document.getElementById('status');
                            const observer = new MutationObserver(() => {
                                if (status.textContent !== 'Signal analyzed successfully.') return;
                                observer.disconnect();
                                requestAnimationFrame(() => requestAnimationFrame(
                                    () => resolve(performance.now() - start)
                                ));
                            });
                            observer.observe(status, {childList: true, characterData: true, subtree: true});
                        }, {once: true, capture: true});
                    });
                }""")
                self.upload(content)
                expect(self.metric('Samples')).to_have_text('65536')
                expect(self.metric('Dominant frequency')).to_have_text('50 Hz')
                expect(self.page.locator('#export')).to_be_enabled()
                elapsed = self.page.evaluate('() => window.importTiming')
                self.assertTrue(math.isfinite(elapsed) and elapsed >= 0)
                times.append(elapsed)
            print(f'BROWSER PERFORMANCE: {width}x{height}, 65536 samples, '
                  f'runs_ms={[round(t, 1) for t in times]}, median_ms={median(times):.1f}, '
                  f'Chromium {self.browser.version}', flush=True)

if __name__ == '__main__':
    unittest.main(verbosity=2)
