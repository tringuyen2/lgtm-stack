from fastapi import FastAPI, Response
import time
import random

# OpenTelemetry
from opentelemetry import metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

# ====== Setup metrics ======
resource = Resource(attributes={
    "service.name": "fastapi-metrics-demo"
})

# PUSH: app sends to OTel collector every 10s -> Mimir
otlp_exporter = OTLPMetricExporter(
    endpoint="http://192.168.0.117:30320/v1/metrics"
)

# PULL: OTel collector scrapes GET /metrics on this app
prometheus_reader = PrometheusMetricReader()

meter_provider = MeterProvider(
    resource=resource,
    metric_readers=[
        PeriodicExportingMetricReader(otlp_exporter, export_interval_millis=10000),
        prometheus_reader,
    ]
)
metrics.set_meter_provider(meter_provider)
meter = metrics.get_meter(__name__)

# ====== Define instruments ======
request_counter = meter.create_counter(
    name="http_requests_total",
    description="Total number of HTTP requests",
    unit="1",
)

request_duration = meter.create_histogram(
    name="http_request_duration_seconds",
    description="HTTP request duration in seconds",
    unit="s",
)

active_users = meter.create_up_down_counter(
    name="active_users",
    description="Number of active users",
    unit="1",
)

# ====== App ======
app = FastAPI()


@app.get("/metrics")
def get_metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/")
def root():
    request_counter.add(1, {"endpoint": "/", "method": "GET", "status": "200"})
    return {"message": "Hello from metrics demo"}


@app.get("/work")
def do_work():
    start = time.time()

    # Simulate variable workload
    duration = random.uniform(0.05, 0.5)
    time.sleep(duration)

    status = "200" if random.random() > 0.1 else "500"

    request_counter.add(1, {"endpoint": "/work", "method": "GET", "status": status})
    request_duration.record(time.time() - start, {"endpoint": "/work"})

    if status == "500":
        return Response(content="Internal error", status_code=500)
    return {"status": "done", "duration": round(duration, 3)}


@app.get("/users/login")
def login():
    active_users.add(1, {"region": "vn"})
    request_counter.add(1, {"endpoint": "/users/login", "method": "GET", "status": "200"})
    return {"status": "logged in"}


@app.get("/users/logout")
def logout():
    active_users.add(-1, {"region": "vn"})
    request_counter.add(1, {"endpoint": "/users/logout", "method": "GET", "status": "200"})
    return {"status": "logged out"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
