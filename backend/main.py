from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import numpy as np
import io
import os
import sys
import uuid
import tempfile
from datetime import datetime
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from auth import create_user, login_user, verify_token
from database import users_collection, diagnoses_collection

app = FastAPI(
    title="Helix API",
    description="AI powered medical diagnosis API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
security = HTTPBearer(auto_error=False)

# Load models
def load_model(path, num_classes):
    model = models.efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(
        model.classifier[1].in_features,
        num_classes
    )
    checkpoint = torch.load(path, map_location=device)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()
    model = model.to(device)
    classes = checkpoint['classes']
    return model, classes

print("Loading Helix AI models...")
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
skin_model, skin_classes = load_model(f'{BASE_DIR}/models/skin_model.pth', 2)
eye_model,  eye_classes  = load_model(f'{BASE_DIR}/models/eye_model.pth',  2)
xray_model, xray_classes = load_model(f'{BASE_DIR}/models/xray_model.pth', 2)
print("All models loaded!")
print(f"Skin : {skin_classes}")
print(f"Eye  : {eye_classes}")
print(f"Xray : {xray_classes}")

# Transform
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

def predict(model, classes, image_bytes):
    img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    img_tensor = transform(img).unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(img_tensor)
        probs = torch.softmax(outputs, dim=1)
        confidence, predicted = probs.max(1)

    return {
        "diagnosis": classes[predicted.item()],
        "confidence": round(confidence.item() * 100, 2),
        "all_probabilities": {
            cls: round(probs[0][i].item() * 100, 2)
            for i, cls in enumerate(classes)
        }
    }

# Auth models
class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str

class LoginRequest(BaseModel):
    email: str
    password: str

# Routes
@app.get("/")
def home():
    return {
        "message": "Welcome to Helix API!",
        "version": "1.0.0",
        "tagline": "Your health, decoded"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "models_loaded": True,
        "device": str(device)
    }

@app.post("/auth/register")
async def register(req: RegisterRequest):
    token, error = create_user(req.email, req.password, req.name)
    if error:
        raise HTTPException(status_code=400, detail=error)
    return {"success": True, "token": token}

@app.post("/auth/login")
async def login(req: LoginRequest):
    token, error = login_user(req.email, req.password)
    if error:
        raise HTTPException(status_code=401, detail=error)
    return {"success": True, "token": token}

@app.get("/auth/me")
async def get_me(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = verify_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    return {
        "success": True,
        "name": payload["name"],
        "email": payload["email"]
    }

@app.post("/diagnose/skin")
async def diagnose_skin(file: UploadFile = File(...)):
    image_bytes = await file.read()
    result = predict(skin_model, skin_classes, image_bytes)
    return {"condition_type": "skin", "filename": file.filename, **result}

@app.post("/diagnose/eye")
async def diagnose_eye(file: UploadFile = File(...)):
    image_bytes = await file.read()
    result = predict(eye_model, eye_classes, image_bytes)
    return {"condition_type": "eye", "filename": file.filename, **result}

@app.post("/diagnose/xray")
async def diagnose_xray(file: UploadFile = File(...)):
    image_bytes = await file.read()
    result = predict(xray_model, xray_classes, image_bytes)
    return {"condition_type": "xray", "filename": file.filename, **result}

@app.post("/diagnose/full-report")
async def full_report(
    file: UploadFile = File(...),
    patient_name: str = "Patient",
    condition_type: str = "skin"
):
    temp_dir = tempfile.mkdtemp()
    img_path = os.path.join(temp_dir, file.filename)

    with open(img_path, "wb") as f:
        f.write(await file.read())

    image_bytes = open(img_path, "rb").read()

    if condition_type == "skin":
        result = predict(skin_model, skin_classes, image_bytes)
    elif condition_type == "eye":
        result = predict(eye_model, eye_classes, image_bytes)
    else:
        result = predict(xray_model, xray_classes, image_bytes)

    report_path = os.path.join(temp_dir, f"helix_report_{uuid.uuid4()}.pdf")

    from report_generator import generate_report
    generate_report(
        patient_name=patient_name,
        condition_type=condition_type,
        diagnosis=result['diagnosis'],
        confidence=result['confidence'],
        image_path=img_path,
        heatmap_path=img_path,
        output_path=report_path
    )

    return FileResponse(
        report_path,
        media_type="application/pdf",
        filename=f"helix_report_{patient_name}.pdf"
    )