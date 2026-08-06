from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import settings

# For SQLite, enable check_same_thread=False
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def run_migrations():
    from sqlalchemy import text
    columns = [
        ("contracts", "INTEGER DEFAULT 1"),
        ("contract_size", "VARCHAR DEFAULT 'MINI'"),
        ("use_partials", "BOOLEAN DEFAULT 0"),
        ("tp1_price", "FLOAT"),
        ("commission_paid", "FLOAT DEFAULT 0.0"),
        ("slippage_points", "FLOAT DEFAULT 0.0"),
        ("pnl_usd", "FLOAT DEFAULT 0.0")
    ]
    with engine.connect() as conn:
        for col_name, col_type in columns:
            try:
                conn.execute(text(f"ALTER TABLE trade_logs ADD COLUMN {col_name} {col_type};"))
                conn.commit()
                print(f"Database Migration: Added column '{col_name}' successfully.")
            except Exception:
                # Column already exists, ignore
                pass

