FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOST=0.0.0.0
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py crew.py ./
COPY templates/ templates/
COPY static/ static/
RUN useradd --create-home --uid 1000 appuser && mkdir reports && chown 1000:1000 reports
USER 1000
EXPOSE 5000
CMD ["python", "app.py"]
