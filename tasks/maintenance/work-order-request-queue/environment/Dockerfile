# The agent's machine: a terminal, mcp-tool and the request queue.
# It holds no server code, work-order data, database credential or answer.
# Same contents as runtime/mcp_tool/Dockerfile in AssetOpsBench, built here from the pinned commit
# so that the task needs no image prepared in advance.
FROM scratch AS upstream
ADD https://github.com/ibm-foundation/AssetOpsBench.git#9666d8c37c9116a145a5dd74e0d6d61f4a008d05 /

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
RUN apt-get update \
 && apt-get install -y --no-install-recommends tmux curl jq ripgrep less procps \
 && rm -rf /var/lib/apt/lists/*
COPY --from=upstream /runtime/base/requirements.lock /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
 && pip install --no-cache-dir --no-deps asciinema==2.4.0 && pip check && rm /tmp/requirements.txt
RUN useradd --create-home --shell /bin/bash --uid 1001 agent \
 && mkdir -p /etc/mcp \
 && install -d -o 1001 -g 1001 -m 0711 /app /logs \
 && install -d -o 1001 -g 1001 -m 0700 /app/output /logs/agent /logs/artifacts /logs/verifier
COPY --from=upstream --chmod=644 /runtime/mcp_tool/mcp_endpoint.py /usr/local/bin/mcp_endpoint.py
COPY --from=upstream --chmod=755 /runtime/mcp_tool/mcp-tool /usr/local/bin/mcp-tool
# The server list for mcp-tool. It must match [[environment.mcp_servers]] in task.toml.
COPY --chmod=444 <<'JSON' /etc/mcp/servers.json
{"mcpServers": {"wo": {"type": "streamable-http", "url": "http://wo-mcp:8000/mcp"}}}
JSON
COPY --chmod=444 requests.json /app/requests.json
WORKDIR /app
CMD ["bash"]
