from datetime import timedelta

from feast import Entity, FeatureView, Field, FileSource, ValueType
from feast.types import Float64, Int64

station = Entity(name="station", join_keys=["station_id"],
                 value_type=ValueType.INT64)

station_readings = FileSource(
    path="data/station_readings.parquet",
    timestamp_field="event_timestamp",
)

station_hourly = FeatureView(
    name="station_hourly",
    entities=[station],
    ttl=timedelta(hours=2),
    schema=[
        Field(name="bikes_at_start", dtype=Int64),
        Field(name="temp_c", dtype=Float64),
        Field(name="is_raining", dtype=Int64),
    ],
    source=station_readings,
)
