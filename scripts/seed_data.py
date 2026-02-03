"""
Seed script for generating realistic test data with parallel processing.

Generates 100,000 agricultural fields using asyncio.gather for maximum speed:
- Realistic coordinates (Ukraine regions)
- Various crops and owners
- Different field sizes (0.1 - 500 hectares)
- Parallel batch processing
"""

import asyncio
import random
import sys
import time
from pathlib import Path
from typing import List

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

from app.settings import settings
from app.repositories.field_repository import FieldRepository
from app.schemas.field import FieldCreate, GeoJSONGeometry


# Ukraine regions with realistic coordinates
UKRAINE_REGIONS = {
    "Kyiv": {"lat_range": (50.3, 50.6), "lon_range": (30.2, 30.8)},
    "Lviv": {"lat_range": (49.7, 50.0), "lon_range": (23.8, 24.2)},
    "Kharkiv": {"lat_range": (49.9, 50.1), "lon_range": (36.1, 36.4)},
    "Odesa": {"lat_range": (46.3, 46.6), "lon_range": (30.6, 30.9)},
    "Dnipro": {"lat_range": (48.3, 48.6), "lon_range": (34.9, 35.2)},
    "Vinnytsia": {"lat_range": (49.1, 49.4), "lon_range": (28.3, 28.6)},
    "Poltava": {"lat_range": (49.5, 49.8), "lon_range": (34.4, 34.7)},
    "Cherkasy": {"lat_range": (49.3, 49.6), "lon_range": (31.9, 32.2)},
    "Zhytomyr": {"lat_range": (50.2, 50.5), "lon_range": (28.5, 28.8)},
    "Sumy": {"lat_range": (50.8, 51.1), "lon_range": (34.6, 34.9)},
}

# Ukrainian crops with distribution weights
CROPS = [
    ("Пшениця озима", 25),
    ("Пшениця ярова", 10),
    ("Кукурудза", 20),
    ("Соняшник", 15),
    ("Ріпак", 8),
    ("Соя", 10),
    ("Ячмінь", 7),
    ("Овес", 3),
    ("Жито", 2),
]

# Ukrainian surnames for realistic owners
SURNAMES = [
    "Іванов",
    "Петренко",
    "Сидоренко",
    "Коваленко",
    "Бондаренко",
    "Мельник",
    "Шевченко",
    "Ткаченко",
    "Кравченко",
    "Павленко",
    "Савченко",
    "Марченко",
    "Гриценко",
    "Василенко",
    "Романенко",
    "Литвиненко",
    "Клименко",
    "Руденко",
    "Гончаренко",
    "Зайченко",
]

INITIALS = ["І.І.", "П.П.", "С.С.", "В.В.", "О.О.", "М.М.", "А.А.", "Т.Т."]


def generate_rectangle_polygon(
    center_lat: float, center_lon: float, size_ha: float
) -> list:
    """Generate a simple rectangular polygon (always valid!)."""
    side_km = (size_ha / 100) ** 0.5
    lat_delta = side_km / 111.0
    lon_delta = side_km / (111.0 * 0.64)

    width_factor = random.uniform(0.7, 1.3)
    height_factor = 2.0 / width_factor

    width = lon_delta * width_factor
    height = lat_delta * height_factor

    min_lon = center_lon - width / 2
    max_lon = center_lon + width / 2
    min_lat = center_lat - height / 2
    max_lat = center_lat + height / 2

    return [
        [min_lon, min_lat],
        [max_lon, min_lat],
        [max_lon, max_lat],
        [min_lon, max_lat],
        [min_lon, min_lat],
    ]


def generate_field_data(
    index: int, region_name: str, region_coords: dict
) -> FieldCreate:
    """Generate realistic field data."""
    lat = random.uniform(*region_coords["lat_range"])
    lon = random.uniform(*region_coords["lon_range"])

    size_weights = [
        (0.1, 5, 5),
        (5, 20, 30),
        (20, 50, 35),
        (50, 100, 20),
        (100, 500, 10),
    ]

    rand = random.random() * 100
    cumulative = 0
    size_ha = 20

    for min_size, max_size, weight in size_weights:
        cumulative += weight
        if rand <= cumulative:
            size_ha = random.uniform(min_size, max_size)
            break

    coordinates = generate_rectangle_polygon(lat, lon, size_ha)

    crop = random.choices([c[0] for c in CROPS], weights=[c[1] for c in CROPS], k=1)[0]

    surname = random.choice(SURNAMES)
    initials = random.choice(INITIALS)
    owner = f"{surname} {initials}"

    field_num = index + 1
    name = f"Поле №{field_num} - {crop} ({region_name})"

    return FieldCreate(
        name=name,
        geometry=GeoJSONGeometry(type="Polygon", coordinates=[coordinates]),
        crop=crop,
        owner=owner,
    )


