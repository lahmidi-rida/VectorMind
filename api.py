import os
from functools import lru_cache
from fastapi import FastAPI, UploadFile, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from workspace import ROOT, Workspace, LIMIT
from retrieval import methods, generate
from benchmark import report
from evidence import screen, citations_valid

app = FastAPI(title="VectorMind",docs_url="/reference")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost","testserver"])

@lru_cache
def db():
    return Workspace(os.getenv("VM_DB",ROOT/"data"/"library.db"))

@app.middleware("http")
async def local_requests(request:Request,call_next):
    if request.method!="GET":
        origin = request.headers.get("origin")
        if origin and origin!="http://"+request.headers["host"]:
            return JSONResponse({"detail":"Use the local workspace."},403)
        if int(request.headers.get("content-length","0"))>LIMIT+65536:
            return JSONResponse({"detail":"File exceeds 5 MiB."},413)
    return await call_next(request)

@app.get("/api/library")
def library():
    return dict(docs=db().documents(),methods=methods())

@app.post("/api/library")
def upload(file:UploadFile):
    try:
        db().update(file.filename,file.file.read(LIMIT+1))
    except ValueError as exc:
        raise HTTPException(400,str(exc))
    except Exception:
        raise HTTPException(400,"Cannot extract this document.")
    return library()

@app.delete("/api/library")
def remove(name:str):
    db().update(name)
    return library()

class Query(BaseModel):
    question:str = Field(min_length=1,max_length=600)
    method:str = "original"
    minimum:float = Field(default=0,ge=0,le=1)
    rag:bool = False
    sources:list[str] = Field(default_factory=list,max_length=3)
    history:list[str] = Field(default_factory=list,max_length=4)

@app.post("/api/search")
def search(query:Query):
    if not query.question.strip() or query.method not in methods():
        raise HTTPException(400,"Check question and retrieval method.")
    try:
        hits = (db().compare(query.question,query.method,query.sources)
                if query.sources else db().search(query.question,query.method))
    except Exception:
        raise HTTPException(503,"Index unavailable. Check installed models and dependencies.")
    result = screen(query.question, hits, query.minimum)
    hits = result["hits"]
    if query.rag and any(not any(h[1] == source for h in hits) for source in query.sources):
        result["warning"] = "Generation skipped because a selected source lacks evidence."
        return result
    if hits and query.rag:
        try:
            answer = generate(dict(current=query.question,prior=[h[:600] for h in query.history],compare=query.sources),hits)
            if citations_valid(answer, len(hits)):
                result["answer"] = answer
            else:
                result["warning"] = "Answer withheld because citations were missing or invalid."
        except Exception:
            result["warning"] = "Ollama unavailable. Showing retrieved passages only."
    return result

@app.get("/api/benchmark")
def benchmark(dense:bool=False):
    return report([m for m in methods() if dense or m!="multilingual"])

app.mount("/",StaticFiles(directory=ROOT/("dist" if (ROOT/"dist/index.html").exists() else "web"),html=True))
