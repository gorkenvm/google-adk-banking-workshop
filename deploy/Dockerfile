FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY src/bank_assistant/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && pip check
RUN useradd --create-home --uid 10001 workshop
COPY --chown=workshop:workshop src/ ./src/
COPY --chown=workshop:workshop deploy/ ./deploy/
USER workshop
CMD ["python", "deploy/server.py"]
