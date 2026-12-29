"""Run a trusted plugin on a private Unix socket."""
from flask import Flask, jsonify, request

from contract import ToolError, compile_tools
from plugin import Adapter


def create_app(adapter=None) -> Flask:
    if adapter is None:
        adapter = Adapter()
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
            return jsonify(result=adapter.run(tool.name, args))
        except ToolError as exc:
            return jsonify(error=str(exc))
        except ValueError:
            return jsonify(error="Invalid input")
        except Exception:
            return jsonify(error="Upstream request failed. Verify the result before retrying.")

    return app
