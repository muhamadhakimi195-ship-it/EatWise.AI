# main.py
import base64
import json
from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

import uvicorn
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv
import os
import time
from datetime import datetime, timedelta
import secrets
from typing import Optional

# SQLAlchemy / PostgreSQL
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from database import get_db, engine
from db_models import Base, User, Session as UserSession, Conversation, Message, HealthProfile, FoodLog
#from passlib.context import CryptContext #

# --- ML MODEL IMPORTS ---
import joblib
import numpy as np
import pandas as pd

# --- VLM MODEL IMPORTS ---
from transformers import pipeline as hf_pipeline
import torch
from pathlib import Path
from PIL import Image
import io

# --- FILE UPLOAD ---
from fastapi import UploadFile, File

# --- Rag ---
from rag.rag_service import EatWiseRAG

rag_engine = EatWiseRAG()


#--- hash password ---


# --- CONFIGURATION ---
load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(api_key=API_KEY)

last_request_time = 0
MIN_INTERVAL = 2

app = FastAPI()



# --- CORS SETUP ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")


# --- LOAD ML MODEL ---
MODEL_PATH = os.path.join(os.path.dirname(__file__), "hypertension_model.joblib")
model_data = None


def load_ml_model():
    global model_data
    try:
        if os.path.exists(MODEL_PATH):
            model_data = joblib.load(MODEL_PATH)
            print("✅ ML Model loaded successfully")
            return True
        else:
            print("⚠️ ML Model file not found")
            return False
    except Exception as e:
        print(f"❌ Error loading ML model: {e}")
        return False


load_ml_model()


# --- LOAD FOOD RECOGNITION MODEL ---
food_pipe = None


def load_food_model():
    global food_pipe
    try:
        default_model = Path(__file__).resolve().parent / "vit-myfood-v2-final"
        model_dir = Path(os.getenv("FOOD_MODEL_PATH", str(default_model))).expanduser()
        if not model_dir.is_dir():
            raise FileNotFoundError("Set FOOD_MODEL_PATH to the local trained ViT checkpoint directory.")
        food_pipe = hf_pipeline(
            "image-classification",
            model=str(model_dir),
            device=0 if torch.cuda.is_available() else -1
        )
        print("✅ Food recognition model loaded")
    except Exception as e:
        print(f"❌ Food model error: {e}")


load_food_model()


# --- PYDANTIC MODELS ---
class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None


class ConversationCreate(BaseModel):
    title: str = "New Chat"


class HypertensionPredictionRequest(BaseModel):
    male: float = 0
    age: float = 39
    currentSmoker: float = 0
    cigsPerDay: float = 0
    BPMeds: float = 0
    diabetes: float = 0
    Cholestrol: float = 195
    Systolic_BP: float = 106
    Diastolic_BP: float = 70
    BMI: float = 26.97
    heartRate: float = 80
    glucose: float = 77
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None


# --- HELPER: SERVE HTML FILES ---
def serve_html(filename: str):
    filepath = os.path.join("templates", filename)

    if not os.path.exists(filepath):
        return HTMLResponse(content=f"<h1>404 - {filename} not found</h1>", status_code=404)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    content = content.replace("{{ url_for('static', path='", "/static/")
    content = content.replace("') }}", "")
    content = content.replace("{{ request }}", "")

    return HTMLResponse(content=content)


# --- SESSION MANAGEMENT ---
def create_session(user_id: int, db: Session) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(days=7)

    new_session = UserSession(
        user_id=user_id,
        token=token,
        expires_at=expires_at
    )

    db.add(new_session)
    db.commit()

    return token


def get_current_user(request: Request, db: Session) -> Optional[User]:
    token = request.cookies.get("session_token")

    if not token:
        return None

    session = (
        db.query(UserSession)
        .filter(
            UserSession.token == token,
            UserSession.expires_at > datetime.utcnow()
        )
        .first()
    )

    if not session:
        return None

    user = db.query(User).filter(User.user_id == session.user_id).first()

    return user


