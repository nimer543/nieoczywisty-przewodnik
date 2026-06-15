

import os
import uuid
import shutil
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile, Form
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import models
import schemas
import auth
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

from sqlalchemy import inspect, text
inspector = inspect(engine)
if "auctions" in inspector.get_table_names():
    columns = [col["name"] for col in inspector.get_columns("auctions")]
    if "address" not in columns:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE auctions ADD COLUMN address VARCHAR;"))
            conn.commit()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title="Hidden Gems Auction - Nieoczywisty Przewodnik i Aukcje",
    description="System aukcyjny dla nieoczywistych miejsc i doświadczeń turystycznych (REST API)",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def seed_data():
    db = next(get_db())
    try:
        admin_exists = db.query(models.User).filter(models.User.role == "admin").first()
        if not admin_exists:
            team_admins = [
                ("artem", "artem@gem.com", "artem123"),
                ("nikita", "nikita@gem.com", "nikita123"),
                ("illia", "illia@gem.com", "illia123"),
                ("admin", "admin@gem.com", "password")
            ]
            for username, email, password in team_admins:
                db_user = models.User(
                    username=username,
                    email=email,
                    hashed_password=auth.get_password_hash(password),
                    role="admin"
                )
                db.add(db_user)
            
            mock_users = [
                ("user", "user@gem.com", "password"),
                ("tourist", "tourist@gem.com", "tourist123"),
                ("jan_kowalski", "jan@kowalski.pl", "jan123")
            ]
            for username, email, password in mock_users:
                db_user = models.User(
                    username=username,
                    email=email,
                    hashed_password=auth.get_password_hash(password),
                    role="user"
                )
                db.add(db_user)
            db.commit()
            print("Successfully seeded database with admin and user accounts.")

        auctions_count = db.query(models.Auction).count()
        if auctions_count < 5:
            db.query(models.Auction).delete()
            db.commit()

            jan = db.query(models.User).filter(models.User.username == "jan_kowalski").first()
            if jan:
                now = datetime.utcnow()
                mock_auctions = [
                    models.Auction(
                        title="Tajemniczy Ogrod w Wilanowie",
                        description="Ukryty zakatek ogrodowy z dala od glownych tras turystycznych. Idealne ciche miejsce na odpoczynek.",
                        category="Spokój",
                        starting_price=15.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=7),
                        owner_id=jan.id,
                        latitude=52.1645,
                        longitude=21.0890,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Lokalna Pierogarnia na Pradze",
                        description="Mala, rodzinna knajpka serwujaca tradycyjne pierogi robione według stuletniej receptury.",
                        category="Lokalna kuchnia",
                        starting_price=30.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=5),
                        owner_id=jan.id,
                        latitude=52.2510,
                        longitude=21.0420,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Ukryty Dziedziniec na Kazimierzu",
                        description="Niezwykle klimatyczne podworko kamienicy artystycznej, gdzie czas sie zatrzymal. Swietna lokalna herbata.",
                        category="Lokalna kuchnia",
                        starting_price=20.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=8),
                        owner_id=jan.id,
                        latitude=50.0520,
                        longitude=19.9455,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Taras Bastionu Sakwowego",
                        description="Zapomniane, odrestaurowane tarasy widokowe z piekna kolumnada i widokiem na fosę miejską we Wrocławiu.",
                        category="Historia i Zabytki",
                        starting_price=25.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=6),
                        owner_id=jan.id,
                        latitude=51.1052,
                        longitude=17.0392,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Plaza Wyspy Sobieszewskiej",
                        description="Dzika plaża z dala od turystycznego zgiełku Gdańska, gdzie można znaleźć bursztyny.",
                        category="Spokój",
                        starting_price=40.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=9),
                        owner_id=jan.id,
                        latitude=54.3780,
                        longitude=18.8250,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Szlaki Fortów Twierdzy Poznań",
                        description="Podziemna trasa eksploracyjna w dawnym pruskim forcie artyleryjskim. Prawdziwa przygoda.",
                        category="Przygoda",
                        starting_price=50.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=12),
                        owner_id=jan.id,
                        latitude=52.4220,
                        longitude=16.9610,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Lustrzany Pasaz Rozy w Lodzi",
                        description="Niesamowite podwórko kamienicy wyłożone tysiącami kawałków luster, tworzące magiczną mozaikę.",
                        category="Historia i Zabytki",
                        starting_price=10.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=4),
                        owner_id=jan.id,
                        latitude=51.7720,
                        longitude=19.4530,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Park Tempelhof w Berlinie",
                        description="Dawne, ogromne lotnisko zamienione w park miejski. Idealne na zachód słońca.",
                        category="Spokój",
                        starting_price=15.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=5),
                        owner_id=jan.id,
                        latitude=52.4730,
                        longitude=13.4000,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Villa de L'Ermitage w Paryzu",
                        description="Zielona, artystyczna, cicha uliczka w Paryżu z dala od zgiełku głównych atrakcji.",
                        category="Spokój",
                        starting_price=35.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=7),
                        owner_id=jan.id,
                        latitude=48.8685,
                        longitude=2.3950,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Ogród Pomaranczowy na Awentynie",
                        description="Romantyczny ogród w Rzymie z widokiem na kopułę św. Piotra przez słynną dziurkę od klucza.",
                        category="Historia i Zabytki",
                        starting_price=20.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=10),
                        owner_id=jan.id,
                        latitude=41.8845,
                        longitude=12.4785,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Ruiny St Dunstan w Londynie",
                        description="Malownicze ruiny kościoła zniszczonego w czasie wojny, zaadaptowane na publiczny ogród.",
                        category="Spokój",
                        starting_price=30.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=6),
                        owner_id=jan.id,
                        latitude=51.5098,
                        longitude=-0.0825,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Tradycyjne Tapas w La Latina",
                        description="Niewielka, autentyczna hiszpańska piwniczka z lokalnymi tapas i muzyką na żywo.",
                        category="Lokalna kuchnia",
                        starting_price=18.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=8),
                        owner_id=jan.id,
                        latitude=40.4110,
                        longitude=-3.7090,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Ogrody Wallensteina w Pradze",
                        description="Spokojny barokowy ogród z pięknymi rzeźbami i swobodnie spacerującymi pawiami.",
                        category="Spokój",
                        starting_price=12.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=7),
                        owner_id=jan.id,
                        latitude=50.0900,
                        longitude=14.4300,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    ),
                    models.Auction(
                        title="Kameralny Pawilon Kawiarniany",
                        description="Klasyczny, mało znany wiedeński lokal serwujący oryginalny tort Sachera w spokojnej okolicy.",
                        category="Lokalna kuchnia",
                        starting_price=22.00,
                        start_date=now - timedelta(days=1),
                        end_date=now + timedelta(days=9),
                        owner_id=jan.id,
                        latitude=48.2150,
                        longitude=16.3550,
                        crowd_status="Normalnie",
                        verification_status="approved",
                        last_updated=now
                    )
                ]
                db.add_all(mock_auctions)
                db.commit()
                print("Successfully seeded all mock auctions.")
    except Exception as e:
        print(f"Error seeding data: {e}")
    finally:
        db.close()


