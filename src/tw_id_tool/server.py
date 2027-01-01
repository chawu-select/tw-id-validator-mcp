"""Zero-dependency Streamable HTTP MCP server (JSON-RPC over POST /mcp)."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .tools import (validate_batch, validate_tw_mobile_carrier,
                    validate_tw_national_id, validate_tw_tax_id)

TOOLS = [
    {"name": "validate_tw_tax_id",
     "description": "Validate a Taiwan Unified Business Number (統一編號, 8 digits) checksum, including the 7th-digit-7 special rule. Checksum only.",
     "inputSchema": {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"]}},
    {"name": "validate_tw_national_id",
     "description": "Validate a Taiwan national ID (身分證字號) format and checksum. Output is masked. Checksum only, not identity proof.",
     "inputSchema": {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"]}},
    {"name": "validate_tw_mobile_carrier",
     "description": "Validate a Taiwan e-invoice mobile barcode carrier format (/XXXXXXX). Format only.",
     "inputSchema": {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"]}},
    {"name": "validate_batch",
     "description": "Batch-validate up to 100 Taiwan identifiers. kind: tax_id | national_id | mobile_carrier.",
     "inputSchema": {"type": "object",
                     "properties": {"kind": {"type": "string"},
                                    "values": {"type": "array", "items": {"type": "string"}}},
                     "required": ["kind", "values"]}},
]
_FUNCS = {"validate_tw_tax_id": lambda a: validate_tw_tax_id(a["value"]),
          "validate_tw_national_id": lambda a: validate_tw_national_id(a["value"]),
          "validate_tw_mobile_carrier": lambda a: validate_tw_mobile_carrier(a["value"]),
          "validate_batch": lambda a: validate_batch(a["kind"], a["values"])}


def handle(req: dict):
    method, rid = req.get("method"), req.get("id")
    if method == "initialize":
        result = {"protocolVersion": req.get("params", {}).get("protocolVersion", "2025-03-26"),
                  "capabilities": {"tools": {}},
                  "serverInfo": {"name": "tw-id-validator", "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        p = req.get("params", {})
        fn = _FUNCS.get(p.get("name"))
        if fn is None:
            return {"jsonrpc": "2.0", "id": rid,
                    "error": {"code": -32602, "message": f"unknown tool {p.get('name')}"}}
        try:
            out = fn(p.get("arguments", {}))
            result = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}],
                      "structuredContent": out, "isError": "error" in out}
        except Exception as exc:  # bad arguments
            result = {"content": [{"type": "text", "text": f"error: {exc}"}], "isError": True}
    elif rid is None:  # notification
        return None
    else:
        return {"jsonrpc": "2.0", "id": rid,
                "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": rid, "result": result}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b'{"name":"tw-id-validator","status":"ok","mcp":"POST /mcp"}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except Exception:
            req = {}
        resp = handle(req)
        if resp is None:
            self.send_response(202)
            self.end_headers()
            return
        body = json.dumps(resp, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    port = int(os.environ.get("PORT", "3000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
