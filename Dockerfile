FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml .
COPY bot ./bot
RUN pip install --no-cache-dir .
VOLUME ["/data"]
ENV STATE_FILE=/data/notified.json
CMD ["python", "-m", "bot.main"]
