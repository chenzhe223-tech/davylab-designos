FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends chromium ffmpeg fonts-noto-cjk fonts-dejavu-core ca-certificates git nodejs && rm -rf /var/lib/apt/lists/*
# Pin official Animate MIT source; do not fetch untrusted code at user request runtime.
RUN git init /opt/animate-source && git -C /opt/animate-source remote add origin https://github.com/cth9191/animate.git && git -C /opt/animate-source fetch --depth 1 origin 7e5eb56feb2dd573f890e1b7b34748af43d58263 && git -C /opt/animate-source checkout --detach FETCH_HEAD && test "$(git -C /opt/animate-source rev-parse HEAD)" = "7e5eb56feb2dd573f890e1b7b34748af43d58263"
ENV KNOWA_ANIMATE_SKILL_ROOT=/opt/animate-source/plugins/animate/skills/animate
WORKDIR /app
COPY knowa-motion/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY knowa-motion/ .
RUN python smoke_test.py
RUN python smoke_test_v3.py
RUN python smoke_test_lowmem.py
RUN python smoke_test_animate.py
RUN python smoke_test_animate_mp4.py
RUN python smoke_test_animate_storycraft.py
ENV PORT=10000
CMD ["sh","-c","uvicorn app:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]
