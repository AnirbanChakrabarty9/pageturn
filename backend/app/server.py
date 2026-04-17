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
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        options=[
            ("grpc.max_receive_message_length", 10 * 1024 * 1024),
        ],
    )
    library_pb2_grpc.add_LibraryServiceServicer_to_server(
        LibraryServicer(), server
    )

    address = f"[::]:{settings.grpc_port}"
    server.add_insecure_port(address)
    server.start()

    logger.info("PageTurn gRPC server running on %s", address)

    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        server.stop(grace=5)


if __name__ == "__main__":
    serve()
