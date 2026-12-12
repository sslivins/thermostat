# Runtime for the ID renders: Blender (bind-mounted, SHA-256-verified official tarball) + ImageMagick for
# captions and the contact sheet. Blender itself is not in the image (keeps builder.mi disk use small).
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 \
      libglu1-mesa libxext6 libgomp1 imagemagick fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
ENV PATH=/opt/blender:$PATH
