"""PageTurn gRPC server entry point."""

import logging
import sys
from concurrent import futures

import grpc

from app.config import settings
from app.grpc_servicer import LibraryServicer
from generated import library_pb2_grpc

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("pageturn")


def serve():
    """Start the gRPC server and block until terminated.

    Uses a thread pool of 10 workers and allows 10 MB messages.
    """
    # Thread pool for handling concurrent requests
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        options=[
            # Allow larger messages for batch operations
            ("grpc.max_receive_message_length", 10 * 1024 * 1024),
        ],
    )
    library_pb2_grpc.add_LibraryServiceServicer_to_server(
        LibraryServicer(), server
    )

    # Listen on all interfaces
    address = f"[::]:{settings.grpc_port}"
    server.add_insecure_port(address)
    server.start()

    logger.info("PageTurn gRPC server running on %s", address)

    try:
        # Block until KeyboardInterrupt
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        # Grace period allows in-flight requests to complete
        server.stop(grace=5)


if __name__ == "__main__":
    serve()
