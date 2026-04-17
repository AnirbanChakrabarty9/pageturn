.PHONY: proto run test lint clean

# Generate Python code from .proto files
proto:
	python -m grpc_tools.protoc \
		-I backend/protos \
		--python_out=backend/generated \
		--grpc_python_out=backend/generated \
		backend/protos/library.proto
	@echo "Proto files generated in backend/generated/"

# Run the gRPC server
run:
	cd backend && python -m app.server

# Run backend tests
test:
	cd backend && python -m pytest tests/ -v

# Lint
lint:
	cd backend && python -m flake8 app/ tests/

# Clean generated files
clean:
	rm -rf backend/generated/*.py
	find . -type d -name __pycache__ -exec rm -rf {} +
