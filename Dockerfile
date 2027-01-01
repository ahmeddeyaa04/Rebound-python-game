ARG PYTHON_VERSION=3.13

FROM python:${PYTHON_VERSION}-slim AS builder
WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

FROM python:${PYTHON_VERSION}-slim AS base
ARG UID=1000
ARG GID=1000
RUN groupadd --gid ${GID} player && useradd --uid ${UID} --gid ${GID} --create-home player
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH"

FROM base AS test
COPY --from=builder /opt/venv /opt/venv
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
USER player
CMD ["python", "-m", "pytest", "-v", "-p", "no:cacheprovider", "-W", "ignore:'fc-list' is missing:UserWarning:pygame.sysfont", "-W", "ignore:The system font 'consolas' couldn't be found:UserWarning:pygame.sysfont"]

FROM base AS runtime
COPY --from=builder /opt/venv /opt/venv
COPY main.py config.py ./
COPY assets ./assets
COPY core ./core
COPY effects ./effects
COPY entities ./entities
COPY ui ./ui
USER player
CMD ["python", "main.py"]