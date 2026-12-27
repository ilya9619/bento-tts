FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir piper-tts==1.9.2
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/ruslan/medium/ru_RU-ruslan-medium.onnx ./ru_RU-ruslan-medium.onnx
ADD https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/ruslan/medium/ru_RU-ruslan-medium.onnx.json ./ru_RU-ruslan-medium.onnx.json
RUN echo '0e1ca670683224328d07a6b28d45295dd00de18f50d4b94b62882b8e39681ffa  ru_RU-ruslan-medium.onnx' | sha256sum -c - && echo '430d08ebafe33b6d187a7d7918517b9ab410534230d426db94452b32ebb13de1  ru_RU-ruslan-medium.onnx.json' | sha256sum -c - && chmod 444 *.onnx*
COPY server.py .
USER 10001
CMD ["python","server.py"]
