import grpc
import time
import logging
from app.transport.grpc.generated.callback_pb2 import ProcessCompletedRequest
from app.transport.grpc.generated.callback_pb2_grpc import CallbackServiceStub

logger = logging.getLogger(__name__)

class CallbackClient:
    def __init__(self, target: str, timeout: float = 5.0):
        self.target = target
        self.timeout = timeout

    def send_with_retry(self, process_id, status, result_url=None, error=None):
        max_retries = 5
        backoff = 1.0

        for attempt in range(max_retries):
            try:
                with grpc.insecure_channel(self.target) as channel:
                    stub = CallbackServiceStub(channel)

                    request = ProcessCompletedRequest(
                        process_id=process_id,
                        status=status,
                        result_url=result_url or "",
                        error=error or ""
                    )

                    response = stub.OnProcessCompleted(request, timeout=self.timeout)

                    if response.received:
                        logger.info(f"Callback acknowledged for {process_id}")
                        return True

            except grpc.RpcError as e:
                logger.warning(
                    f"Callback attempt {attempt+1} failed for {process_id}: {e.code()}"
                )

            time.sleep(backoff)
            backoff *= 2

        logger.error(f"Callback permanently failed for {process_id}")
        return False
