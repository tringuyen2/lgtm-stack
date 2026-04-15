from fastapi import FastAPI
import requests
import time

# OpenTelemetry
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

# ====== Setup tracing ======
resource = Resource(attributes={
    "service.name": "fastapi-demo"
})

trace.set_tracer_provider(TracerProvider(resource=resource))
tracer = trace.get_tracer(__name__)

otlp_exporter = OTLPSpanExporter(
    endpoint="http://localhost:4318/v1/traces"  # Tempo OTLP HTTP
)

span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# ====== App ======
app = FastAPI()

FastAPIInstrumentor.instrument_app(app)
RequestsInstrumentor().instrument()


@app.get("/")
def root():
    return {"message": "Hello World"}


@app.get("/work")
def do_work():
    with tracer.start_as_current_span("custom-work-span"):
        time.sleep(0.2)

        # gọi service khác (simulate)
        requests.get("https://httpbin.org/get")

        return {"status": "done"}