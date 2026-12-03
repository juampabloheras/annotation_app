FROM cloudflare/cloudflared:latest AS tunnel

FROM python:3.11-slim
WORKDIR /opt/annotation

RUN useradd --create-home --shell /bin/bash annotator \
    && install -d -m 0700 -o annotator -g annotator /home/annotator/.ssh
COPY --from=tunnel /usr/local/bin/cloudflared /usr/local/bin/cloudflared
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY data/cases.example.json data/cases.example.json
COPY deploy/render-start.sh deploy/render-start.sh

ENV PYTHONUNBUFFERED=1 \
    ANNOTATION_DATA_DIR=/var/data \
    ANNOTATION_DISABLE_SIGNUP=1 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
USER annotator
EXPOSE 8750
CMD ["bash", "deploy/render-start.sh"]
