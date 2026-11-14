# AnimG 1080p Manim Compiler Studio - Production Dockerfile
# Based on official Manim Community image (contains Python, Manim CE, ffmpeg, LaTeX & dvisvgm)
FROM manimcommunity/manim:v0.18.0

USER root

# Install vntex and extra fonts/tools for Vietnamese LaTeX support in both Debian TeXLive and TinyTeX
RUN apt-get update && apt-get install -y --no-install-recommends \
    texlive-lang-other \
    texlive-fonts-recommended \
    && (tlmgr install vntex || true) \
    && (mktexlsr || true) \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy application source code
COPY compiler/ /app/compiler/
COPY web/ /app/web/
COPY server.py /app/server.py

# Create persistent storage directories and pre-warm default template + TeX cache
RUN mkdir -p /app/saved_animations /app/.manim_builds/_shared_tex_cache/Tex /app/.manim_builds/_shared_tex_cache/texts && \
    python -c "from compiler import MANIM_TEMPLATES, compile_and_render; compile_and_render(MANIM_TEMPLATES[0]['code'], scene_name=MANIM_TEMPLATES[0]['scene_name'], quality='low'); compile_and_render(MANIM_TEMPLATES[0]['code'], scene_name=MANIM_TEMPLATES[0]['scene_name'], quality='high')" && \
    chmod -R a+rX /app && \
    chmod -R 777 /app/saved_animations /app/.manim_builds

ENV HOME=/tmp
ENV MPLCONFIGDIR=/tmp/matplotlib
ENV XDG_CACHE_HOME=/tmp/cache
ENV MANIM_STUDIO_HOST=0.0.0.0
ENV PYTHONUNBUFFERED=1

EXPOSE 8765

CMD ["python", "server.py"]
