FROM python:3.13-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt -r requirements-dev.txt
CMD ["python", "-m", "pytest", "-v"]