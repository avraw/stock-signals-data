import os
from typing import Optional
import logging
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'))
logger = logging.getLogger(__name__)

class PostgresDB:
    _instance: Optional['PostgresDB'] = None
    _engine: Optional[Engine] = None
    _SessionLocal: Optional[sessionmaker] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PostgresDB, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize database connection"""
        try:
            db_url = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@" \
                     f"{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
            
            self._engine = create_engine(
                db_url,
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_pre_ping=True,
                echo=os.getenv('LOG_LEVEL', 'INFO').upper() == 'DEBUG'
            )
            
            self._SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self._engine
            )
            
            # Test the connection
            with self._engine.connect() as conn:
                conn.execute("SELECT 1")
            
            logger.info("Successfully connected to PostgreSQL database")
            
        except Exception as e:
            logger.error(f"Failed to initialize database connection: {str(e)}")
            raise

    @property
    def engine(self) -> Engine:
        """Get SQLAlchemy engine instance"""
        if not self._engine:
            raise RuntimeError("Database engine not initialized")
        return self._engine

    def get_session(self) -> Session:
        """Get a new database session"""
        if not self._SessionLocal:
            raise RuntimeError("Session factory not initialized")
        return self._SessionLocal()

    def execute_query(self, query: str, params: dict = None) -> list:
        """Execute a raw SQL query and return results"""
        try:
            with self.engine.connect() as connection:
                if params:
                    result = connection.execute(query, params)
                else:
                    result = connection.execute(query)
                return [dict(row) for row in result]
        except Exception as e:
            logger.error(f"Query execution failed: {str(e)}")
            raise

    def close(self):
        """Close the database connection"""
        if self._engine:
            self._engine.dispose()
            logger.info("Database connection closed")

# Database connection context manager
class DatabaseSession:
    def __init__(self):
        self.db = PostgresDB()

    def __enter__(self) -> Session:
        self.session = self.db.get_session()
        return self.session

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is not None:
            self.session.rollback()
            logger.error(f"Session rolled back due to error: {str(exc_value)}")
        else:
            try:
                self.session.commit()
            except Exception as e:
                self.session.rollback()
                logger.error(f"Failed to commit session: {str(e)}")
                raise
        self.session.close()

# Example usage:
# with DatabaseSession() as session:
#     result = session.execute("SELECT * FROM companies")
#     for row in result:
#         print(row)
