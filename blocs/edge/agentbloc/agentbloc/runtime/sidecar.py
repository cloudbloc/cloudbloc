"""Run a trusted plugin on a private Unix socket."""
from flask import Flask, jsonify, request

from agentbloc.core.contracts import compile_tools
from agentbloc.core.interfaces import ApprovalStore, ToolError
from agentbloc import bind, load_adapter
from ..storage.sqlite import ApprovalQueue


def create_app(adapter=None, *, queue: ApprovalStore | None = None) -> Flask:
    adapter = load_adapter() if adapter is None else bind(adapter)
    if queue is None:
        queue = ApprovalQueue()
    catalog = compile_tools(adapter)
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024

    @app.get("/tools")
    def tools():
        return jsonify([tool.describe() for tool in catalog.values()])

    @app.post("/call")
    def call():
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("name"), str):
            return jsonify(error="Invalid operation or arguments")
        tool = catalog.get(body["name"])
        args = body.get("arguments")
        try:
            if tool is None or not tool.validator.is_valid(args):
                return jsonify(error="Invalid operation or arguments")
            if tool.approval_required:
                request_id = queue.submit(tool.name, args)
                return jsonify(result={"status": "pending_approval", "request_id": request_id})
            return jsonify(result=adapter.run(tool.name, args))
        except ToolError as exc:
            return jsonify(error=str(exc))
        except ValueError:
            return jsonify(error="Invalid input")
        except Exception:
            return jsonify(error="Upstream request failed. Verify the result before retrying.")

    return app
