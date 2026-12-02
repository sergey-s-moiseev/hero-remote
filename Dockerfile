FROM python:3.14-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt requirements-postgres.txt ./
RUN pip install --no-cache-dir -r requirements-postgres.txt \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin hero \
    && mkdir -p .bench \
    && chown hero:hero .bench

COPY hero_remote/ hero_remote/
COPY LICENSE ./LICENSE
COPY godot/assets/*.wav godot/assets/
COPY tools/migrate_worlds.py tools/wipe_worlds.py tools/
COPY .bench/godot/ .bench/godot/

USER hero
EXPOSE 8876
CMD ["python", "-m", "uvicorn", "hero_remote.game_server:app", "--host", "0.0.0.0", "--port", "8876"]

FROM runtime AS speech
USER root
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu 'torch==2.15.0'
COPY requirements-tts.txt ./
RUN pip install --no-cache-dir -r requirements-tts.txt \
    && chown -R hero:hero /app/.bench
USER hero
