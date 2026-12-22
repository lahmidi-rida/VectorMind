FROM python:3.12-slim
WORKDIR /app
COPY requirements*.txt ./
ARG EXTRAS=web
RUN pip install --no-cache-dir -r requirements-${EXTRAS}.txt
COPY *.py ./
COPY docs docs
COPY web web
EXPOSE 8765
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","8765"]
