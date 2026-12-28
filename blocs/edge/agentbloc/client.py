"""CLI for a trusted, dedicated cloud environment. JSON arguments on stdin."""
import secrets, json, sys, os, urllib.request, urllib.error

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def main():
    name=sys.argv[1]
    url="https://"+os.environ["AB_HOST"]+"/mcp"
    headers={"User-Agent":"Agentbloc/1.0","Accept":"application/json, text/event-stream","Content-Type":"application/json",
        "CF-Access-Client-Id":os.environ["AB_CLIENT_ID"],"CF-Access-Client-Secret":os.environ["AB_CLIENT_SECRET"],
        "Authorization":"Bearer "+os.environ["AB_TOKEN"],"MCP-Protocol-Version":"2025-06-18"}
    def rpc(method,params,rid=None):
        body=dict(jsonrpc="2.0",method=method,params=params)
        if rid is not None: body["id"]=rid
        req=urllib.request.Request(url,json.dumps(body).encode(),headers)
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=45) as r:
            if rid is None: return
            data=json.load(r)
            if "error" in data: sys.exit("Unsupported operation")
            return data["result"]
    rpc("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"agentbloc-cli","version":"0.1"}},1)
    rpc("notifications/initialized",{})
    if name=="tools":
        print(json.dumps(rpc("tools/list",{},2)["tools"]))
        return
    args=json.load(sys.stdin)
    if name in ("trip_add","trip_edit","trip_undo"):
        args.setdefault("request_id",secrets.token_hex(16))
        print("Request ID:",args["request_id"],file=sys.stderr,flush=True)
    response=rpc("tools/call",{"name":name,"arguments":args},2)
    print(response["content"][0]["text"])
    if response.get("isError"):sys.exit(1)

if __name__=="__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        sys.exit("HTTP "+str(e.code))
    except (KeyError,IndexError,ValueError,OSError):
        sys.exit("Check JSON, configuration or connectivity. Verify changes before retrying.")
