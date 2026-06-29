from sqlalchemy import Column, Integer, String, Text, DateTime, Numeric, ForeignKey
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)

    
    password_hash = Column(Text, nullable=False)

    created_at = Column(DateTime, server_default=func.now())


class Session(Base):
    __tablename__ = "sessions"

    session_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    token = Column(Text, unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class Conversation(Base):
    __tablename__ = "conversations"

    conversation_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now())


class Message(Base):
    __tablename__ = "messages"

    message_id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.conversation_id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class HealthProfile(Base):
    __tablename__ = "health_profiles"

    profile_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)

    age = Column(Integer)
    height_cm = Column(Numeric(5, 2))
    weight_kg = Column(Numeric(5, 2))
    bmi = Column(Numeric(5, 2))

    systolic_bp = Column(Integer)
    diastolic_bp = Column(Integer)
    heart_rate = Column(Integer)

    cholesterol = Column(Numeric(6, 2))
    blood_glucose = Column(Numeric(6, 2))

    risk_score = Column(Integer)
    risk_level = Column(String(20))
    risk_message = Column(Text)
    model_used = Column(String(50))

    created_at = Column(DateTime, server_default=func.now())


class FoodLog(Base):
    __tablename__ = "food_logs"

    food_log_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=True)

    food_name = Column(String(100))
    image_path = Column(Text)

    calories = Column(Numeric(8, 2))
    protein = Column(Numeric(8, 2))
    carbohydrates = Column(Numeric(8, 2))
    fat = Column(Numeric(8, 2))

    confidence_score = Column(Numeric(5, 2))

    detected_at = Column(DateTime, server_default=func.now())