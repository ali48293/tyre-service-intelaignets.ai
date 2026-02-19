import grpc
import tempfile
import os

from app.transport.grpc.generated import (
    tyre_damage_pb2,
    tyre_damage_pb2_grpc
)

from app.core.tyre_service import (
    detect_damage as detect_damage_service,
    get_task_status
)

from app.infra.db import StatusEnum

import asyncio
from app.core.callback_client import CallbackClient

from app.core.settings import settings

class TyreDamageGrpcHandler(
    tyre_damage_pb2_grpc.TyreDamageServiceServicer
):
    """
    gRPC → Domain (tyre_service)
    """

    async def DetectDamage(self, request, context):
        file = None
        image_url = request.image_url or None
        tmp_path = None

        if request.image_bytes:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
            tmp.write(request.image_bytes)
            tmp.close()
            tmp_path = tmp.name

            class GrpcUploadFile:
                def __init__(self, path):
                    self.filename = "grpc_image.jpg"
                    self.content_type = "image/jpeg"
                    self._path = path

                async def read(self):
                    with open(self._path, "rb") as f:
                        return f.read()


            file = GrpcUploadFile(tmp_path)

        if not file and not image_url:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Either image_bytes or image_url must be provided"
            )

        try:
            saved_task = await detect_damage_service(
                file=file,
                image_url=image_url
            )

            print(f"[GRPC] DetectDamage initiated for process_id={saved_task.process_id}")
            asyncio.create_task(
                self._watch_and_callback(saved_task.process_id)
            )

            result_dict = {
                "process_id": saved_task.process_id,
                "start_time": saved_task.start_time,
                "end_time": saved_task.end_time,
                "input_image_url": saved_task.input_image_url,
                "output_json_url": saved_task.output_json_url,
            }


            response = tyre_damage_pb2.DetectDamageResponse(
                process_id=saved_task.process_id,
                start_time=saved_task.start_time.isoformat() if saved_task.start_time else "",
                end_time=saved_task.end_time.isoformat() if saved_task.end_time else "",
                input_image_url=saved_task.input_image_url or "",
                output_json_url=saved_task.output_json_url or ""
            )

            return response

        except Exception as e:
            context.abort(
                grpc.StatusCode.INTERNAL,
                f"DetectDamage failed: {e}"
            )

        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    async def GetStatus(self, request, context):
        task = await get_task_status(request.process_id)

        if not task:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "Process ID not found"
            )

        return tyre_damage_pb2.StatusResponse(
            process_id=task["process_id"],
            start_time=str(task["start_time"]),
            end_time=str(task["end_time"]) if task["end_time"] else "",
            input_image_url=task["input_image_url"] or "",
            output_json_url=task["output_json_url"] or "",
        )


    async def _watch_and_callback(self, process_id: str):

        client = CallbackClient(settings.CALLBACK_URL)

        while True:
            await asyncio.sleep(2)

            task = await get_task_status(process_id)
            print(f"[CALLBACK] Checking status for process_id={process_id}: {task['status'] if task else 'not found'}")
            if not task:
                return

            status = task.get("status")

            if status == StatusEnum.COMPLETED:
                print(f"[CALLBACK] Process {process_id} completed, sending callback...")
                await client.send_with_retry({
                    "process_id": process_id,
                    "status": StatusEnum.COMPLETED,
                    "result_url": task.get("output_json_url"),
                    "error": None,
                })
                return

            if status == StatusEnum.FAILED:
                await client.send_with_retry({
                    "process_id": process_id,
                    "status": StatusEnum.FAILED,
                    "result_url": None,
                    "error": task.get("error"),
                })
                return
