"""P0-B regression fixtures. No external acquisition or baseline writes."""
import sys
from pathlib import Path

import pandas as pd
import pytest

import app
from data_service import DataService

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import rainfall_csv_processor as historical
import rtff_arg_processor as arg
from risk_data import load_daily_station_rainfall
from risk_features import build_daily_panel


@pytest.fixture
def service(tmp_path):
    ds = DataService(tmp_path)
    ds.processed.mkdir(parents=True)
    return ds


def write_reservoir(ds, entries):
    frame = pd.DataFrame(entries, columns=["observation_date", "observation_time", "waterlevel"])
    frame["reservoir_id"] = "RD001"
    frame["source_file"] = "tile.json"
    frame["source_record_index"] = range(len(entries))
    frame.to_csv(ds.processed / "canonical_reservoir.csv", index=False)


def test_negative_raw_hour_retained_out_of_sum():
    days, hours, _ = arg.process_arg_object(
        [{"date_val": "01-01-2024", "h09_30": -2, "h10_30": 3, "dailyrainfall": 3}], "A", "a.json")
    assert hours[0]["rainfall_value"] == -2
    assert hours[0]["exclusion_reason"] == "negative_unresolved"
    assert hours[0]["analytical_rainfall"] is None
    assert days[0]["daily_minus_hourly_sum"] == 0
    assert days[0]["hour_negative"] == 1


def test_station_series_and_model_agree(service):
    path = service.processed / "rtff_arg_day_records.csv"
    path.write_text("station_id,parsed_date,source_daily_rainfall_raw\n"
                    "Anna_University,2024-01-01,-2\nCHN_TARAMANI,2024-01-01,4\n"
                    "Anna_University,2024-01-02,-1\nCHN_TARAMANI,2024-01-03,0\n")
    values = service.rainfall_series()
    assert values["values"] == [4, None, 0]
    assert values["available_counts"] == [1, 0, 1]
    station = service.station_rows_for_date("2024-01-01")[0]
    assert not station["available"] and station["rainfall_value"] is None
    assert station["rainfall_raw"] == "-2" and station["exclusion_reason"] == "negative_unresolved"
    model, info = load_daily_station_rainfall(path)
    assert info["negative_values_set_to_nan"] == 2
    panel = build_daily_panel(model)
    assert panel.station_count_available.tolist() == values["available_counts"]
    assert path.read_text().count(",-") == 2


def test_service_never_chooses_last_station_version(service):
    path = service.processed / "rtff_arg_day_records.csv"
    path.write_text("station_id,parsed_date,source_daily_rainfall_raw\n"
                    "Anna_University,2024-01-01,1\nAnna_University,2024-01-01,7\n")
    assert service.rainfall_series()["values"] == [None]
    assert service.station_rows_for_date()[0]["exclusion_reason"] == "conflicting_source_versions"
    with pytest.raises(ValueError, match="conflicting"):
        load_daily_station_rainfall(path)


def test_canonical_labels_and_cutoff(service):
    write_reservoir(service, [("2024-01-01", "8:00 PM", 8), ("2024-01-01", "12:00 AM", 0),
                              ("2024-01-01", "12:00 PM", 12), ("2024-01-01", "6:00 AM", 6),
                              ("2024-01-01", "invalid", 99)])
    assert service.reservoirs("2024-01-01")[0]["time"] == "8:00 PM"
    assert service.reservoirs("2024-01-01T05:59")[0]["waterlevel"] == 0
    assert service.reservoirs("2024-01-01T12:00")[0]["waterlevel"] == 12
    assert service.reservoirs("2024-01-01T11:59:59")[0]["waterlevel"] == 6
    assert service.reservoirs("2023-12-31") == []


def test_normalized_reservoir_conflict(service):
    write_reservoir(service, [("2024-01-01", "6:00 AM", 5), ("2024-01-01", "6:00 PM", 6),
                              ("2024-01-01", "18:00", 7)])
    row = service.reservoirs()[0]
    assert row["waterlevel"] is None
    assert row["quality_status"] == "conflicting_source_versions"
    assert len(row["sources"]) == 2
    assert service.reservoirs("2024-01-01T17:00")[0]["waterlevel"] == 5


def test_historical_conflict_and_lineage():
    frame = pd.DataFrame([["Chennai", "A", v, "01-01-2024"] for v in ["7", "7", "8"]]
                         + [["Chennai", "B", "2", "01-01-2024"]] * 2
                         + [["Chennai", "C", "-1", "01-01-2024"]], columns=historical.RAW_COLUMNS)
    result = historical.audit_rainfall(frame, "sample.csv")
    assert len(result["rows"]) == 6
    assert result["analytical"].station.tolist() == ["B"]
    assert result["analytical"].iloc[0]["source_data_rows"] == "4|5"
    assert result["rows"].exclusion_reason.tolist() == [
        "conflicting_source_versions"] * 3 + ["", "exact_duplicate_copy", "negative_unresolved"]
