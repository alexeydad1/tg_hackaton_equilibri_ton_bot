"""Initialize database schema"""
import asyncio
from src.models import init_db


async def main() -> None:
    """Initialize database tables"""
    print("Initializing database...")
    await init_db()
    print("Done!")


if __name__ == "__main__":
    asyncio.run(main())
