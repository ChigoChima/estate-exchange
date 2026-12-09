FROM python:3.12-slim
WORKDIR /app
COPY game.py server.py index.html ./
USER 65534
EXPOSE 8000
CMD ["python", "-u", "server.py"]
