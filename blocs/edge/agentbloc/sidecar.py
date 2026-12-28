"""Run a trusted plugin on a private Unix socket."""
from flask import Flask, jsonify, request
from plugin import Adapter


def create_app(adapter=None):
    adapter = Adapter() if adapter is None else adapter
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024
    schema = getattr(adapter, "schema", lambda field: {"type": "string"})

    @app.get("/tools")
    def tools():
        return jsonify([dict(name=name, description=desc, inputSchema={
            "type": "object", "properties": {key: schema(key) for key in fields},
            "required": fields, "additionalProperties": False,
        }) for name, (desc, fields) in adapter.tools.items()])

    @app.post("/call")
    def call():
        body = request.get_json()
        name, args = body["name"], body["arguments"]
        if (type(name) is not str or name not in adapter.tools or
                type(args) is not dict or set(args) != set(adapter.tools[name][1])):
            return jsonify(error="Invalid operation or arguments")
        try:
            return jsonify(result=adapter.run(name, args))
        except ValueError as exc:
            return jsonify(error=str(exc) if type(exc) is ValueError else "Invalid input")
        except Exception:
            return jsonify(error="Upstream request failed. Verify the result before retrying.")

    return app
