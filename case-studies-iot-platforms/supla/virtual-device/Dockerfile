# Builds sd4linux (SUPLA "device for Linux") from source and runs it as a virtual device.
FROM ubuntu:26.04

RUN apt-get update -y \
    && apt-get install -y --no-install-recommends \
       ca-certificates git build-essential cmake \
       libssl-dev libcurl4-openssl-dev libyaml-cpp-dev gawk \
    && rm -rf /var/lib/apt/lists/*

# Pin SUPLA_DEVICE_REF to a tag/commit if you want a reproducible build
ARG SUPLA_DEVICE_REF=main
RUN git clone --depth 1 --branch ${SUPLA_DEVICE_REF} https://github.com/SUPLA/supla-device.git /src \
    && cd /src/extras/examples/linux && mkdir build && cd build \
    && cmake .. -DCMAKE_BUILD_TYPE=Release && make -j"$(nproc)" \
    && mv supla-device-linux /usr/local/bin/ \
    && rm -rf /src

WORKDIR /supla-device
ENTRYPOINT ["/usr/local/bin/supla-device-linux", "-c", "conf/supla-device.yaml"]
