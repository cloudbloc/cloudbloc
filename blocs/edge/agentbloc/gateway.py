"""Single-principal, stateless JSON-RPC gateway. Bind to pod loopback only."""
import hashlib, hmac, json, logging, os, threading, time
from collections import deque
from flask import Flask, request, abort, jsonify
from registry import Registry

app=Flask(__name__)
app.config["MAX_CONTENT_LENGTH"]=12*1024*1024
registry = Registry()

@app.get("/ready")
def ready():
    try:
        registry.catalog(refresh=True)
    except Exception:
        abort(503)
    return "", 204

key=os.environ["CLIENT_SHA256"]
if len(key)!=64:
    raise RuntimeError("Missing verifier")
recent=deque()
lock=threading.Lock()

@app.after_request
def private(r):
    r.headers["Cache-Control"]="no-store"
    return r

@app.post("/mcp")
def rpc():
    if request.headers.get("Origin") or request.query_string:
        abort(403)
    value=request.headers.get("Authorization","")
    if not value.startswith("Bearer ") or not hmac.compare_digest(hashlib.sha256(value[7:].encode()).hexdigest(),key):
        abort(401)
    with lock:
        now=time.monotonic()
        while recent and now-recent[0]>60:
            recent.popleft()
        if len(recent)>=90:
            abort(429)
        recent.append(now)
    b=request.get_json()
    if type(b)!=dict or b.get("jsonrpc")!="2.0" or type(b.get("params",{}))!=dict:
        abort(400)
    method=b.get("method")
    params=b.get("params",{})
    rid=b.get("id")
    if rid is None:
        return "",202
    if type(rid) not in (int,str):
        abort(400)
    def reply(result):
        return jsonify(jsonrpc="2.0",id=rid,result=result)
    if method=="initialize":
        return reply(dict(protocolVersion="2025-06-18",capabilities={"tools":{}},serverInfo={"name":"agentbloc","version":"0.3.0"}))
    if method=="ping":
        return reply({})
    if method not in ("tools/list", "tools/call"):
        return jsonify(jsonrpc="2.0",id=rid,error={"code":-32601,"message":"Unknown method"})
    try:
        providers = registry.catalog()
    except Exception:
        abort(503)
    if method=="tools/list":
        return reply({"tools":[tool for _,tool in providers.values()]})
    name=params.get("name")
    if type(name)!=str or name not in providers:
        return jsonify(jsonrpc="2.0",id=rid,error={"code":-32602,"message":"Unknown tool"})
    error=False
    try:
        result=registry.run(name,params.get("arguments",{}))
    except ValueError as exc:
        error=True
        result={"error":str(exc) if type(exc) is ValueError else "Invalid input"}
    except Exception:
        error=True
        result={"error":"Upstream request failed. Verify the result before retrying."}
    app.logger.warning("tool=%s success=%s",name,not error)
    return reply({"isError":error,"content":[{"type":"text","text":json.dumps(result)}]})