@pytest.mark.parametrize("label,expected", [
    ("12:00 AM", "00:00:00"), ("12:00 PM", "12:00:00"), ("7:30 pm", "19:30:00"),
    ("23:10:09", "23:10:09"), ("0:00", "00:00:00"), ("6:00 AM", "06:00:00"),
    ("24:00", None), ("13:00 AM", None), ("00:00 PM", None), ("12:60", None),
    ("9:00 IST", None), ("", None), (None, None), ("12:34:60", None),
])
def test_source_clocks(label, expected):
    from scripts.reservoir_quality import parse_clock

    value = parse_clock(label)
    assert (value.isoformat() if value else None) == expected


@pytest.mark.parametrize("raw,reason", [
    (-1.5, "negative_unresolved"), ("-0.2", "negative_unresolved"), (True, "non_numeric"),
    ("inf", "non_numeric"), (None, "null"), ("", "null"), ("broken", "non_numeric"),
])
def test_no_unusable_value_contributes_to_panel(raw, reason):
    from scripts.rainfall_quality import rainfall_columns

    frame = pd.DataFrame({"date": ["2024-01-01"] * 2, "station": ["A", "B"], "rainfall_value": [raw, 3]})
    quality = rainfall_columns(frame.rainfall_value)
    assert quality.exclusion_reason.iloc[0] == reason
    assert pd.isna(quality.analytical_rainfall.iloc[0])
    panel = build_daily_panel(frame)
    assert panel.local_rainfall_mean.iloc[0] == 3
    assert panel.station_count_available.iloc[0] == 1


def test_missing_hourly_sum_and_negative_daily():
    days, hours, _ = arg.process_arg_object([{
        "date_val": "01-01-2024", "h09_30": -2, "h10_30": None, "dailyrainfall": -2,
    }], "A", "a.json")
    assert all(r["analytical_rainfall"] is None for r in hours)
    assert days[0]["daily_minus_hourly_sum"] is None
    assert days[0]["daily_exclusion_reason"] == "negative_unresolved"
    assert days[0]["analytical_daily_rainfall"] is None


def test_legacy_time_column_and_invalid_only(service):
    path = service.processed / "canonical_reservoir.csv"
    path.write_text("tankid,date,time,waterlevel\nRD001,2024-01-01,1:00 PM,2\nRD001,2024-01-01,,9\n")
    assert service.reservoirs()[0]["observation_timestamp"] == "2024-01-01T13:00:00"
    assert service.summary()["reservoir_invalid_timestamps"] == 1
    path.write_text("tankid,date,time,waterlevel\nRD001,2024-01-01,invalid,999\n")
    assert service.reservoirs() == []


def test_label_conflict_and_no_guessing(service):
    path = service.processed / "canonical_reservoir.csv"
    path.write_text("reservoir_id,observation_date,observation_time,time,storage\n"
                    "RD001,2023-12-01,6:00 AM,6:00 PM,2\n")
    assert service.reservoirs("2023-12-01T12:00") == []
    assert service._reservoir_df().time_status.iloc[0] == "conflicting_time_labels"


def test_equal_observations_have_all_source_pointers(service):
    write_reservoir(service, [("2024-01-01", "06:00", 6), ("2024-01-01", "6:00 AM", 6)])
    row = service.reservoirs()[0]
    assert row["waterlevel"] == 6 and row["quality_status"] == "observed"
    assert len(row["sources"]) == 2 and row["time"] is None
    assert set(row["time_labels"]) == {"6:00 AM", "06:00"}


@pytest.mark.parametrize("bad", ["", "today", "2023-12-05T12:00Z", "2023-12-05T12:00+05:30",
                                 "2023-12-05T25:00", "2024-02-30"])
def test_invalid_cutoff_rejected_by_routes(bad):
    client = app.app.test_client()
    for endpoint in ["replay", "reservoirs"]:
        response = client.get("/api/" + endpoint, query_string={"date": "2023-12-05", "cutoff": bad})
        assert response.status_code == 400 and response.json["error"]


