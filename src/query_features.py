"""Ask Feast for a training set (as of each label's time) and
for the latest values (what serving would see)."""
import pandas as pd
from feast import FeatureStore

store = FeatureStore(repo_path="feature_repo")
FEATURES = ["station_hourly:bikes_at_start",
            "station_hourly:temp_c",
            "station_hourly:is_raining"]

# Labels to train on: station 3 at two moments.
labels = pd.DataFrame({
    "station_id": [3, 3],
    "event_timestamp": pd.to_datetime(
        ["2026-12-02 08:30", "2026-12-03 17:30"], utc=True),
})
train = store.get_historical_features(
    entity_df=labels, features=FEATURES).to_df()
print(train.to_string(index=False))

online = store.get_online_features(
    features=FEATURES, entity_rows=[{"station_id": 3}])
print(online.to_dict())
