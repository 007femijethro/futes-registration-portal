FROM python:3.12-slim
WORKDIR /app
COPY app.py import_register.py ./
EXPOSE 8080
CMD ["python","app.py"]
