FROM python:3.14-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt requirements-postgres.txt ./
RUN pip install --no-cache-dir -r requirements-postgres.txt \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin hero \
    && mkdir -p .bench \
    && chown hero:hero .bench

COPY hero_remote/ hero_remote/
COPY godot/assets/*.wav godot/assets/
COPY tools/migrate_worlds.py tools/wipe_worlds.py tools/
COPY .bench/godot/ .bench/godot/

USER hero
EXPOSE 8876
CMD ["python", "-m", "uvicorn", "hero_remote.game_server:app", "--host", "0.0.0.0", "--port", "8876"]

FROM runtime AS speech
USER root
ENV HF_HOME=/app/.bench/hf
# torch ставим отдельно с CPU-индекса: дефолтный wheel с PyPI тащит CUDA-зависимости.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements-tts.txt ./
RUN pip install --no-cache-dir --ignore-requires-python -r requirements-tts.txt \
    && python -c "from ruaccent import RUAccent; RUAccent().load(omograph_model_size='turbo3.1', use_dictionary=True, tiny_mode=False)" \
    && chown -R hero:hero /app/.bench
USER hero
