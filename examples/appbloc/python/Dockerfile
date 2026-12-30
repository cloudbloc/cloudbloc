FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
WORKDIR /app
COPY --chmod=0444 server.py .
USER 65532:65532
EXPOSE 8080
CMD ["python", "-B", "server.py"]
