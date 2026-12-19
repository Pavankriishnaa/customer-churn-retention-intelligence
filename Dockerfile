FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MLFLOW_ENABLE_TELEMETRY=false \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false OMP_NUM_THREADS=1 HOME=/tmp
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* && useradd --uid 10001 --no-create-home appuser
COPY requirements-dashboard.txt requirements-runtime.txt ./
RUN python -m pip install --no-cache-dir -r requirements-runtime.txt && python -m pip check
# Refresh OS patches independently of the large ML layer. No runtime dependency
# requires setuptools or its bundled build libraries.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y setuptools && python -m pip check \
    && python -m pip uninstall -y pip
COPY src/*.py ./src/
COPY api/*.py ./api/
COPY dashboard/*.py ./dashboard/
USER 10001
CMD ["python","-m","uvicorn","api.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]

