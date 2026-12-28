"""Optional single-trip adapter. Only operators select the destination and auth."""
import http.client
import json
import os
import re

READ = {
    "trip_list": ("List supported records and current trip dates.", []),
    "trip_history": ("List recent planner operations.", []),
}
WRITE = {
    "trip_add": ("Create a trip item. Use a fresh 32-character lowercase hex request_id and reuse it only for identical retries.", ["item","request_id"]),
    "trip_edit": ("Patch the specified item at its current version. Reuse request_id only for identical retries.", ["id","v","item","request_id"]),
    "trip_undo": ("Undo an eligible trip change on explicit request.", ["change","request_id"]),
}

class Planner:
    def __init__(self):
        self.host=os.environ["PLANNER_HOST"]
        if not re.fullmatch(r"[a-z0-9.-]+",self.host):
            raise RuntimeError("Invalid planner hostname")
        self.headers={
            "User-Agent":"Agentbloc/1.1",
            "Content-Type":"application/json",
            "CF-Access-Client-Id":os.environ["TB_CLIENT_ID"],
            "CF-Access-Client-Secret":os.environ["TB_CLIENT_SECRET"],
            "Authorization":"Bearer "+os.environ["TB_TOKEN"],
        }
        self.tools={**READ, **(WRITE if os.getenv("PLANNER_WRITE")=="true" else {})}

    def run(self,name,args):
        if name not in self.tools or type(args)!=dict or set(args)!=set(self.tools[name][1]):
            raise ValueError("Invalid planner operation or arguments")
        for k,v in args.items():
            if type(v) is not {"item":dict,"v":int}.get(k,str):
                raise ValueError("Invalid argument type")
        if "request_id" in args and not re.fullmatch("[a-f0-9]{32}",args["request_id"]):
            raise ValueError("Expected a 32-character request_id")
        payload=json.dumps(dict(action=name[5:],**args)).encode()
        if len(payload)>32768:
            raise ValueError("Planner request too large")
        conn=http.client.HTTPSConnection(self.host,timeout=16)
        try:
            conn.request("POST","/planner",payload,self.headers)
            response=conn.getresponse()
            if response.status!=200 or response.getheader("Content-Type","").split(";")[0]!="application/json":
                raise ValueError("Planner HTTP "+str(response.status)+". Refresh before retrying.")
            raw=response.read(4194305)
            if len(raw)>4194304:
                raise ValueError("Planner response too large")
            return json.loads(raw)
        finally:
            conn.close()
