FROM debian:trixie-slim

ARG GHIDRA_VERSION=12.1.4
ARG GHIDRA_URL=https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.1.4_build/ghidra_12.1.4_PUBLIC_20260921.zip
ARG GHIDRA_SHA256=ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db

RUN apt-get update && apt-get install -y --no-install-recommends \
    openjdk-21-jdk-headless python3 python3-pip python3-venv ca-certificates curl unzip \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
ENV GHIDRA_INSTALL_DIR=/ghidra

RUN curl -fsSL "$GHIDRA_URL" -o /tmp/ghidra.zip \
    && echo "$GHIDRA_SHA256  /tmp/ghidra.zip" | sha256sum -c - \
    && unzip -q /tmp/ghidra.zip -d /tmp \
    && mv "/tmp/ghidra_${GHIDRA_VERSION}_PUBLIC" /ghidra \
    && rm /tmp/ghidra.zip

COPY server.py /opt/server.py

RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-index -f /ghidra/Ghidra/Features/PyGhidra/pypkg/dist pyghidra \
    && /opt/venv/bin/pip install fastmcp

ENV PROJECT_DIR=/project PROJECT_NAME=OpenRow2 PORT=8191
EXPOSE 8191
WORKDIR /ghidra
CMD ["/opt/venv/bin/python", "/opt/server.py"]
