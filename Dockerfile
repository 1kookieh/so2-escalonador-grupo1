FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev make python3 python3-matplotlib \
    && apt-get clean

WORKDIR /app
COPY Makefile ./
COPY src/ src/
RUN make
COPY geradores/ geradores/
COPY scripts/ scripts/
COPY tests/ tests/

CMD ["bash"]
