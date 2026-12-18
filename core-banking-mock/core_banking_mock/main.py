from fastapi import FastAPI

app = FastAPI(title="Core banking mock")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
