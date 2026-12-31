ARG PYTHON_VERSION=3.13
FROM python:${PYTHON_VERSION}-slim
ARG UID=1000
ARG GID=1000
RUN groupadd --gid ${GID} player && useradd --uid ${UID} --gid ${GID} --create-home player
WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
RUN pip install -r requirements.txt -r requirements-dev.txt
COPY . .
USER player
CMD ["python", "-m", "pytest", "-v"]
    