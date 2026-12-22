from database import engine, Base
from models import Document, QuestionHistory

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")