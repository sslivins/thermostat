# Headless FreeCAD for the thermostat enclosure build (mechanical/build.py).
# Pinned: Ubuntu 24.04 base by digest, FreeCAD 1.0.2 conda AppImage by SHA-256
# (digest from the GitHub release asset, FreeCAD/FreeCAD tag 1.0.2).
# FreeCAD 1.0.2 rather than 26.3 (released 2026-12-03): files saved by 1.0.2 open
# in 1.0.x and 26.x; the reverse is not guaranteed. Revisit at Gate 2b.
FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391 AS fetch
ARG FC_URL=https://github.com/FreeCAD/FreeCAD/releases/download/1.0.2/FreeCAD_1.0.2-conda-Linux-x86_64-py311.AppImage
ARG FC_SHA256=e00be00ad9fdb12b05c5002bfd1aa2ea8126f2c1d4e2fb603eb7423b72904f61
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /opt
RUN curl -fsSL -o fc.AppImage "$FC_URL" \
 && echo "$FC_SHA256  fc.AppImage" | sha256sum -c - \
 && chmod +x fc.AppImage && ./fc.AppImage --appimage-extract >/dev/null \
 && rm fc.AppImage && mv squashfs-root freecad

FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*
COPY --from=fetch /opt/freecad /opt/freecad
ENV PATH=/opt/freecad/usr/bin:$PATH \
    FREECAD_VERSION_PIN=1.0.2 \
    HOME=/tmp
ENTRYPOINT ["/opt/freecad/usr/bin/freecadcmd"]
