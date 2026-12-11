"""Read-only consistency projection; never awards XP or writes badge ownership."""
from datetime import timedelta


def project_consistency(today, attempts, formative):
    a = {day: int(n) for day, n in attempts if day is not None and day <= today and n > 0}
    f = {day: int(n) for day, n in formative if day is not None and day <= today and n > 0}
    days = sorted(a.keys() | f.keys())
    active = set(days)
    cursor = today if today in active else today - timedelta(days=1)
    streak = 0
    while cursor in active:
        streak += 1
        cursor -= timedelta(days=1)
    longest = run = 0
    prev = None
    for day in days:
        run = run + 1 if prev is not None and day - prev == timedelta(days=1) else 1
        longest = max(longest, run)
        prev = day
    week_start = today - timedelta(days=today.weekday())
    badges = []
    for key, name, metric, value, target, description in [
        ("first_day", "First voyage", "active_days", len(days), 1, "Record learning on your first day."),
        ("streak_3", "Momentum", "longest_streak", longest, 3, "Study on three consecutive calendar days."),
        ("streak_7", "Steady navigator", "longest_streak", longest, 7, "Study on seven consecutive calendar days."),
        ("streak_30", "Deep commitment", "longest_streak", longest, 30, "Study on thirty consecutive calendar days."),
        ("active_30", "Thirty days of growth", "active_days", len(days), 30, "Record learning on thirty distinct days."),
        ("active_100", "Century voyage", "active_days", len(days), 100, "Record learning on one hundred distinct days."),
    ]:
        badges.append({"id": key, "name": name, "description": description, "metric": metric,
                       "progress": min(value, target), "target": target, "earned": value >= target})
    return {"streak": streak, "longest_streak": longest, "today_active": today in active,
            "active_days": len(days), "attempts": sum(a.values()), "formative_sessions": sum(f.values()),
            "week_active_days": sum(week_start <= d <= today for d in days),
            "calendar": [{"date": (today-timedelta(days=i)).isoformat(),
                          "attempts": a.get(today-timedelta(days=i), 0),
                          "formative": f.get(today-timedelta(days=i), 0),
                          "active": today-timedelta(days=i) in active} for i in range(83,-1,-1)],
            "milestones": [b["name"] for b in badges if b["earned"]], "consistency_badges": badges,
            "as_of": today.isoformat()}
