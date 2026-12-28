# One image for the work-order server, the seeding step and the recorder.
# Same server build as runtime/base/Dockerfile in AssetOpsBench, from the pinned commit. No server code is changed.
FROM scratch AS upstream
ADD https://github.com/ibm-foundation/AssetOpsBench.git#9666d8c37c9116a145a5dd74e0d6d61f4a008d05 /

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
COPY --from=upstream /runtime/base/requirements.lock /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && pip check
COPY --from=upstream /src/servers/ /srv/src/servers/
COPY --from=upstream /src/couchdb/ /srv/src/couchdb/
RUN rm -rf /srv/src/couchdb/scenarios_data && chmod -R u=rwX,go=rX /srv/src
RUN mkdir /srv/task
COPY --chmod=444 generate.py provision.py record.py colleagues.py /srv/task/
# The audit volume takes its owner from this folder.
RUN install -d -o 1001 -g 1001 -m 0700 /audit
ENV PYTHONPATH=/srv/src:/srv/task PYTHONUNBUFFERED=1
WORKDIR /srv
