import json
import time
from datetime import date, timedelta
from garmin_personal_api import (
    GarminPersonalApiClient,
    PersonalApiAuthenticator,
    resolve_api_key,
)

def safe_call(label, fn, *args, **kwargs):
    """Voert een Garmin API-call uit met korte pauze en foutafhandeling."""
    time.sleep(0.6)
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        print(f"[WAARSCHUWING] {label} overgeslagen: {exc}")
        return None

def main():
    today = date.today()
    today_s = today.isoformat()
    d7_s = (today - timedelta(days=7)).isoformat()
    d28_s = (today - timedelta(days=28)).isoformat()
    d180_s = (today - timedelta(days=180)).isoformat()

    # Leest automatisch GARMIN_PERSONAL_API_KEY uit GitHub Secrets
    api_key = resolve_api_key()
    with PersonalApiAuthenticator() as auth:
        token = auth.obtain_token(api_key, force_refresh=True)

    with GarminPersonalApiClient(token.access_token) as client:
        activities = safe_call(
            "activities",
            client.search_activities,
            start=0,
            limit=60,
        ) or []

        latest_detail = None
        if isinstance(activities, list) and len(activities) > 0:
            first_id = activities[0].get("activityId")
            if first_id:
                latest_detail = safe_call("latest_activity", client.get_activity, first_id)

        payload = {
            "syncedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "today": today_s,
            "profile": safe_call("profile", client.get_user_profile_settings),
            "hrZones": safe_call("hr_zones", client.get_heart_rate_zones),
            "sleepToday": safe_call("sleep_today", client.get_daily_sleep, today_s),
            "sleep28d": safe_call("sleep_28d", client.get_daily_sleep_summaries, d28_s, today_s),
            "hrvToday": safe_call("hrv_today", client.get_daily_hrv, today_s),
            "hrv28d": safe_call("hrv_28d", client.get_daily_hrv_summaries, d28_s, today_s),
            "bodyBattery28d": safe_call("body_battery", client.get_daily_body_battery, d28_s, today_s),
            "stress7d": safe_call("stress_7d", client.get_daily_stress, d7_s, today_s),
            "summaries28d": safe_call("summaries_28d", client.get_daily_summaries, d28_s, today_s),
            "vo2Max180d": safe_call("vo2max", client.get_daily_vo2_max, d180_s, today_s),
            "weight180d": safe_call("weight", client.get_weight_measurements, d180_s, today_s),
            "foodToday": safe_call("food_today", client.get_daily_food_logs, today_s),
            "activities": activities,
            "latestActivityDetail": latest_detail,
        }

    with open("garmin_data.json", "w", encoding="utf-8") as f_json:
        json.dump(payload, f_json, indent=2)

    with open("garmin_data.js", "w", encoding="utf-8") as f_js:
        f_js.write("window.GARMIN_LIVE = " + json.dumps(payload, separators=(",", ":")) + ";\n")

    print(f"Sync voltooid op {payload['syncedAt']}")

if __name__ == "__main__":
    main()
