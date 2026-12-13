FROM python:3.12-slim
WORKDIR /studio
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak-ng fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY requirements.lock .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.lock
COPY app app
COPY studio_director studio_director
COPY engine engine
COPY web/index.html web/
COPY web/static web/static
COPY examples examples
RUN useradd --create-home studio && mkdir -p /studio/data && chown studio:studio /studio/data
USER studio
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8765","--no-access-log","--no-proxy-headers"]
