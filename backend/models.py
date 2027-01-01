
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from database import Base


class Document(Base):

    __tablename__ = "documents"

    __table_args__ = (
        UniqueConstraint(
            "owner_id",
            "file_hash",
            name="uq_documents_owner_file_hash"
        ),
    )
    
    owner_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(String, unique=True, nullable=False)

    filename = Column(String, nullable=False)

    file_hash = Column(String, nullable=False)

    file_path = Column(String, nullable=False)

    total_chunks = Column(Integer, default=0)

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
class QuestionHistory(Base):
    __tablename__ = "question_history"
    
    owner_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    id = Column(Integer, primary_key=True, index=True)

    question = Column(String, nullable=False)

    answer = Column(String, nullable=False)

    sources_count = Column(Integer, default=0)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    
class User(Base):

    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    email = Column(
        String(320),
        unique=True,
        nullable=False,
        index=True
    )

    hashed_password = Column(
        String,
        nullable=False
    )

    role = Column(
        String,
        nullable=False,
        default="member"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )