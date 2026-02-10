import asyncio
import signal
import traceback
from concurrent.futures import ThreadPoolExecutor

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from grpc_reflection.v1alpha import reflection

from app.transport.grpc.generated import tyre_damage_pb2_grpc
from app.transport.grpc.handler import TyreDamageGrpcHandler
from app.core.bootstrap import bootstrap_app


async def serve_grpc():
    try:
        print("[BOOT] Starting gRPC service bootstrap...")
        await bootstrap_app()
        print("[BOOT] Bootstrap completed")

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

        # ---------------------------
        # Register application service
        # ---------------------------
        tyre_damage_pb2_grpc.add_TyreDamageServiceServicer_to_server(
            TyreDamageGrpcHandler(),
            server,
        )
        print("[GRPC] TyreDamageService registered")

        # ---------------------------
        # Health Check Service
        # ---------------------------
        health_servicer = health.HealthServicer()
        health_pb2_grpc.add_HealthServicer_to_server(
            health_servicer,
            server,
        )
        health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)
        print("[GRPC] Health service registered")

        # ---------------------------
        # gRPC Reflection
        # ---------------------------
        service_names = (
            tyre_damage_pb2_grpc.TyreDamageServiceServicer.__module__,
            health_pb2.DESCRIPTOR.services_by_name["Health"].full_name,
            reflection.SERVICE_NAME,
        )

        reflection.enable_server_reflection(service_names, server)
        print("[GRPC] Reflection enabled")

        # ---------------------------
        # Start server
        # ---------------------------
        server.add_insecure_port("[::]:50051")
        await server.start()
        print("[GRPC] Server listening on :50051")

        stop_event = asyncio.Event()

        async def shutdown():
            print("[SHUTDOWN] Signal received, shutting down gRPC server...")
            try:
                health_servicer.set(
                    "", health_pb2.HealthCheckResponse.NOT_SERVING
                )
                await server.stop(grace=10)
                print("[SHUTDOWN] gRPC server stopped gracefully")
            except Exception:
                print("[SHUTDOWN] Error during shutdown")
                traceback.print_exc()
            finally:
                stop_event.set()

        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(
                sig, lambda: asyncio.create_task(shutdown())
            )

        await stop_event.wait()

    except Exception:
        print("[FATAL] gRPC server crashed during startup")
        traceback.print_exc()
        raise


if __name__ == "__main__":
    try:
        asyncio.run(serve_grpc())
    except Exception:
        print("[FATAL] Unhandled exception in main")
        traceback.print_exc()
