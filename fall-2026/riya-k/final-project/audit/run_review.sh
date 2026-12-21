#!/bin/sh
# Read-only Claude review of the packet. Run from the final-project folder AFTER audit/predictions.md is committed.
# Tools limited to Read, Glob, Grep; no MCP; no settings; nothing can be written.
claude -p --model claude-opus-5-5 --output-format json --tools "Read,Glob,Grep" --allowedTools "Read,Glob,Grep" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --setting-sources "" --no-session-persistence \
  < audit/review-prompt.md > audit/review-raw.json
