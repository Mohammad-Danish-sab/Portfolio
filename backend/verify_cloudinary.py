import asyncio

from app.core.cloudinary_storage import verify_connectivity


async def main() -> None:
    result = await verify_connectivity()
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
