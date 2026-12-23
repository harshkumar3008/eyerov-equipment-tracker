from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime
from backend.database import Base

class Equipment(Base):
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    type = Column(String(50), nullable=False)       # e.g., ROV, Tether, Sonar, Thruster, Battery
    status = Column(String(30), nullable=False)     # e.g., Available, Deployed, Maintenance, Faulty
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)