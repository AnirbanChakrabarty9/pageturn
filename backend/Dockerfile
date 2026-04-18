FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Generate protobuf code
RUN python -m grpc_tools.protoc \
    -I protos \
    --python_out=generated \
    --grpc_python_out=generated \
    protos/library.proto

# Fix grpc generated import: 'import library_pb2' -> 'from generated import library_pb2'
RUN sed -i 's/^import library_pb2/from generated import library_pb2/' generated/library_pb2_grpc.py

# Expose both gRPC and REST ports
EXPOSE 50051 8000

# Default: run both gRPC server and REST gateway
CMD ["sh", "-c", "python -m app.server & uvicorn app.rest_gateway:app --host 0.0.0.0 --port 8000"]
