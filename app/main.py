from fastapi import FastAPI
import warnings

from app.core.bootstrap import bootstrap_app
from app.transport.rest.tyre_route import router as tyre_router

warnings.filterwarnings("ignore")

app = FastAPI(title="Tyre Damage Detection")

# Startup
@app.on_event("startup")
async def on_startup():
    await bootstrap_app()
    print("Startup completed: model loaded and DB initialized")

# Routers
app.include_router(tyre_router, prefix="/api", tags=["Tyre Damage"])

# Health
@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=5000, reload=True)
