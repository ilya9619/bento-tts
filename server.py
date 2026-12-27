import json, os, secrets, time
import onnxruntime as ort
from piper_tts.config import PiperConfig
from http.server import BaseHTTPRequestHandler, HTTPServer
from piper_tts import PiperVoice

key = os.environ['TTS_KEY']
if len(key) < 32:
    raise ValueError('TTS_KEY')
model = os.getenv('MODEL', 'ru_RU-ruslan-medium.onnx')
# Avoid busy-waiting on a shared, CPU-limited instance.
opts = ort.SessionOptions()
opts.intra_op_num_threads = 1
opts.inter_op_num_threads = 1
opts.add_session_config_entry('session.intra_op.allow_spinning', '0')
opts.add_session_config_entry('session.inter_op.allow_spinning', '0')
with open(model + '.json', encoding='utf-8') as config:
    voice = PiperVoice(
        session=ort.InferenceSession(model, sess_options=opts, providers=['CPUExecutionProvider']),
        config=PiperConfig.from_dict(json.load(config)),
    )
if voice.config.sample_rate != 22050:
    raise ValueError('Expected 22050 Hz')

class Handler(BaseHTTPRequestHandler):
    timeout = 8
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(204 if self.path == '/health' else 404)
        self.end_headers()

    def do_POST(self):
        if self.path != '/say' or not secrets.compare_digest(
                self.headers.get('Authorization','').encode(), ('Bearer '+key).encode()):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n <= 1200:
                return self.send_error(413)
            text = self.rfile.read(n).decode().strip()
            if not 0 < len(text) <= 300:
                return self.send_error(400)
            started = time.monotonic()
            pcm = bytearray()
            for chunk in voice.synthesize(text):
                pcm.extend(chunk.audio_int16_bytes)
                if len(pcm) > 1323000:
                    return self.send_error(413)
        except ValueError:
            return self.send_error(400)
        elapsed = round(1000 * (time.monotonic() - started))
        print(f'synth_ms={elapsed} audio_ms={len(pcm)*1000//44100}', flush=True)
        self.send_response(200)
        self.send_header('Content-Type','application/octet-stream')
        self.send_header('Content-Length',str(len(pcm)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(pcm)

HTTPServer((os.getenv('HOST','0.0.0.0'),int(os.getenv('PORT','10000'))),Handler).serve_forever()