# Zamiana znaków specjalnych HTML żeby zapobiec XSS
def sanitize_html(text: str) -> str:
    if not text:
        return text
    return text.replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#x27;")


BLACKLISTED_BRANDS = ["mcdonald", "kfc", "starbucks", "burger king", "subway", "zara", "h&m"]

def check_blacklist(title: str, description: str):
    combined = (title + " " + description).lower()
    for brand in BLACKLISTED_BRANDS:
        if brand in combined:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Zgłoszenie odrzucone: Wykryto komercyjną markę ({brand}). Dozwolone są wyłącznie unikalne lokalne miejsca!"
            )



@app.post("/token", response_model=schemas.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Niepoprawny login lub hasło",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_username = db.query(models.User).filter(models.User.username == user.username).first()
    if existing_username:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nazwa użytkownika jest już zajęta")
    
    existing_email = db.query(models.User).filter(models.User.email == user.email).first()
    if existing_email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Adres email jest już zarejestrowany")

    # bcrypt obsługuje max 72 bajty
    pw_bytes = user.password.encode('utf-8')
    if len(pw_bytes) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Hasło jest zbyt długie (maksimum 72 bajty)."
        )
    truncated_pw = pw_bytes[:72].decode('utf-8', 'ignore')
    hashed_password = auth.get_password_hash(truncated_pw)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        role="user"
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user



