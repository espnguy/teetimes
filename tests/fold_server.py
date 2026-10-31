"""
Dev server seeded with sample watches, for layout screenshots and checks.

Builds on devserver.py (in-memory DB) but stops the background poller, so
nothing ever contacts ForeUp/GolfNow, and fills in a few watches in each
state so the list has something to show.

    python tests/fold_server.py    →    http://127.0.0.1:5056
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import devserver  # noqa: E402  (stubs db and imports the app)

A = devserver.A
A.scheduler.stop()

LOGS = [
    "[19:02:11] Job created. Polling every 120s for 2026-11-08 07:00–10:00 (2 players)",
    "[19:04:11] Checked 2026-11-08 — 14 times on the sheet, none in window",
    "[19:06:12] Checked 2026-11-08 — 3 times in window!",
]

devserver.JOBS.update({
    "a1b2c3d4": {
        "id": "a1b2c3d4", "course_id": "19536", "course_name": "Grapevine Golf Course",
        "schedule_id": "1832", "booking_class": "12800",
        "course_url": "https://foreupsoftware.com/index.php/booking/19536",
        "target_date": "2026-11-08", "time_from": "07:00", "time_to": "10:00",
        "players": 2, "holes": 18, "platform": "foreup", "be_alias": "",
        "status": "available", "last_polled": "2026-10-31T19:06:12",
        "available_times": [
            {"time": "2026-11-08 07:40", "available_spots": 4, "green_fee": 52.0},
            {"time": "2026-11-08 08:20", "available_spots": 2, "green_fee": 52.0},
            {"time": "2026-11-08 09:10", "available_spots": 4, "green_fee": 48.0},
        ],
        "snipe_at": None, "logs": LOGS,
    },
    "e5f6a7b8": {
        "id": "e5f6a7b8", "course_id": "pecan-hollow", "course_name": "Pecan Hollow Golf Course",
        "schedule_id": "", "booking_class": "",
        "course_url": "https://pecan-hollow.book.teeitup.golf",
        "target_date": "2026-11-09", "time_from": "08:00", "time_to": "11:30",
        "players": 4, "holes": 18, "platform": "teeitup", "be_alias": "pecan-hollow",
        "status": "polling", "last_polled": "2026-10-31T19:05:40",
        "available_times": [], "snipe_at": "2026-11-02T07:00:00-06:00", "logs": LOGS[:2],
    },
    "c9d0e1f2": {
        "id": "c9d0e1f2", "course_id": "19536", "course_name": "Grapevine Golf Course",
        "schedule_id": "1832", "booking_class": "12800",
        "course_url": "https://foreupsoftware.com/index.php/booking/19536",
        "target_date": "2026-11-01", "time_from": "12:00", "time_to": "15:00",
        "players": 1, "holes": 9, "platform": "foreup", "be_alias": "",
        "status": "booked", "last_polled": "2026-10-30T18:00:00",
        "available_times": [], "snipe_at": None, "logs": LOGS[:1],
    },
})

devserver.COURSES["pecan-hollow"] = {
    "course_id": "pecan-hollow", "schedule_id": "", "booking_class": "",
    "name": "Pecan Hollow Golf Course", "platform": "teeitup",
    "url": "https://pecan-hollow.book.teeitup.golf", "be_alias": "pecan-hollow",
    "booking_classes": [], "online_open_time": "07:00", "timezone": "America/Chicago",
    "resolver_version": 2,
}

if __name__ == "__main__":
    A.app.run(host="127.0.0.1", port=5056, debug=False, use_reloader=False)
