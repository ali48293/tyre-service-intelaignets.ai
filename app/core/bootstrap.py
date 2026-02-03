from app.core.model_registry import set_model_components
from app.core.helpers import load_midas_model
from app.infra.db import init_db

async def bootstrap_app():
    midas, transform, device = load_midas_model("DPT_Large")

    set_model_components({
        "midas": midas,
        "transform": transform,
        "device": device
    })

    await init_db()
    print("Model & DB initialized")