def test_api_as_of_conflict_and_no_future_observations():
    client = app.app.test_client()
    for cutoff in ["2023-12-05T11:59", "2023-12-05T12:00", "2023-12-05T23:59", "2025-05-10T23:59"]:
        args = dict(date="2023-12-05", cutoff=cutoff)
        rows = client.get("/api/reservoirs", query_string=args).json
        replay = client.get("/api/replay", query_string=args).json
        assert rows == replay["reservoirs"] and len(rows) == 5
        assert all(r["observation_timestamp"] <= min("2023-12-05T23:59:59", cutoff + ":00") for r in rows)
        assert all(r["timezone"] is None for r in rows)
        if cutoff == "2023-12-05T12:00":
            conflicts = [r for r in rows if r["quality_status"] == "conflicting_source_versions"]
            assert len(conflicts) == 4
            assert all(r["storage"] is None and r["waterlevel"] is None for r in conflicts)
    assert client.get("/api/replay?cutoff=2023-12-05").status_code == 400


def test_anomalous_waterlevel_retained_without_correction():
    rows = app.app.test_client().get("/api/reservoirs?date=2023-04-07").json
    row = next(x for x in rows if x["reservoir_id"] == "Cho001")
    assert row["waterlevel_raw"] == "1947.88174337092" and row["waterlevel"] is None
    assert row["waterlevel_review"] and row["storage"] is not None
    assert row["sources"][0]["source_record_index"] == "4"


def test_real_daily_series_matches_model():
    ds = DataService(ROOT)
    series = ds.rainfall_series(5000)
    long, info = load_daily_station_rainfall(ds.processed / "rtff_arg_day_records.csv")
    panel = build_daily_panel(long).loc[pd.to_datetime(series["dates"])]
    assert len(series["dates"]) == long.date.nunique()
    assert info["negative_values_set_to_nan"] == 1
    assert panel.station_count_available.tolist() == series["available_counts"]
    assert panel.local_rainfall_mean.tolist() == pytest.approx(series["values"])
    row = ds.station_rows_for_date("2023-02-07")[-1]
    assert row["rainfall_raw"] == "-0.2" and row["negative_hour_count"] == 2
    assert row["rainfall_value"] is None and row["sources"][0]["source_file"].endswith(".json")
def test_string_measurements_keep_original_text_and_same_eligibility(service):
    records, hours, _ = arg.process_arg_object(
        [{"date_val": "01-01-2024", "h09_30": "-2.00", "dailyrainfall": "-2.00"}],
        "Anna_University", "tile.json")
    assert hours[0]["rainfall_raw"] == "-2.00"
    path = service.processed / "rtff_arg_day_records.csv"
    pd.DataFrame(records).to_csv(path, index=False)
    assert service.station_rows_for_date()[0]["rainfall_raw"] == "-2.00"
    _, info = load_daily_station_rainfall(path)
    assert info["negative_values_set_to_nan"] == 1


def test_changed_raw_fields_are_not_exact_duplicates():
    from build_canonical_dataset import canonical_rainfall

    days, hours, _ = arg.process_arg_object([
        {"date_val": "01-01-2024", "h09_30": 4, "dailyrainfall": 4, "annotation": "a"},
        {"date_val": "01-01-2024", "h09_30": 4, "dailyrainfall": 4, "annotation": "b"},
    ], "A", "a.json")
    audited, report = canonical_rainfall(pd.DataFrame(hours), pd.DataFrame(days))
    assert len(audited) == 2 and report["conflicting_records_retained"] == 2
    assert audited.analytical_rainfall.isna().all()


def test_distinct_raw_text_never_collapsed_without_evidence():
    raw = pd.DataFrame([["D", "A", "2", "01-01-2024"], ["D", "A", "2.00", "01-01-2024"]],
                       columns=historical.RAW_COLUMNS)
    result = historical.audit_rainfall(raw, "file.csv")
    assert result["analytical"].empty
    assert result["rows"].exclusion_reason.eq("nonidentical_source_text").all()


def test_missing_score_and_measured_zero_are_conflicting(service):
    path = service.processed / "rtff_arg_day_records.csv"
    path.write_text("station_id,parsed_date,source_daily_rainfall_raw\n"
                    "Anna_University,2024-01-01,0\nAnna_University,2024-01-01,\n")
    with pytest.raises(ValueError, match="conflicting"):
        load_daily_station_rainfall(path)
    assert service.station_rows_for_date()[0]["exclusion_reason"] == "conflicting_source_versions"


def test_conflicting_reservoir_missing_and_zero(service):
    write_reservoir(service, [("2024-01-01", "00:00", 0), ("2024-01-01", "12:00 AM", None)])
    assert service.reservoirs()[0]["quality_status"] == "conflicting_source_versions"