def require_auth(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)

    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return user


FOOD_INFO = {
    "nasi_lemak": {
        "calories": 644,
        "description": "Fragrant coconut rice with sambal, anchovies, peanuts and egg.",
        "hypertension_tip": "High in sodium — limit sambal and anchovies portion."
    },
    "roti_canai": {
        "calories": 301,
        "description": "Flaky flatbread served with dhal or curry sauce.",
        "hypertension_tip": "High in saturated fat — enjoy occasionally."
    },
    "laksa": {
        "calories": 589,
        "description": "Spicy noodle soup with coconut milk or tamarind broth.",
        "hypertension_tip": "High in sodium — ask for less salt and smaller portion."
    },
    "satay": {
        "calories": 285,
        "description": "Grilled meat skewers served with peanut sauce.",
        "hypertension_tip": "Grilled is good — limit peanut sauce which is high in sodium."
    },
    "popiah": {
        "calories": 149,
        "description": "Fresh spring roll filled with vegetables and shrimp.",
        "hypertension_tip": "Good low-calorie option — watch the sweet sauce amount."
    },
    "kaya_toast": {
        "calories": 210,
        "description": "Toast spread with kaya coconut jam and butter.",
        "hypertension_tip": "High in sugar — limit to one serving."
    },
    "mixed_rice": {
        "calories": 500,
        "description": "Rice served with a mix of dishes (nasi campur).",
        "hypertension_tip": "Choose more vegetables, less gravy and fried dishes."
    },
    "fried_noodles": {
        "calories": 529,
        "description": "Stir-fried noodles — mee goreng or char kway teow.",
        "hypertension_tip": "High in sodium and oil — opt for less sauce."
    },
    "fried_rice": {
        "calories": 520,
        "description": "Stir-fried rice (nasi goreng).",
        "hypertension_tip": "High in sodium — request less soy sauce when ordering."
    },
    "hamburger": {
        "calories": 480,
        "description": "Western-style beef or chicken burger.",
        "hypertension_tip": "High in sodium and fat — remove extra sauces."
    },
    "fish_and_chips": {
        "calories": 600,
        "description": "Battered fried fish fillet served with chips.",
        "hypertension_tip": "High in fat and sodium — limit frequency."
    },
}

def image_bytes_to_base64(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode("utf-8")


def get_user_health_context(profile):
    if not profile:
        return "No health profile available."

    return f"""
Age: {profile.age}
BMI: {profile.bmi}
Systolic BP: {profile.systolic_bp}
Diastolic BP: {profile.diastolic_bp}
Heart Rate: {profile.heart_rate}
Cholesterol: {profile.cholesterol}
Blood Glucose: {profile.blood_glucose}
"""


def analyze_food_with_vlm(image_bytes: bytes, vit_predictions: list, health_context: str, rag_context: str, mime_type: str = "image/jpeg"):
    base64_image = image_bytes_to_base64(image_bytes)
    food_recognition_result = json.dumps(vit_predictions[:1], indent=2)

    prompt = f"""
You are EatWise.ai, a friendly hypertension dietary assistant.

The user uploaded a food image. Analyse the food and give simple dietary advice for hypertension management.

Internal food recognition result:
{food_recognition_result}

User health profile:
{health_context}

Retrieved nutrition knowledge:
{rag_context}

Important rules:
- Use the retrieved nutrition knowledge when giving advice.
- Do not mention ViT, classifier, model, AI model, confidence score, or technical process.
- Do not say "based on the classifier" or "visual inspection".
- Write naturally like a health assistant talking to a normal user.
- Keep the answer short, clear, and practical.
- Give general dietary guidance only.
- Do not diagnose disease or replace doctor advice.
- Focus on sodium, DASH diet, portion control, and healthier Malaysian food modification.

Return the answer in this format:

Food analysis:
Health concern:
Hypertension-friendly advice:
Personal note based on your profile:
Sources used:
"""


    completion = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
        temperature=0.3,
        max_completion_tokens=400
    )

    return completion.choices[0].message.content


# --- FOOD RECOGNITION ENDPOINT ---
@app.post("/api/predict-food")
async def predict_food(
    file: UploadFile = File(...),
    request: Request = None,
    db: Session = Depends(get_db)
):
    if food_pipe is None:
        raise HTTPException(status_code=503, detail="Food model not loaded")

    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        results = food_pipe(image, top_k=3)

        user = get_current_user(request, db) if request else None

        predictions = []

        for index, r in enumerate(results):
            key = r["label"]
            info = FOOD_INFO.get(key, {})

            calories = info.get("calories", None)
            confidence = round(r["score"] * 100, 1)

            prediction_data = {
                "label": key.replace("_", " ").title(),
                "key": key,
                "score": confidence,
                "calories": calories if calories is not None else "N/A",
                "description": info.get("description", ""),
                "hypertension_tip": info.get("hypertension_tip", "")
            }

            

            predictions.append(prediction_data)

            # Save only top prediction to food_logs
            if index == 0 and user:
                food_log = FoodLog(
                    user_id=user.user_id,
                    food_name=key.replace("_", " ").title(),
                    image_path=file.filename,
                    calories=calories,
                    confidence_score=confidence
                )

                db.add(food_log)
                db.commit()

        # Get user health profile
        profile = None
        health_context = "No health profile available."

        if user:
            profile = (
                db.query(HealthProfile)
                .filter(HealthProfile.user_id == user.user_id)
                .first()
            )
            health_context = get_user_health_context(profile)

        # RAG retrieval for food recognition advice
        top_food = predictions[0]["label"] if predictions else "Unknown food"
        top_food_key = predictions[0]["key"] if predictions else "unknown"
        top_food_description = predictions[0].get("description", "") if predictions else ""
        top_food_tip = predictions[0].get("hypertension_tip", "") if predictions else ""

        food_rag_query = f"""
        The user uploaded a food image.
        The predicted food is {top_food}.
        Food description: {top_food_description}
        Existing hypertension tip: {top_food_tip}

        Retrieve knowledge about:
        - DASH diet suitability
        - sodium and salt reduction
        - Malaysian food modification
        - portion control
        - healthier alternatives for hypertension-friendly eating
        """

        food_retrieved_chunks = rag_engine.retrieve(food_rag_query, top_k=5)
        food_rag_context = rag_engine.build_context(food_retrieved_chunks)



        # VLM analysis
        try:
            vlm_analysis = analyze_food_with_vlm(
                image_bytes=contents,
                vit_predictions=predictions,
                health_context=health_context,
                rag_context=food_rag_context
            )
        except Exception as vlm_error:
            print(f"VLM analysis failed: {vlm_error}")
            vlm_analysis = "VLM analysis unavailable. Food classification result is shown instead."

        return JSONResponse(content={
            "predictions": predictions,
            "vlm_analysis": vlm_analysis
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- PAGE ROUTES ---
@app.get("/", response_class=HTMLResponse)
async def read_root():
    return serve_html("main.html")


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    return serve_html("dashboard.html")


@app.get("/health-profile", response_class=HTMLResponse)
async def health_profile_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    return serve_html("health_profile.html")


@app.get("/recognition", response_class=HTMLResponse)
async def recognition_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    return serve_html("recognition.html")


@app.get("/login", response_class=HTMLResponse)
async def login_page():
    return serve_html("login.html")


@app.get("/signup", response_class=HTMLResponse)
async def signup_page():
    return serve_html("signup.html")


@app.get("/chat", response_class=HTMLResponse)
async def chat_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)

    if not user:
        return RedirectResponse(url="/", status_code=303)

    return serve_html("chat.html")

@app.get("/features", response_class=HTMLResponse)
async def features_page():
    return serve_html("features.html")


@app.get("/faqs", response_class=HTMLResponse)
async def faqs_page():
    return serve_html("faqs.html")


@app.get("/about", response_class=HTMLResponse)
async def about_page():
    return serve_html("about.html")

# --- AUTH ROUTES ---
@app.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == username).first()

    # Your current system uses plain password.
    # This compares with password_hash column for now.
    if not user or user.password_hash != password:
        html = open("templates/login.html", "r", encoding="utf-8").read()
        html = html.replace("{{ url_for('static', path='", "/static/").replace("') }}", "")
        html = html.replace("</form>", '<p style="color: red; text-align: center;">Invalid Credentials</p></form>')
        return HTMLResponse(content=html)

    token = create_session(user.user_id, db)

    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        max_age=7 * 24 * 60 * 60,
        samesite="lax"
    )

    return response


@app.post("/signup")
async def signup(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    if password != confirm_password:
        html = open("templates/signup.html", "r", encoding="utf-8").read()
        html = html.replace("{{ url_for('static', path='", "/static/").replace("') }}", "")
        html = html.replace("</form>", '<p style="color: red; text-align: center;">Passwords do not match</p></form>')
        return HTMLResponse(content=html)

    existing_user = db.query(User).filter(User.username == username).first()

    if existing_user:
        html = open("templates/signup.html", "r", encoding="utf-8").read()
        html = html.replace("{{ url_for('static', path='", "/static/").replace("') }}", "")
        html = html.replace("</form>", '<p style="color: red; text-align: center;">Username already exists</p></form>')
        return HTMLResponse(content=html)

    existing_email = db.query(User).filter(User.email == email).first()

    if existing_email:
        html = open("templates/signup.html", "r", encoding="utf-8").read()
        html = html.replace("{{ url_for('static', path='", "/static/").replace("') }}", "")
        html = html.replace("</form>", '<p style="color: red; text-align: center;">Email already registered</p></form>')
        return HTMLResponse(content=html)

    new_user = User(
        username=username,
        email=email,
        password_hash=password
    )

    db.add(new_user)
    db.commit()

    return RedirectResponse(url="/login", status_code=303)


@app.get("/logout")
async def logout(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("session_token")

    if token:
        session = db.query(UserSession).filter(UserSession.token == token).first()

        if session:
            db.delete(session)
            db.commit()

    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("session_token")

    return response



# --- DASHBOARD / HEALTH PROFILE API ---
def serialize_health_profile(profile: Optional[HealthProfile]):
    if not profile:
        return None
    return {
       "profile_id": profile.profile_id,
        "user_id": profile.user_id,
        "age": profile.age,
        "height_cm": float(profile.height_cm) if profile.height_cm is not None else None,
        "weight_kg": float(profile.weight_kg) if profile.weight_kg is not None else None,
        "bmi": float(profile.bmi) if profile.bmi is not None else None,
        "systolic_bp": profile.systolic_bp,
        "diastolic_bp": profile.diastolic_bp,
        "heart_rate": profile.heart_rate,
        "cholesterol": float(profile.cholesterol) if profile.cholesterol is not None else None,
        "blood_glucose": float(profile.blood_glucose) if profile.blood_glucose is not None else None,
        "risk_score": profile.risk_score,
        "risk_level": profile.risk_level,
        "risk_message": profile.risk_message,
        "model_used": profile.model_used,
        "created_at": profile.created_at.isoformat() if profile.created_at else None,
    }


def estimate_profile_risk(profile: Optional[HealthProfile]):
    if not profile:
        return None
    class PredictionLike:
        pass
    prediction = PredictionLike()
    prediction.Systolic_BP = float(profile.systolic_bp or 0)
    prediction.age = float(profile.age or 0)
    prediction.BMI = float(profile.bmi or 0)
    prediction.Cholestrol = float(profile.cholesterol or 0)
    prediction.currentSmoker = 0
    prediction.diabetes = 0
    prediction.BPMeds = 0
    return calculate_rule_based_risk(prediction)


@app.get("/api/health-profile")
async def get_health_profile(request: Request, db: Session = Depends(get_db)):
    user = require_auth(request, db)
    profile = db.query(HealthProfile).filter(HealthProfile.user_id == user.user_id).first()
    return JSONResponse(content={"health_profile": serialize_health_profile(profile)})


@app.get("/api/dashboard-summary")
async def dashboard_summary(request: Request, db: Session = Depends(get_db)):
    user = require_auth(request, db)
    profile = db.query(HealthProfile).filter(HealthProfile.user_id == user.user_id).first()
    latest_food = (
        db.query(FoodLog)
        .filter(FoodLog.user_id == user.user_id)
        .order_by(desc(FoodLog.detected_at))
        .first()
    )
    conversation_count = db.query(Conversation).filter(Conversation.user_id == user.user_id).count()
    message_count = (
        db.query(Message)
        .join(Conversation, Message.conversation_id == Conversation.conversation_id)
        .filter(Conversation.user_id == user.user_id)
        .count()
    )

    latest_food_data = None
    if latest_food:
        latest_food_data = {
            "food_log_id": latest_food.food_log_id,
            "food_name": latest_food.food_name,
            "image_path": latest_food.image_path,
            "calories": float(latest_food.calories) if latest_food.calories is not None else None,
            "confidence_score": float(latest_food.confidence_score) if latest_food.confidence_score is not None else None,
            "detected_at": latest_food.detected_at.isoformat() if latest_food.detected_at else None,
        }
    saved_risk_score = None
    saved_risk_level = None
    saved_risk_message = None
    saved_model_used = None

    if profile:
        saved_risk_score = profile.risk_score
        saved_risk_level = profile.risk_level
        saved_risk_message = profile.risk_message
        saved_model_used = profile.model_used

    return JSONResponse(content={
        "health_profile": serialize_health_profile(profile),
        "risk_score": saved_risk_score,
        "risk_level": saved_risk_level,
        "risk_message": saved_risk_message,
        "model_used": saved_model_used,
        "latest_food_log": latest_food_data,
        "chat_summary": {
            "conversation_count": conversation_count,
            "message_count": message_count,
        }
    })


# --- HYPERTENSION PREDICTION API ---
@app.post("/api/predict-hypertension")
async def predict_hypertension(
    prediction: HypertensionPredictionRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    if model_data is not None:
        try:
            features = model_data["features"]
            feature_values = [float(getattr(prediction, f)) for f in features]
            input_df = pd.DataFrame([feature_values], columns=features)
            pipeline = model_data["pipeline"]
            probability = float(pipeline.predict_proba(input_df)[0, 1])
            risk_score = round(probability * 100)
            model_used = "ml_model"
        except Exception as e:
            print(f"ML failed: {e}")
            risk_score = calculate_rule_based_risk(prediction)
            model_used = "rule_based_fallback"
    else:
        risk_score = calculate_rule_based_risk(prediction)
        model_used = "rule_based"

    risk_level = "Low" if risk_score < 40 else "Medium" if risk_score < 70 else "High"
    risk_message = get_health_advice(risk_score)

    # Save health profile if user is logged in
    user = get_current_user(request, db)

    if user:
        existing_profile = (
            db.query(HealthProfile)
            .filter(HealthProfile.user_id == user.user_id)
            .first()
        )

        if existing_profile:
            existing_profile.age = int(prediction.age)
            existing_profile.height_cm = prediction.height_cm
            existing_profile.weight_kg = prediction.weight_kg
            existing_profile.bmi = prediction.BMI
            existing_profile.systolic_bp = int(prediction.Systolic_BP)
            existing_profile.diastolic_bp = int(prediction.Diastolic_BP)
            existing_profile.heart_rate = int(prediction.heartRate)
            existing_profile.cholesterol = prediction.Cholestrol
            existing_profile.blood_glucose = prediction.glucose
            existing_profile.risk_score = risk_score
            existing_profile.risk_level = risk_level
            existing_profile.risk_message = risk_message
            existing_profile.model_used = model_used
        else:
            new_profile = HealthProfile(
                user_id=user.user_id,
                age=int(prediction.age),
                height_cm=prediction.height_cm,
                weight_kg=prediction.weight_kg,
                bmi=prediction.BMI,
                systolic_bp=int(prediction.Systolic_BP),
                diastolic_bp=int(prediction.Diastolic_BP),
                heart_rate=int(prediction.heartRate),
                cholesterol=prediction.Cholestrol,
                blood_glucose=prediction.glucose,
                risk_score=risk_score,
                risk_level=risk_level,
                risk_message=risk_message,
                model_used=model_used
            )

            db.add(new_profile)

        db.commit()

    return {
        "status": "success",
        "risk_score": risk_score,
        "risk_level": risk_level,
        "probability": round(risk_score / 100.0, 4),
        "message": risk_message,
        "model_used": model_used
    }

@app.post("/api/health-profile")
async def save_health_profile(
    request: Request,
    prediction: HypertensionPredictionRequest,
    db: Session = Depends(get_db)
):
    return await predict_hypertension(prediction, request, db)

@app.get("/api/ml-model-status")
async def ml_model_status():
    return {
        "model_loaded": model_data is not None,
        "model_exists": os.path.exists(MODEL_PATH)
    }


def calculate_rule_based_risk(prediction):
    score = 0

    if prediction.Systolic_BP < 120:
        score += 5
    elif prediction.Systolic_BP < 140:
        score += 15
    elif prediction.Systolic_BP < 160:
        score += 25
    else:
        score += 40

    if prediction.age < 40:
        score += 5
    elif prediction.age < 50:
        score += 10
    elif prediction.age < 60:
        score += 15
    else:
        score += 20

    if prediction.BMI < 25:
        score += 3
    elif prediction.BMI < 30:
        score += 8
    else:
        score += 15

    if prediction.Cholestrol < 200:
        score += 2
    elif prediction.Cholestrol < 240:
        score += 5
    else:
        score += 10

    if prediction.currentSmoker > 0:
        score += 5

    if prediction.diabetes > 0:
        score += 7

    if prediction.BPMeds > 0:
        score += 3

    return min(score, 100)


def get_health_advice(risk_score):
    if risk_score < 40:
        return "Your hypertension risk is low."
    elif risk_score < 70:
        return "Moderate risk detected. Consider reducing sodium intake."
    else:
        return "High risk detected! Please consult a healthcare provider."


# --- CONVERSATION ROUTES ---
@app.post("/api/conversations")
async def create_conversation(
    request: Request,
    conv: ConversationCreate,
    db: Session = Depends(get_db)
):
    user = require_auth(request, db)

    conversation = Conversation(
        user_id=user.user_id,
        title=conv.title,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return JSONResponse(content={
        "id": conversation.conversation_id,
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat()
    })


@app.get("/api/conversations")
async def get_conversations(
    request: Request,
    db: Session = Depends(get_db)
):
    user = require_auth(request, db)

    conversations = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.user_id)
        .order_by(desc(Conversation.updated_at))
        .all()
    )

    data = []

    for conv in conversations:
        data.append({
            "id": conv.conversation_id,
            "_id": conv.conversation_id,
            "conversation_id": conv.conversation_id,
            "user_id": conv.user_id,
            "title": conv.title,
            "created_at": conv.created_at.isoformat() if conv.created_at else None,
            "updated_at": conv.updated_at.isoformat() if conv.updated_at else None
        })

    return JSONResponse(content={"conversations": data})


@app.get("/api/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    request: Request,
    conversation_id: int,
    db: Session = Depends(get_db)
):
    user = require_auth(request, db)

    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.conversation_id == conversation_id,
            Conversation.user_id == user.user_id
        )
        .first()
    )

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(asc(Message.created_at))
        .all()
    )

    data = []

    for msg in messages:
        data.append({
            "id": msg.message_id,
            "_id": msg.message_id,
            "message_id": msg.message_id,
            "conversation_id": msg.conversation_id,
            "role": msg.role,
            "content": msg.content,
            "created_at": msg.created_at.isoformat() if msg.created_at else None
        })

    return JSONResponse(content={"messages": data})


@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(
    request: Request,
    conversation_id: int,
    db: Session = Depends(get_db)
):
    user = require_auth(request, db)

    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.conversation_id == conversation_id,
            Conversation.user_id == user.user_id
        )
        .first()
    )

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    db.delete(conversation)
    db.commit()

    return JSONResponse(content={"success": True})


# --- CHAT ROUTE ---
@app.post("/api/chat")
async def chat_endpoint(
    request: Request,
    chat_request: ChatRequest,
    db: Session = Depends(get_db)
):
    global last_request_time

    user = require_auth(request, db)

    user_message = chat_request.message
    conversation_id = chat_request.conversation_id

    if not conversation_id:
        title = user_message[:50] + ("..." if len(user_message) > 50 else "")

        conversation = Conversation(
            user_id=user.user_id,
            title=title,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        conversation_id = conversation.conversation_id

    else:
        conversation = (
            db.query(Conversation)
            .filter(
                Conversation.conversation_id == conversation_id,
                Conversation.user_id == user.user_id
            )
            .first()
        )

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        conversation.updated_at = datetime.utcnow()
        db.commit()

    user_msg = Message(
        conversation_id=conversation_id,
        role="user",
        content=user_message,
        created_at=datetime.utcnow()
    )

    db.add(user_msg)
    db.commit()

    elapsed = time.time() - last_request_time

    if elapsed < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - elapsed)

    last_request_time = time.time()

    history = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(desc(Message.created_at))
        .limit(10)
        .all()
    )

    history.reverse()

    user_question= user_message

    retrieved_chunks = rag_engine.retrieve(user_question, top_k=5)
    rag_context = rag_engine.build_context(retrieved_chunks)

    system_prompt = f"""
    You are EatWise.AI, a nutrition assistant for Malaysian foods and hypertension-friendly eating.
    Focus on nutrition, calories, sodium awareness, and healthy alternatives.

    Use ONLY the retrieved knowledge context below to answer the user.
    Do not diagnose disease.
    Do not change medication advice.
    If the question is medical or urgent, advise the user to consult a doctor.

    Retrieved knowledge:
    {rag_context}

    User question:
    {user_question}

    Answer in a helpful, simple, Malaysian-friendly way.
    If relevant, mention that the advice is general lifestyle guidance.
    """

    api_messages = [
        {"role": "system", "content": system_prompt}
    ]

    for msg in history:
        api_messages.append({
            "role": msg.role,
            "content": msg.content
        })

    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=api_messages,
            temperature=0.3
        )

        bot_reply = completion.choices[0].message.content

        bot_msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=bot_reply,
            created_at=datetime.utcnow()
        )

        db.add(bot_msg)
        db.commit()

        return JSONResponse(content={
            "reply": bot_reply,
            "conversation_id": conversation_id
        })

    except Exception as e:
        print(f"Error calling API: {e}")
        return JSONResponse(content={
            "reply": "Sorry, server error. Please try again later.",
            "conversation_id": conversation_id
        })


if __name__ == "__main__":
    import uvicorn
    import os

    port = int(os.environ.get("PORT", 8000))
    print(f"🚀 EatWise.AI starting at http://0.0.0.0:{port}")
    uvicorn.run("main:app", host="0.0.0.0", port=port)