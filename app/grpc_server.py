import asyncio
import grpc
from concurrent.futures import ThreadPoolExecutor

from app.transport.grpc.generated import tyre_damage_pb2_grpc
from app.transport.grpc.handler import TyreDamageGrpcHandler
from app.core.bootstrap import bootstrap_app


async def serve_grpc():
    # Ensure models + DB are ready
    await bootstrap_app()

    server = grpc.aio.server(
        ThreadPoolExecutor(max_workers=10)
    )

    tyre_damage_pb2_grpc.add_TyreDamageServiceServicer_to_server(
        TyreDamageGrpcHandler(),
        server
    )

    server.add_insecure_port("[::]:50051")

    await server.start()
    print("✅ gRPC server running on port 50051")

    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve_grpc())
