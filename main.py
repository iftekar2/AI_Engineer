from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from customer_service_project import (
    Ticket,
    Triage,
    TriageError,
    customer_complaint_classifier,
    stream_customer_complaint_classifier,
)

app = FastAPI(title="Support Ticket Triage")

@app.get("/health")
def health(): 
    return {"status": "ok"}

@app.exception_handler(TriageError)
def triage_error_handler(request: Request, exc: TriageError):
    return JSONResponse(status_code=502, content={"error": str(exc)})

@app.post("/triage", response_model=Triage)
def triage(ticekt: Ticket): 
    return customer_complaint_classifier(ticekt)

@app.post("/triage/stream")
def triage_stream(ticket: Ticket):
    return StreamingResponse(
        stream_customer_complaint_classifier(ticket),
        media_type="text/plain",
    )