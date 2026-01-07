from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from ultralytics import YOLO
import io
import time

app = FastAPI(title="Skin Cancer Classification API")

# ---- GLOBAL STATE ----
model = None
model_loaded = False
model_load_time = None

# ---- CORS ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://skincancer-classification.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- ROOT ----
@app.get("/")
def root():
    return {
        "status": "running",
        "model_loaded": model_loaded
    }

# ---- HEALTH CHECK ----
@app.get("/health")
def health():
    return {
        "api": "ok",
        "model_loaded": model_loaded,
        "model_load_time_sec": model_load_time
    }

# ---- STARTUP ----
@app.on_event("startup")
def load_model():
    global model, model_loaded, model_load_time
    start = time.time()
    try:
        model = YOLO("best.pt")
        model_loaded = True
        model_load_time = round(time.time() - start, 2)
        print(f"✅ Model loaded in {model_load_time}s")
    except Exception as e:
        print("❌ Model failed to load:", e)
        model_loaded = False

# ---- PREDICT ----
@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if not model_loaded:
        raise HTTPException(
            status_code=503,
            detail="Model is still loading. Please try again later."
        )

    try:
        image_bytes = await file.read()
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

        start = time.time()
        results = model(image)
        inference_time = round(time.time() - start, 3)

        probs = results[0].probs
        class_id = int(probs.top1)
        confidence = float(probs.top1conf)

        return {
            "prediction": results[0].names[class_id],
            "confidence": round(confidence, 3),
            "inference_time_sec": inference_time
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Inference failed: {str(e)}"
        )