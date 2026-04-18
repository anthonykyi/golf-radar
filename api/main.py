from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
import time

from sensor.database import init_db, get_shots, get_shot, delete_shot, get_stats, save_shot
from sensor.radar import KLD7
from sensor.detector import ShotDetector

radar_running = False
latest_frame = None


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(title="Golf Radar API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


async def radar_loop(speed_threshold):
    global radar_running, latest_frame
    radar_running = True
    detector = ShotDetector(speed_threshold_kmh=speed_threshold)

    try:
        with KLD7() as radar:
            while radar_running:
                target = await asyncio.to_thread(radar.request_frame)
                latest_frame = target

                shot = detector.update(target)
                if shot:
                    shot_id = save_shot(shot)
                    print(f"Shot saved! id={shot_id} peak={shot['peak_speed_kmh']} km/h")

                await asyncio.sleep(0.05)
    except Exception as e:
        print(f"Radar error: {e}")
    finally:
        radar_running = False

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")

@app.post("/radar/start")
async def start_radar(threshold: float = 30.0):
    global radar_running
    if radar_running:
        return {"status": "already running"}
    asyncio.create_task(radar_loop(threshold))
    return {"status": "started", "speed_threshold_kmh": threshold}


@app.post("/radar/stop")
async def stop_radar():
    global radar_running
    radar_running = False
    return {"status": "stopped"}


@app.get("/radar/live")
def live_frame():
    return {"frame": latest_frame, "timestamp": time.time()}


@app.get("/shots")
def list_shots(limit: int = 50, offset: int = 0):
    return {"shots": get_shots(limit=limit, offset=offset)}


@app.get("/shots/stats")
def shot_stats():
    return get_stats()


@app.get("/shots/{shot_id}")
def get_single_shot(shot_id: int):
    shot = get_shot(shot_id)
    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")
    return shot


@app.delete("/shots/{shot_id}")
def remove_shot(shot_id: int):
    if not delete_shot(shot_id):
        raise HTTPException(status_code=404, detail="Shot not found")
    return {"status": "deleted"}
