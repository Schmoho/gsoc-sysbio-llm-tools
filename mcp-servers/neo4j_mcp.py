import logging
import os

import flask
from flask import jsonify, request
import requests

app = flask.Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _neo4j_config():
    """Read Neo4j HTTP endpoint configuration from environment variables."""
    base_url = os.environ.get("NEO4J_HTTP_URL", "http://localhost:7474").rstrip("/")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD")
    auth = (user, password) if password else None
    return f"{base_url}/db/{database}/tx/commit", auth


def _execute_cypher(query, parameters):
    """Execute a Cypher statement via Neo4j's HTTP Transactional Cypher API."""
    endpoint, auth = _neo4j_config()
    response = requests.post(
        endpoint,
        headers={
            "Accept": "application/json;charset=UTF-8",
            "Content-Type": "application/json",
        },
        auth=auth,
        json={"statements": [{"statement": query, "parameters": parameters}]},
        timeout=15,
    )
    if response.status_code in (401, 403):
        raise PermissionError(
            "Neo4j authentication failed. Configure NEO4J_USER and NEO4J_PASSWORD."
        )
    response.raise_for_status()
    return response.json()


@app.route('/mcp/neo4jsbml/query', methods=['POST'])
def neo4jsbml_query():
    """Executes a Cypher query against the grounded Neo4j database."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "error": "Expected a JSON object payload."}), 400

    query = data.get("query")
    if not isinstance(query, str) or not query.strip():
        return jsonify({"status": "error", "error": "Field 'query' must be a non-empty string."}), 400

    parameters = data.get("parameters") or {}
    if not isinstance(parameters, dict):
        return jsonify({"status": "error", "error": "Field 'parameters' must be a JSON object."}), 400

    try:
        payload = _execute_cypher(query, parameters)
    except PermissionError as exc:
        logger.warning("Neo4j authorization error: %s", exc)
        return jsonify({"status": "error", "error": str(exc)}), 401
    except requests.exceptions.RequestException as exc:
        logger.error("Failed to reach Neo4j HTTP endpoint: %s", exc)
        return jsonify({
            "status": "error",
            "error": f"Neo4j query request failed: {exc}",
        }), 503
    except ValueError as exc:
        logger.error("Invalid JSON response from Neo4j: %s", exc)
        return jsonify({
            "status": "error",
            "error": "Received invalid JSON response from Neo4j.",
        }), 502

    errors = payload.get("errors") or []
    if errors:
        status_code = 400 if any(
            str(err.get("code", "")).startswith("Neo.ClientError") for err in errors
        ) else 500
        return jsonify({"status": "error", "errors": errors}), status_code

    results = payload.get("results") or []
    first_result = results[0] if results else {}
    columns = first_result.get("columns") or []
    records = [
        dict(zip(columns, entry.get("row", [])))
        for entry in first_result.get("data", [])
    ]

    return jsonify({
        "status": "success",
        "columns": columns,
        "records": records,
        "row_count": len(records),
    }), 200


if __name__ == '__main__':
    app.run(port=5005)