@app.post("/users", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    return register_user(user, db)


@app.get("/users", response_model=List[schemas.UserResponse])
def get_users(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    users = db.query(models.User).all()
    return users


@app.get("/users/{id}", response_model=schemas.UserResponse)
def get_user_by_id(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    user = db.query(models.User).filter(models.User.id == id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Użytkownik nie istnieje")
    return user


@app.put("/users/{id}", response_model=schemas.UserResponse)
def update_user(id: int, user_update: schemas.UserUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    if current_user.id != id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Brak uprawnień do edycji tego konta")

    db_user = db.query(models.User).filter(models.User.id == id).first()
    if not db_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Użytkownik nie istnieje")

    if user_update.username:
        dup = db.query(models.User).filter(models.User.username == user_update.username, models.User.id != id).first()
        if dup:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nazwa użytkownika jest już zajęta")
        db_user.username = user_update.username

    if user_update.email:
        dup = db.query(models.User).filter(models.User.email == user_update.email, models.User.id != id).first()
        if dup:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Adres email jest już zajęty")
        db_user.email = user_update.email

    if user_update.password:
        # bcrypt obsługuje max 72 bajty
        pw_bytes = user_update.password.encode('utf-8')
        if len(pw_bytes) > 72:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Hasło jest zbyt długie (maksimum 72 bajty)."
            )
        truncated_pw = pw_bytes[:72].decode('utf-8', 'ignore')
        db_user.hashed_password = auth.get_password_hash(truncated_pw)

    if user_update.role and current_user.role == "admin":
        db_user.role = user_update.role

    db.commit()
    db.refresh(db_user)
    return db_user


@app.delete("/users/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    if current_user.id != id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Brak uprawnień do usunięcia tego konta")

    db_user = db.query(models.User).filter(models.User.id == id).first()
    if not db_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Użytkownik nie istnieje")

    db.delete(db_user)
    db.commit()
    return



@app.post("/auctions", response_model=schemas.AuctionResponse, status_code=status.HTTP_201_CREATED)
def create_auction(
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    starting_price: float = Form(...),
    start_date: Optional[str] = Form(None),
    end_date: Optional[str] = Form(None),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    title = sanitize_html(title)
    description = sanitize_html(description)
    category = sanitize_html(category)
    if address:
        address = sanitize_html(address)

    check_blacklist(title, description)

    parsed_start_date = datetime.utcnow()
    parsed_end_date = datetime.utcnow() + timedelta(days=365*99)

    if start_date and start_date.strip():
        try:
            parsed_start_date = datetime.fromisoformat(start_date.replace("Z", ""))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Niepoprawny format daty rozpoczęcia")

    if end_date and end_date.strip():
        try:
            parsed_end_date = datetime.fromisoformat(end_date.replace("Z", ""))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Niepoprawny format daty zakończenia")

    if start_date and end_date and start_date.strip() and end_date.strip():
        if parsed_end_date <= parsed_start_date:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Data zakończenia musi być po dacie rozpoczęcia")

    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Proszę dodać zdjęcie miejsca. Zdjęcie jest wymagane."
        )

    filename = None
    if file:
        if file.content_type not in ["image/jpeg", "image/png"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Dozwolone są wyłącznie zdjęcia w formacie JPG lub PNG"
            )
        
        contents = file.file.read()
        file_size = len(contents)
        file.file.seek(0)
        
        if file_size > 2 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Rozmiar pliku nie może przekraczać 2MB"
            )

        file_ext = os.path.splitext(file.filename)[1]
        filename = f"{uuid.uuid4()}{file_ext}"
        filepath = os.path.join(UPLOAD_DIR, filename)
        with open(filepath, "wb") as buffer:
            buffer.write(contents)

    verification_status = "approved" if current_user.role == "admin" else "pending"

    db_auction = models.Auction(
        title=title,
        description=description,
        category=category,
        starting_price=starting_price,
        start_date=parsed_start_date,
        end_date=parsed_end_date,
        owner_id=current_user.id,
        latitude=latitude,
        longitude=longitude,
        address=address,
        image_filename=filename,
        crowd_status="Normalnie",
        verification_status=verification_status,
        last_updated=datetime.utcnow()
    )

    db.add(db_auction)
    db.commit()
    db.refresh(db_auction)
    return db_auction


@app.get("/auctions", response_model=List[schemas.AuctionResponse])
def list_auctions(
    category: Optional[str] = None,
    status_filter: Optional[str] = None,
    owner_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[models.User] = Depends(auth.get_current_user_optional)
):
    query = db.query(models.Auction)

    if owner_filter == "mine":
        if not current_user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Musisz być zalogowany, aby zobaczyć swoje zgłoszenia")
        query = query.filter(models.Auction.owner_id == current_user.id)
    else:
        query = query.filter(models.Auction.verification_status == "approved")


    if category:
        query = query.filter(models.Auction.category == category)

    now = datetime.utcnow()
    if status_filter == "active":
        query = query.filter(models.Auction.end_date > now)
    elif status_filter == "ended":
        query = query.filter(models.Auction.end_date <= now)

    auctions = query.all()

    response_list = []
    for a in auctions:
        highest_bid = db.query(models.Bid).filter(models.Bid.auction_id == a.id).order_by(models.Bid.amount.desc()).first()
        a_highest_amount = highest_bid.amount if highest_bid else None
        owner_username = a.owner.username if a.owner else "Nieznany"

        bids_mapped = []
        for b in a.bids:
            bids_mapped.append(schemas.BidResponse(
                id=b.id,
                auction_id=b.auction_id,
                bidder_id=b.bidder_id,
                amount=b.amount,
                timestamp=b.timestamp,
                bidder_username=b.bidder.username if b.bidder else "Nieznany"
            ))

        response_list.append(schemas.AuctionResponse(
            id=a.id,
            title=a.title,
            description=a.description,
            category=a.category,
            starting_price=a.starting_price,
            start_date=a.start_date,
            end_date=a.end_date,
            owner_id=a.owner_id,
            latitude=a.latitude,
            longitude=a.longitude,
            image_filename=a.image_filename,
            crowd_status=a.crowd_status,
            verification_status=a.verification_status,
            last_updated=a.last_updated,
            highest_bid=a_highest_amount,
            bids=bids_mapped,
            owner_username=owner_username
        ))

    return response_list


@app.get("/auctions/{id}", response_model=schemas.AuctionResponse)
def get_auction(id: int, db: Session = Depends(get_db), current_user: Optional[models.User] = Depends(auth.get_current_user_optional)):
    a = db.query(models.Auction).filter(models.Auction.id == id).first()
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Miejsce nie istnieje")

    if a.verification_status != "approved":
        if not current_user or (current_user.id != a.owner_id and current_user.role != "admin"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Brak dostępu do niezatwierdzonego elementu")

    highest_bid = db.query(models.Bid).filter(models.Bid.auction_id == a.id).order_by(models.Bid.amount.desc()).first()
    highest_amount = highest_bid.amount if highest_bid else None
    owner_username = a.owner.username if a.owner else "Nieznany"

    bids_mapped = []
    sorted_bids = sorted(a.bids, key=lambda x: x.amount, reverse=True)
    for b in sorted_bids:
        bids_mapped.append(schemas.BidResponse(
            id=b.id,
            auction_id=b.auction_id,
            bidder_id=b.bidder_id,
            amount=b.amount,
            timestamp=b.timestamp,
            bidder_username=b.bidder.username if b.bidder else "Nieznany"
        ))

    return schemas.AuctionResponse(
        id=a.id,
        title=a.title,
        description=a.description,
        category=a.category,
        starting_price=a.starting_price,
        start_date=a.start_date,
        end_date=a.end_date,
        owner_id=a.owner_id,
        latitude=a.latitude,
        longitude=a.longitude,
        image_filename=a.image_filename,
        crowd_status=a.crowd_status,
        verification_status=a.verification_status,
        last_updated=a.last_updated,
        highest_bid=highest_amount,
        bids=bids_mapped,
        owner_username=owner_username
    )


@app.put("/auctions/{id}", response_model=schemas.AuctionResponse)
def update_auction(id: int, auction_update: schemas.AuctionUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    a = db.query(models.Auction).filter(models.Auction.id == id).first()
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Miejsce nie istnieje")

    if a.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Brak uprawnień do edycji tego miejsca")

    t = auction_update.title or a.title
    d = auction_update.description or a.description
    if auction_update.title or auction_update.description:
        check_blacklist(t, d)

    if auction_update.title:
        a.title = sanitize_html(auction_update.title)
    if auction_update.description:
        a.description = sanitize_html(auction_update.description)
    if auction_update.category:
        a.category = sanitize_html(auction_update.category)
    if auction_update.starting_price is not None:
        a.starting_price = auction_update.starting_price
    if auction_update.start_date:
        a.start_date = auction_update.start_date
    if auction_update.end_date:
        a.end_date = auction_update.end_date
    if auction_update.latitude is not None:
        a.latitude = auction_update.latitude
    if auction_update.longitude is not None:
        a.longitude = auction_update.longitude
    if auction_update.crowd_status:
        a.crowd_status = auction_update.crowd_status
        a.last_updated = datetime.utcnow()
    
    if auction_update.verification_status and current_user.role == "admin":
        a.verification_status = auction_update.verification_status

    db.commit()
    db.refresh(a)
    return get_auction(a.id, db, current_user)


@app.delete("/auctions/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_auction(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    a = db.query(models.Auction).filter(models.Auction.id == id).first()
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Miejsce nie istnieje")

    if a.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Brak uprawnień do usunięcia tego miejsca")

    if a.image_filename:
        filepath = os.path.join(UPLOAD_DIR, a.image_filename)
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass

    db.delete(a)
    db.commit()
    return





@app.post("/auctions/{id}/report-crowd", response_model=schemas.AuctionResponse)
def report_crowd(id: int, crowd_status: str = Form(...), db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    if crowd_status not in ["Pusto", "Normalnie", "Tłoczno"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dozwolone stany obłożenia: Pusto, Normalnie, Tłoczno")

    a = db.query(models.Auction).filter(models.Auction.id == id).first()
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Miejsce nie istnieje")

    a.crowd_status = crowd_status
    a.last_updated = datetime.utcnow()
    db.commit()
    db.refresh(a)

    return get_auction(id, db, current_user)



@app.get("/admin/auctions", response_model=List[schemas.AuctionResponse])
def admin_list_all_auctions(db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    auctions = db.query(models.Auction).all()
    
    response_list = []
    for a in auctions:
        highest_bid = db.query(models.Bid).filter(models.Bid.auction_id == a.id).order_by(models.Bid.amount.desc()).first()
        a_highest_amount = highest_bid.amount if highest_bid else None
        owner_username = a.owner.username if a.owner else "Nieznany"

        bids_mapped = []
        for b in a.bids:
            bids_mapped.append(schemas.BidResponse(
                id=b.id,
                auction_id=b.auction_id,
                bidder_id=b.bidder_id,
                amount=b.amount,
                timestamp=b.timestamp,
                bidder_username=b.bidder.username if b.bidder else "Nieznany"
            ))

        response_list.append(schemas.AuctionResponse(
            id=a.id,
            title=a.title,
            description=a.description,
            category=a.category,
            starting_price=a.starting_price,
            start_date=a.start_date,
            end_date=a.end_date,
            owner_id=a.owner_id,
            latitude=a.latitude,
            longitude=a.longitude,
            image_filename=a.image_filename,
            crowd_status=a.crowd_status,
            verification_status=a.verification_status,
            last_updated=a.last_updated,
            highest_bid=a_highest_amount,
            bids=bids_mapped,
            owner_username=owner_username
        ))

    return response_list


@app.post("/admin/auctions/{id}/moderate", response_model=schemas.AuctionResponse)
def admin_moderate_auction(id: int, mod: schemas.AuctionModerate, db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    a = db.query(models.Auction).filter(models.Auction.id == id).first()
    if not a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Miejsce nie istnieje")

    a.verification_status = mod.verification_status
    a.last_updated = datetime.utcnow()
    db.commit()
    db.refresh(a)
    return get_auction(id, db, current_admin)


@app.get("/admin/auctions/aging", response_model=List[schemas.AuctionResponse])
def admin_get_aging_auctions(simulate: bool = False, db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    cutoff = datetime.utcnow() - timedelta(days=180)
    if simulate:
        cutoff = datetime.utcnow() - timedelta(minutes=1)

    aging_auctions = db.query(models.Auction).filter(
        models.Auction.verification_status == "approved",
        models.Auction.last_updated < cutoff
    ).all()

    for a in aging_auctions:
        a.verification_status = "requires_verification"
    db.commit()

    response_list = []
    for a in aging_auctions:
        highest_bid = db.query(models.Bid).filter(models.Bid.auction_id == a.id).order_by(models.Bid.amount.desc()).first()
        a_highest_amount = highest_bid.amount if highest_bid else None
        owner_username = a.owner.username if a.owner else "Nieznany"

        bids_mapped = []
        for b in a.bids:
            bids_mapped.append(schemas.BidResponse(
                id=b.id,
                auction_id=b.auction_id,
                bidder_id=b.bidder_id,
                amount=b.amount,
                timestamp=b.timestamp,
                bidder_username=b.bidder.username if b.bidder else "Nieznany"
            ))

        response_list.append(schemas.AuctionResponse(
            id=a.id,
            title=a.title,
            description=a.description,
            category=a.category,
            starting_price=a.starting_price,
            start_date=a.start_date,
            end_date=a.end_date,
            owner_id=a.owner_id,
            latitude=a.latitude,
            longitude=a.longitude,
            image_filename=a.image_filename,
            crowd_status=a.crowd_status,
            verification_status=a.verification_status,
            last_updated=a.last_updated,
            highest_bid=a_highest_amount,
            bids=bids_mapped,
            owner_username=owner_username
        ))

    return response_list



app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

if os.path.exists("static"):
    app.mount("/", StaticFiles(directory="static", html=True), name="static")
