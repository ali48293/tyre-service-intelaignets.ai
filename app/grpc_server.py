import asyncio
import signal
from concurrent.futures import ThreadPoolExecutor

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc

from app.transport.grpc.generated import tyre_damage_pb2_grpc
from app.transport.grpc.handler import TyreDamageGrpcHandler
from app.core.bootstrap import bootstrap_app


async def serve_grpc():
    await bootstrap_app()

    server = grpc.aio.server(
        ThreadPoolExecutor(max_workers=10),
        options=[
            ("grpc.keepalive_time_ms", 30000),
            ("grpc.keepalive_timeout_ms", 10000),
            ("grpc.keepalive_permit_without_calls", 1),
            ("grpc.http2.max_pings_without_data", 0),
            ("grpc.http2.min_time_between_pings_ms", 10000),
            ("grpc.http2.min_ping_interval_without_data_ms", 10000),
        ],
    )

    tyre_damage_pb2_grpc.add_TyreDamageServiceServicer_to_server(
        TyreDamageGrpcHandler(),
        server,
    )

    health_servicer = health.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(
        health_servicer,
        server,
    )
    health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port("[::]:50051")
    await server.start()
    print("gRPC server listening on :50051")

    stop_event = asyncio.Event()

    async def shutdown():
        health_servicer.set(
            "", health_pb2.HealthCheckResponse.NOT_SERVING
        )
        await server.stop(grace=10)
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(shutdown()))

    await stop_event.wait()


if __name__ == "__main__":
    asyncio.run(serve_grpc())
