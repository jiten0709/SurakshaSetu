# The session image (isolation plan 4.3, 4.4). The pins are IP-8, which is the owner's decision.
# Build context: tools/annotation/. Built only by the owner, with dry-run.sh build.
FROM node:24.24.0-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202
ADD --checksum=sha256:481284aeba50821b2ba3dbd10a9e94e348f85ccc3133b9b8b50ac80123693844 \
  https://registry.npmjs.org/@anthropic-ai/claude-code-linux-arm64/-/claude-code-linux-arm64-2.1.358.tgz \
  /tmp/cc.tgz
RUN tar -xzf /tmp/cc.tgz -C /tmp \
 && install -m 0755 /tmp/package/claude /usr/local/bin/claude \
 && echo "8e28298e689f84b8fbe66f09ecf9acade601a50383a2bf4631bb33dd1c21c401  /usr/local/bin/claude" \
    | sha256sum -c - \
 && rm -rf /tmp/cc.tgz /tmp/package \
 && install -d -m 0755 /etc/claude-code /opt/ss \
 && install -d -o node -g node /proxy /config /work
# --chmod: the session's user must be able to read these, whatever their modes are on the Mac.
# Their folders are made above: COPY would give a folder it makes the files' mode, 0444.
COPY --chmod=0444 image/managed-settings.json /etc/claude-code/managed-settings.json
COPY --chmod=0444 image/session.sh image/forward.mjs image/proxy.mjs image/probe.mjs \
  expected-mounts.txt /opt/ss/
USER node
WORKDIR /work
ENTRYPOINT ["/bin/sh", "/opt/ss/session.sh"]
