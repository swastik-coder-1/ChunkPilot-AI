
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from database import Base


class Document(Base):

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(String, unique=True, nullable=False)

    filename = Column(String, nullable=False)

    file_hash = Column(String, unique=True, nullable=False)

    file_path = Column(String, nullable=False)

    total_chunks = Column(Integer, default=0)

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
class QuestionHistory(Base):
    __tablename__ = "question_history"

    id = Column(Integer, primary_key=True, index=True)

    question = Column(String, nullable=False)

    answer = Column(String, nullable=False)

    sources_count = Column(Integer, default=0)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )