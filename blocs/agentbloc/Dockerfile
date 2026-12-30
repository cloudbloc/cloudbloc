FROM python:3.12-slim
WORKDIR /srv
RUN pip install --no-cache-dir Flask==3.1.3 gunicorn==26.2.0 defusedxml==0.7.1 jsonschema==4.25.1
COPY --chmod=0444 approvals.py contract.py files.py gateway.py plugin.py registry.py sidecar.py toolkit.py ./
COPY --chmod=0555 agentbloc/ ./agentbloc/
ENV PYTHONDONTWRITEBYTECODE=1
USER 65532:65532
CMD ["gunicorn","--bind","127.0.0.1:8080","--threads","3","--timeout","45","--worker-tmp-dir","/tmp","gateway:app"]
