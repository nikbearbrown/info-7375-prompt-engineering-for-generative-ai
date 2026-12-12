# Sandbox image for task runs. Build: docker build -t apg-sandbox:dev sandbox/
#
# Base pinned by digest (D37, Dec 11, 2026): the python:3.12-slim index
# (Python 3.12.16, Debian trixie) as published on Nov 24, 2026. The image
# used for every run up to Dec 11 was built on Nov 11 from an earlier build
# of the same tag (Nov 5), which is no longer the tag's digest and was not
# kept locally, so it cannot be pinned (docs/08).
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

# pytest and every package it pulls in, pinned at the versions in the image
# the recorded runs used (pip freeze, Dec 11, 2026), so check results do not
# change when a new release ships.
RUN pip install --no-cache-dir \
    pytest==9.2.0 \
    iniconfig==2.3.1 \
    packaging==26.3 \
    pluggy==1.7.0 \
    Pygments==2.21.0

# Non-root user with uid 1000 (matches runAsUser: 1000 in the pod spec).
# /workspace is where the task repo is copied in; the user must own it.
RUN useradd --uid 1000 --create-home apg \
    && mkdir /workspace \
    && chown 1000:1000 /workspace

# Do not write __pycache__ files into the workspace.
ENV PYTHONDONTWRITEBYTECODE=1

USER 1000
WORKDIR /workspace

# Keep the container alive; the harness runs commands in it with kubectl exec.
CMD ["sleep", "infinity"]