async def insert_batch(
    session_factory,
    batch_fields: List[FieldCreate],
    batch_num: int,
) -> tuple[int, int, dict]:
    """
    Insert a batch of fields in parallel.

    Returns:
        (created_count, failed_count, distributions)
    """
    async with session_factory() as session:
        repository = FieldRepository(session)

        created = 0
        failed = 0
        regions = {}
        crops = {}

        for field_data in batch_fields:
            try:
                await repository.create(field_data)
                created += 1

                # Update distributions
                region = field_data.name.split("(")[-1].rstrip(")")
                regions[region] = regions.get(region, 0) + 1
                crops[field_data.crop] = crops.get(field_data.crop, 0) + 1

            except IntegrityError:
                failed += 1
                await session.rollback()
                continue
            except Exception:
                failed += 1
                await session.rollback()
                continue

        try:
            await session.commit()
        except Exception:
            await session.rollback()
            failed += len(batch_fields)
            created = 0

        return created, failed, {"regions": regions, "crops": crops}


async def seed_database(
    num_fields: int = 100_000,
    batch_size: int = 500,
    concurrent_batches: int = 10,
):
    """
    Seed database with parallel batch processing.

    Args:
        num_fields: Total number of fields to create
        batch_size: Fields per batch
        concurrent_batches: Number of parallel batches (10-20 optimal)
    """
    print(f"🌾 Starting parallel seed: {num_fields:,} fields")
    print(f"📦 Batch size: {batch_size}")
    print(f"⚡ Concurrent batches: {concurrent_batches}")
    print("=" * 60)

    start_time = time.time()

    # Create engine with larger pool for parallel processing
    engine = create_async_engine(
        settings.database_url,
        echo=False,
        future=True,
        pool_size=concurrent_batches * 2,
        max_overflow=10,
    )

    session_factory = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    # Statistics
    total_created = 0
    total_failed = 0
    regions_distribution = {}
    crops_distribution = {}

    # Pre-generate all field data (fast, no I/O)
    print("🔄 Generating field data...")
    all_fields = []
    for i in range(num_fields):
        region_name = random.choice(list(UKRAINE_REGIONS.keys()))
        region_coords = UKRAINE_REGIONS[region_name]
        field_data = generate_field_data(i, region_name, region_coords)
        all_fields.append(field_data)
    print(f"✅ Generated {len(all_fields):,} field definitions\n")

    # Split into batches
    batches = []
    for i in range(0, num_fields, batch_size):
        batch = all_fields[i : i + batch_size]
        batches.append((batch, i // batch_size + 1))

    total_batches = len(batches)
    print(f"📊 Processing {total_batches} batches in parallel...\n")

    # Process batches in parallel chunks
    for chunk_start in range(0, total_batches, concurrent_batches):
        chunk_end = min(chunk_start + concurrent_batches, total_batches)
        chunk_batches = batches[chunk_start:chunk_end]

        chunk_start_time = time.time()

        # Create tasks for parallel execution
        tasks = [
            insert_batch(session_factory, batch_fields, batch_num)
            for batch_fields, batch_num in chunk_batches
        ]

        # Execute all batches in parallel with asyncio.gather
        results = await asyncio.gather(*tasks, return_exceptions=True)

        chunk_time = time.time() - chunk_start_time

        # Aggregate results
        chunk_created = 0
        chunk_failed = 0

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"❌ Batch {chunk_batches[i][1]} failed with exception")
                chunk_failed += batch_size
                continue

            created, failed, distributions = result
            chunk_created += created
            chunk_failed += failed

            # Merge distributions
            for region, count in distributions["regions"].items():
                regions_distribution[region] = (
                    regions_distribution.get(region, 0) + count
                )
            for crop, count in distributions["crops"].items():
                crops_distribution[crop] = crops_distribution.get(crop, 0) + count

        total_created += chunk_created
        total_failed += chunk_failed

        # Progress
        progress = (chunk_end / total_batches) * 100
        elapsed = time.time() - start_time
        eta = (
            (elapsed / chunk_end) * (total_batches - chunk_end) if chunk_end > 0 else 0
        )
        fields_per_sec = chunk_created / chunk_time if chunk_time > 0 else 0

        print(
            f"✅ Chunk {chunk_start//concurrent_batches + 1}: "
            f"{chunk_created:,}/{chunk_created + chunk_failed:,} fields "
            f"({chunk_time:.2f}s, {fields_per_sec:.0f} f/s) "
            f"| Progress: {progress:5.1f}% | ETA: {eta/60:.1f}m"
        )

    await engine.dispose()

    total_time = time.time() - start_time

    # Print statistics
    print("\n" + "=" * 60)
    print("✅ Seed completed!")
    print("=" * 60)
    print(f"Total fields created: {total_created:,}")
    print(f"Failed: {total_failed:,}")
    print(f"Success rate: {(total_created / num_fields) * 100:.2f}%")
    print(f"Total time: {total_time/60:.2f} minutes")
    print(f"Average speed: {total_created / total_time:.0f} fields/second")

    if total_created > 0:
        print("\n📊 Distribution by region:")
        for region, count in sorted(
            regions_distribution.items(), key=lambda x: x[1], reverse=True
        ):
            percentage = (count / total_created) * 100
            print(f"  {region:15} {count:6,} fields ({percentage:5.2f}%)")

        print("\n🌾 Distribution by crop:")
        for crop, count in sorted(
            crops_distribution.items(), key=lambda x: x[1], reverse=True
        ):
            percentage = (count / total_created) * 100
            print(f"  {crop:20} {count:6,} fields ({percentage:5.2f}%)")

    print("\n" + "=" * 60)

    return total_created, total_failed


async def add_overlapping_fields():
    """Add some intentionally overlapping fields for testing."""
    print("🔄 Adding overlapping test fields...")

    engine = create_async_engine(settings.database_url, echo=False)
    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    overlapping_fields = [
        FieldCreate(
            name="Поле ТЕСТ-1 - Пшениця (Перекриття)",
            geometry=GeoJSONGeometry(
                type="Polygon",
                coordinates=[
                    [
                        [30.45, 50.40],
                        [30.50, 50.40],
                        [30.50, 50.45],
                        [30.45, 50.45],
                        [30.45, 50.40],
                    ]
                ],
            ),
            crop="Пшениця озима",
            owner="Тестовий Т.Т.",
        ),
        FieldCreate(
            name="Поле ТЕСТ-2 - Кукурудза (Перекриття)",
            geometry=GeoJSONGeometry(
                type="Polygon",
                coordinates=[
                    [
                        [30.47, 50.42],
                        [30.52, 50.42],
                        [30.52, 50.47],
                        [30.47, 50.47],
                        [30.47, 50.42],
                    ]
                ],
            ),
            crop="Кукурудза",
            owner="Тестовий Т.Т.",
        ),
        FieldCreate(
            name="Поле ТЕСТ-3 - Соняшник (Перекриття)",
            geometry=GeoJSONGeometry(
                type="Polygon",
                coordinates=[
                    [
                        [30.48, 50.43],
                        [30.53, 50.43],
                        [30.53, 50.48],
                        [30.48, 50.48],
                        [30.48, 50.43],
                    ]
                ],
            ),
            crop="Соняшник",
            owner="Тестовий Т.Т.",
        ),
    ]

    async with session_factory() as session:
        repository = FieldRepository(session)

        for field_data in overlapping_fields:
            try:
                await repository.create(field_data)
                print(f"  ✅ {field_data.name}")
            except Exception as e:
                await session.rollback()
                print(f"  ❌ {field_data.name}: {str(e)[:50]}")

        await session.commit()

    await engine.dispose()
    print("✅ Overlapping fields added!\n")


if __name__ == "__main__":
    print("╔════════════════════════════════════════════════════════════╗")
    print("║      🚀 Agricultural Fields Seed Script (PARALLEL) 🚀     ║")
    print("║                    100,000 fields                          ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print()

    # Add overlapping test fields first
    asyncio.run(add_overlapping_fields())

    # Run main seed with parallel processing
    created, failed = asyncio.run(
        seed_database(
            num_fields=100_000,
            batch_size=500,
            concurrent_batches=10,  # 👈 10 batches in parallel
        )
    )

    print("\n╔════════════════════════════════════════════════════════════╗")
    print(f"║  🎉 Parallel seeding completed! {created:,} fields        ║")
    print("╚════════════════════════════════════════════════════════════╝")
