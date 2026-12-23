from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from backend.database import Base, engine, get_db, SessionLocal
from backend.models import Equipment, User
from backend.schemas import EquipmentCreate, EquipmentUpdate, EquipmentOut, Token
from backend.auth import verify_password, hash_password, create_access_token, get_current_user
from backend.ws_manager import manager

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Seed default operator account for easy evaluation
        if not db.query(User).filter(User.username == "operator").first():
            db.add(User(username="operator", hashed_password=hash_password("eyerov123")))
        # Seed sample underwater robotics equipment if empty
        if db.query(Equipment).count() == 0:
            db.add_all([
                Equipment(name="TUNA-01 Underwater ROV", type="ROV", status="Available"),
                Equipment(name="300m Fiber Tether Reel", type="Tether", status="Deployed"),
                Equipment(name="Multibeam Sonar Unit S2", type="Sonar", status="Maintenance"),
                Equipment(name="Spare Thruster Pod T4", type="Thruster", status="Available"),
            ])
        db.commit()
    finally:
        db.close()
    yield

app = FastAPI(title="EyeROV Equipment Tracker", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Auth Endpoint (Bonus) ---
@app.post("/api/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    return {"access_token": create_access_token(user.username), "token_type": "bearer"}

# --- CRUD Endpoints ---
@app.get("/api/equipment", response_model=list[EquipmentOut])
def list_equipment(db: Session = Depends(get_db)):
    return db.query(Equipment).order_by(Equipment.id.asc()).all()

@app.post("/api/equipment", response_model=EquipmentOut, status_code=status.HTTP_201_CREATED)
async def create_equipment(
    payload: EquipmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    item = Equipment(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    data = EquipmentOut.model_validate(item).model_dump(mode="json")
    await manager.broadcast({"event": "created", "item": data})
    return item

@app.patch("/api/equipment/{item_id}", response_model=EquipmentOut)
async def update_equipment(
    item_id: int,
    payload: EquipmentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    item = db.query(Equipment).filter(Equipment.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Equipment not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    data = EquipmentOut.model_validate(item).model_dump(mode="json")
    await manager.broadcast({"event": "updated", "item": data})
    return item

@app.delete("/api/equipment/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_equipment(
    item_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    item = db.query(Equipment).filter(Equipment.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Equipment not found")
    db.delete(item)
    db.commit()
    await manager.broadcast({"event": "deleted", "item_id": item_id})

# --- WebSocket Endpoint ---
@app.websocket("/ws/equipment")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# --- Serve Frontend ---
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
def serve_index():
    return FileResponse("frontend/index.html")