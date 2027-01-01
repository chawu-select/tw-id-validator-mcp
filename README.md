# Taiwan ID Validator (MCP)

Validate Taiwan identifiers inside your AI workflow — deterministic
checksum math an LLM should not guess:

- `validate_tw_tax_id` — Unified Business Number (統一編號) checksum,
  including the 7th-digit-7 special rule
- `validate_tw_national_id` — national ID (身分證字號) format + checksum,
  output masked
- `validate_tw_mobile_carrier` — e-invoice mobile barcode carrier
  (/XXXXXXX) format
- `validate_batch` — up to 100 identifiers per call with counts

Checksum/format only: a pass does not prove an identifier was issued,
is registered, or belongs to anyone. No data is stored; validation is
pure local computation with zero external calls.

Example prompts:
- "Check whether 統編 22099131 is checksum-valid before I save this vendor."
- "Batch-validate these 50 tax IDs and list the invalid ones."
- "Is /ABC1234 a well-formed mobile carrier barcode?"

## Run locally
`PYTHONPATH=src PORT=3000 python3 -m tw_id_tool.server`
then POST JSON-RPC to `http://localhost:3000/mcp`.
Tests: `python3 tests/test_tools.py`
