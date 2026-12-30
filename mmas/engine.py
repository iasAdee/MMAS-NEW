"""Business logic engines: stock ledger, 14-check warning score, Section 10 targets, weather & intelligent meal planner."""

from __future__ import annotations

import json
import urllib.request
from typing import Any

from .db import DAILY_MESS_RATE, get_conn
from .security import add_days, now_utc_iso, snap_to_monday, today_iso, week_monday_iso


def compute_stock_ledger(station_id: str, as_of_date: str | None = None) -> list[dict[str, Any]]:
    conn = get_conn()
    st = conn.execute("SELECT personnel_count FROM stations WHERE id = ?", (station_id,)).fetchone()
    headcount = int(st["personnel_count"]) if st else 40

    items = conn.execute("SELECT * FROM food_items ORDER BY is_bulk_ration DESC, name ASC").fetchall()
    base_map = {r["item_id"]: float(r["opening_qty"]) for r in conn.execute("SELECT item_id, opening_qty FROM stock_baseline WHERE station_id = ?", (station_id,)).fetchall()}
    if as_of_date:
        del_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty_weighed) as t FROM ration_deliveries WHERE station_id = ? AND date <= ? GROUP BY item_id", (station_id, as_of_date)).fetchall()}
        pur_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty) as t FROM purchases WHERE station_id = ? AND date <= ? GROUP BY item_id", (station_id, as_of_date)).fetchall()}
        usage_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty_used) as t FROM stock_usage_logs WHERE station_id = ? AND date <= ? GROUP BY item_id", (station_id, as_of_date)).fetchall()}
        waste_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty) as t FROM waste_logs WHERE station_id = ? AND date <= ? GROUP BY item_id", (station_id, as_of_date)).fetchall()}
    else:
        del_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty_weighed) as t FROM ration_deliveries WHERE station_id = ? GROUP BY item_id", (station_id,)).fetchall()}
        pur_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty) as t FROM purchases WHERE station_id = ? GROUP BY item_id", (station_id,)).fetchall()}
        usage_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty_used) as t FROM stock_usage_logs WHERE station_id = ? GROUP BY item_id", (station_id,)).fetchall()}
        waste_map = {r["item_id"]: float(r["t"] or 0) for r in conn.execute("SELECT item_id, SUM(qty) as t FROM waste_logs WHERE station_id = ? GROUP BY item_id", (station_id,)).fetchall()}

    # If a week end date is requested, compute norm variance on daily average across 7 days vs daily_need
    out: list[dict[str, Any]] = []
    for item in items:
        iid = item["id"]
        opening = base_map.get(iid, 0.0)
        deliveries = del_map.get(iid, 0.0)
        purchases = pur_map.get(iid, 0.0)
        food_used = round(usage_map.get(iid, 0.0), 2)
        waste = waste_map.get(iid, 0.0)
        remaining = max(0.0, round(opening + deliveries + purchases - food_used - waste, 2))
        daily_need = max(0.1, round(headcount * float(item["daily_norm_per_person"]), 2))
        days_of_cover = round(remaining / daily_need, 1)
        std_price = float(item["standard_price"])
        stock_value = round(remaining * std_price, 2)

        if days_of_cover < 2:
            status, label = "low", "Low - reorder now"
        elif days_of_cover < 4:
            status, label = "amber", "Getting low"
        else:
            status, label = "enough", "Enough"

        avg_daily_used = food_used / 7.0 if as_of_date else food_used
        norm_var = round(((avg_daily_used - daily_need) / daily_need) * 100, 1) if food_used > 0 else 0.0
        out.append({
            "item_id": iid,
            "name": item["name"],
            "unit": item["unit"],
            "category": item["category"],
            "standard_price": std_price,
            "opening_qty": round(opening, 2),
            "deliveries_qty": round(deliveries, 2),
            "purchases_qty": round(purchases, 2),
            "food_used_qty": food_used,
            "waste_qty": round(waste, 2),
            "remaining_qty": remaining,
            "stock_value": stock_value,
            "daily_need": daily_need,
            "days_of_cover": days_of_cover,
            "status": status,
            "label": label,
            "is_bulk_ration": bool(item["is_bulk_ration"]),
            "norm_variance_pct": norm_var,
        })
    return out


def compute_station_budget(station_id: str, week_start: str | None = None) -> dict[str, Any]:
    conn = get_conn()
    st = conn.execute("SELECT opening_cash_balance FROM stations WHERE id = ?", (station_id,)).fetchone()
    base_opening = float(st["opening_cash_balance"]) if st else 14500.0

    if week_start:
        wk = snap_to_monday(week_start)
        wk_end = add_days(wk, 6)
        prior_funds = float(conn.execute("SELECT COALESCE(SUM(released_amount), 0) FROM fund_releases WHERE station_id = ? AND week_start < ?", (station_id, wk)).fetchone()[0] or 0)
        prior_purchases = float(conn.execute("SELECT COALESCE(SUM(total_amount), 0) FROM purchases WHERE station_id = ? AND date < ?", (station_id, wk)).fetchone()[0] or 0)
        opening_balance = round(base_opening + prior_funds - prior_purchases, 2)
        funds_allocated = float(conn.execute("SELECT COALESCE(SUM(released_amount), 0) FROM fund_releases WHERE station_id = ? AND week_start = ?", (station_id, wk)).fetchone()[0] or 0)
        total_purchases = float(conn.execute("SELECT COALESCE(SUM(total_amount), 0) FROM purchases WHERE station_id = ? AND date BETWEEN ? AND ?", (station_id, wk, wk_end)).fetchone()[0] or 0)
        meal_stock_cost = float(conn.execute("SELECT COALESCE(SUM(total_cost), 0) FROM stock_usage_logs WHERE station_id = ? AND date BETWEEN ? AND ?", (station_id, wk, wk_end)).fetchone()[0] or 0)
        ledger = compute_stock_ledger(station_id, as_of_date=wk_end)
    else:
        opening_balance = base_opening
        funds_allocated = float(conn.execute("SELECT COALESCE(SUM(released_amount), 0) FROM fund_releases WHERE station_id = ?", (station_id,)).fetchone()[0] or 0)
        total_purchases = float(conn.execute("SELECT COALESCE(SUM(total_amount), 0) FROM purchases WHERE station_id = ?", (station_id,)).fetchone()[0] or 0)
        meal_stock_cost = float(conn.execute("SELECT COALESCE(SUM(total_cost), 0) FROM stock_usage_logs WHERE station_id = ?", (station_id,)).fetchone()[0] or 0)
        ledger = compute_stock_ledger(station_id)

    total_allocated = round(opening_balance + funds_allocated, 2)
    remaining_budget = round(total_allocated - total_purchases, 2)
    current_stock_value = round(sum(float(x["stock_value"]) for x in ledger), 2)
    bulk_stock_value = round(sum(float(x["stock_value"]) for x in ledger if x["is_bulk_ration"]), 2)
    return {
        "station_id": station_id,
        "week_start": snap_to_monday(week_start) if week_start else None,
        "opening_balance": round(opening_balance, 2),
        "funds_allocated": round(funds_allocated, 2),
        "total_allocated": total_allocated,
        "total_purchases": round(total_purchases, 2),
        "remaining_budget": remaining_budget,
        "meal_stock_cost": round(meal_stock_cost, 2),
        "current_stock_value": current_stock_value,
        "bulk_stock_value": bulk_stock_value,
    }


def compute_warning_score(station_id: str, week_start: str | None = None) -> dict[str, Any]:
    conn = get_conn()
    wk = snap_to_monday(week_start) if week_start else None
    wk_end = add_days(wk, 6) if wk else None
    st = conn.execute("SELECT id, name, short_name FROM stations WHERE id = ?", (station_id,)).fetchone()
    if wk and wk_end:
        purchases = conn.execute("SELECT * FROM purchases WHERE station_id = ? AND date BETWEEN ? AND ?", (station_id, wk, wk_end)).fetchall()
        deliveries = conn.execute("SELECT * FROM ration_deliveries WHERE station_id = ? AND date BETWEEN ? AND ?", (station_id, wk, wk_end)).fetchall()
        meal_logs = conn.execute("SELECT * FROM meal_logs WHERE station_id = ? AND date BETWEEN ? AND ?", (station_id, wk, wk_end)).fetchall()
        counts = conn.execute("SELECT * FROM sunday_counts WHERE station_id = ? AND week_start = ?", (station_id, wk)).fetchall()
        feedback = conn.execute("SELECT rating FROM meal_feedback WHERE station_id = ? AND date BETWEEN ? AND ?", (station_id, wk, wk_end)).fetchall()
        sync_flags = conn.execute("SELECT is_late, is_future_clock, status FROM sync_logs WHERE station_id = ? AND substr(received_at, 1, 10) BETWEEN ? AND ?", (station_id, wk, wk_end)).fetchall()
        # Use weekly consumption strictly within wk..wk_end for Check 9
        stock = compute_stock_ledger(station_id, as_of_date=wk_end)
        week_usage_map = {
            r["item_id"]: float(r["t"] or 0)
            for r in conn.execute("SELECT item_id, SUM(qty_used) as t FROM stock_usage_logs WHERE station_id = ? AND date BETWEEN ? AND ? GROUP BY item_id", (station_id, wk, wk_end)).fetchall()
        }
        has_any_activity = bool(purchases or deliveries or meal_logs or counts or feedback or sync_flags)
    else:
        purchases = conn.execute("SELECT * FROM purchases WHERE station_id = ?", (station_id,)).fetchall()
        deliveries = conn.execute("SELECT * FROM ration_deliveries WHERE station_id = ?", (station_id,)).fetchall()
        meal_logs = conn.execute("SELECT * FROM meal_logs WHERE station_id = ?", (station_id,)).fetchall()
        counts = conn.execute("SELECT * FROM sunday_counts WHERE station_id = ? ORDER BY week_start DESC", (station_id,)).fetchall()
        feedback = conn.execute("SELECT rating FROM meal_feedback WHERE station_id = ?", (station_id,)).fetchall()
        sync_flags = conn.execute("SELECT is_late, is_future_clock, status FROM sync_logs WHERE station_id = ?", (station_id,)).fetchall()
        stock = compute_stock_ledger(station_id)
        week_usage_map = {}
        has_any_activity = True

    checks: list[dict[str, Any]] = []

    def add_check(cid: int, label: str, weight: int, ratio: float, reason: str) -> None:
        r = max(0.0, min(1.0, float(ratio)))
        checks.append({"id": cid, "label": label, "weight": weight, "ratio": round(r, 3), "points": round(r * weight), "reason": reason})

    bad_meals = [m for m in meal_logs if m["people_present"] > 0 and abs(m["people_served"] - m["people_present"]) / m["people_present"] > 0.15]
    r1 = len(bad_meals) / len(meal_logs) if meal_logs else 0
    add_check(1, "Meals served vs people present", 10, r1, f"{len(bad_meals)} meal log(s) differed >15% from present headcount" if r1 > 0 else "Served counts align with attendance")

    overpriced = [p for p in purchases if p["usual_price"] > 0 and (p["unit_price"] - p["usual_price"]) / p["usual_price"] > 0.25]
    over_pct = round(len(overpriced) / len(purchases) * 100) if purchases else 0
    r2 = (len(overpriced) / max(1, len(purchases))) * 1.4 if purchases else 0
    add_check(2, "Purchase prices >25% above usual", 12, r2, f"{over_pct}% of purchases priced over 25% above normal price" if overpriced else "Prices within normal local band")

    max_short = max((float(d["shortage_pct"] or 0) for d in deliveries), default=0.0)
    r3 = max_short / 7.5 if max_short > 1 else 0
    add_check(3, "Ration weighed shortage >1%", 12, r3, f"Ration weighed was {max_short:.1f}% below what was sent" if max_short > 1 else "Deliveries matched delivery notes within 1%")

    repeated = [p for p in purchases if p["is_repeated_flag"] == 1]
    r4 = (0.7 + len(repeated) * 0.15) if repeated else 0
    add_check(4, "Repeated or near-duplicate bills", 9, r4, f"{len(repeated)} purchase record(s) look like repeated bills" if repeated else "No duplicate bill patterns detected")

    no_bill = [p for p in purchases if p["weak_proof"] == 1]
    nb_ratio = len(no_bill) / len(purchases) if purchases else 0
    r5 = nb_ratio * 1.8 if nb_ratio > 0.15 else 0
    add_check(5, "No-bill voucher share", 8, r5, f"{round(nb_ratio * 100)}% of purchases used weak-proof no-bill vouchers" if r5 > 0 else "Bill proof coverage meets norm")

    cash_pct = abs(float(counts[0]["cash_diff_pct"])) if counts else 0.0
    r6 = cash_pct / 8.0 if cash_pct > 1 else 0
    add_check(6, "Cash count difference >1%", 9, r6, f"Weekly count differs from books by cash {cash_pct:.1f}%" if cash_pct > 1 else "Cash count matches ledger within 1%")

    stock_pct = abs(float(counts[0]["stock_diff_pct"])) if counts else 0.0
    r7 = stock_pct / 7.0 if stock_pct > 2 else 0
    add_check(7, "Stock count difference >2%", 8, r7, f"Weekly stock differs from books by {stock_pct:.1f}%" if stock_pct > 2 else "Stock count matches ledger within 2%")

    total_spend = sum(float(p["total_amount"]) for p in purchases)
    by_shop: dict[int, float] = {}
    for p in purchases:
        by_shop[p["supplier_id"]] = by_shop.get(p["supplier_id"], 0.0) + float(p["total_amount"])
    top_share = (max(by_shop.values()) / total_spend) if total_spend > 0 and by_shop else 0.0
    r8 = (top_share - 0.5) * 2.0 if (len(purchases) >= 3 and top_share > 0.7) else 0
    add_check(8, "Single-shop concentration", 6, r8, f"One supplier accounts for {round(top_share * 100)}% of spending" if r8 > 0 else "Spending distributed across suppliers")

    if wk and not week_usage_map:
        max_norm = 0.0
    else:
        max_norm = max(
            (
                ((week_usage_map.get(i["item_id"], 0.0) / 7.0) - i["daily_need"]) / i["daily_need"] * 100
                if (wk and week_usage_map.get(i["item_id"], 0.0) > 0 and i["daily_need"] > 0)
                else (float(i["norm_variance_pct"]) if not wk else 0.0)
                for i in stock
            ),
            default=0.0,
        )
    r9 = min(1.0, (max_norm - 25.0) / 40.0) if max_norm > 25 else 0
    add_check(9, "Food used per meal vs norm", 5, r9, f"Peak staple usage is +{max_norm:.1f}% above daily norm" if r9 > 0 else "Consumption within daily norm")

    devs = [m for m in meal_logs if m["served_as_planned"] == 0]
    r10 = len(devs) / len(meal_logs) if meal_logs else 0
    add_check(10, "Menu deviations from plan", 4, r10, f"{len(devs)} logged meal(s) differed from approved menu" if r10 > 0 else "Meals served as approved")

    reused = [m for m in meal_logs if m["photo_reused_flag"] == 1]
    r11 = 1.0 if reused else 0.0
    add_check(11, "Photo reuse detected", 5, r11, f"{len(reused)} meal photo(s) matched an earlier upload fingerprint" if r11 > 0 else "No duplicate photo fingerprints")

    if len(feedback) >= 5:
        avg_r = sum(int(f["rating"]) for f in feedback) / len(feedback)
        r12 = (3.0 - avg_r) / 1.5 if avg_r < 3.0 else 0
        reason12 = f"Average rating {avg_r:.1f}/5 across {len(feedback)} responses" if r12 > 0 else f"Healthy average rating ({avg_r:.1f}/5)"
    else:
        r12 = 0.0
        reason12 = "Below 5 ratings threshold (hidden)"
    add_check(12, "Low anonymous meal ratings", 4, r12, reason12)

    bad_syncs = [s for s in sync_flags if s["is_late"] == 1 or s["is_future_clock"] == 1]
    r13 = (0.5 + len(bad_syncs) * 0.25) if bad_syncs else 0
    add_check(13, "Late uploads or future clock", 4, r13, f"{len(bad_syncs)} offline entry flagged for delay or clock skew" if r13 > 0 else "Sync timestamps within signal threshold")

    missed = [c for c in counts if c["on_time"] == 0]
    if wk and not has_any_activity:
        r14 = 0.0
        reason14 = "Week in progress — no activity logged yet"
    elif not counts:
        r14 = 0.5 if (wk is None or wk < snap_to_monday(today_iso())) else 0.0
        reason14 = "Sunday count pending" if r14 > 0 else "Week in progress — Sunday count due end of week"
    elif missed:
        r14 = 0.75
        reason14 = "Sunday cash/stock count was submitted late"
    else:
        r14 = 0.0
        reason14 = "Sunday counts completed on time"
    add_check(14, "Late/missed weekly count", 4, r14, reason14)

    score = sum(c["points"] for c in checks)
    level = "High" if score >= 22 else ("Medium" if score >= 9 else "Low")
    top_reasons = sorted([c for c in checks if c["points"] > 0], key=lambda x: x["points"], reverse=True)

    return {
        "station_id": st["id"],
        "station_name": st["name"],
        "short_name": st["short_name"],
        "week_start": wk,
        "score": score,
        "level": level,
        "checks": checks,
        "top_reasons": top_reasons,
    }


def compute_all_warning_scores(week_start: str | None = None) -> list[dict[str, Any]]:
    conn = get_conn()
    ids = [r["id"] for r in conn.execute("SELECT id FROM stations ORDER BY id ASC").fetchall()]
    return [compute_warning_score(sid, week_start=week_start) for sid in ids]


def compute_targets_and_report(week_start: str | None = None) -> dict[str, Any]:
    conn = get_conn()
    stations = conn.execute("SELECT * FROM stations ORDER BY id ASC").fetchall()
    wk = snap_to_monday(week_start) if week_start else week_monday_iso()
    wk_end = add_days(wk, 6)

    counts = conn.execute("SELECT on_time FROM sunday_counts WHERE week_start = ?", (wk,)).fetchall()
    t1 = round(sum(1 for c in counts if c["on_time"] == 1) / max(1, len(stations)) * 100, 1)

    funds = conn.execute("SELECT person_days, daily_rate, suggested_amount FROM fund_releases WHERE week_start = ?", (wk,)).fetchall()
    t2 = round(sum(1 for f in funds if f["person_days"] > 0 and f["suggested_amount"] == f["person_days"] * f["daily_rate"]) / max(1, len(funds)) * 100, 1) if funds else 0.0

    dels = conn.execute("SELECT checker_1, checker_2 FROM ration_deliveries WHERE date BETWEEN ? AND ?", (wk, wk_end)).fetchall()
    t3 = round(sum(1 for d in dels if d["checker_1"] and d["checker_2"] and d["checker_1"] != d["checker_2"]) / max(1, len(dels)) * 100, 1) if dels else 0.0

    purs = conn.execute("SELECT weak_proof FROM purchases WHERE date BETWEEN ? AND ?", (wk, wk_end)).fetchall()
    t4 = round(sum(1 for p in purs if p["weak_proof"] == 0) / max(1, len(purs)) * 100, 1) if purs else 0.0

    finds = conn.execute("SELECT responsible_person, deadline, status FROM audit_findings WHERE week_start = ? OR (week_start IS NULL AND substr(created_at,1,10) BETWEEN ? AND ?)", (wk, wk, wk_end)).fetchall()
    t5 = round(sum(1 for f in finds if f["responsible_person"] and f["deadline"]) / max(1, len(finds)) * 100, 1) if finds else 100.0

    visits_wk = conn.execute("SELECT status FROM audit_visits WHERE week_start = ? OR (week_start IS NULL AND visit_date BETWEEN ? AND ?)", (wk, wk, wk_end)).fetchall()

    targets = [
        {"id": "weekly_checks", "label": "Weekly checks completed on time", "actual": t1, "goal": ">= 95%", "met": t1 >= 95},
        {"id": "funds_linked", "label": "Funds linked to approved attendance", "actual": t2, "goal": "100%", "met": len(funds) > 0 and t2 >= 100},
        {"id": "ration_checked", "label": "Ration checked on receipt", "actual": t3, "goal": ">= 95%", "met": len(dels) > 0 and t3 >= 95},
        {"id": "purchases_billed", "label": "Purchases with a bill", "actual": t4, "goal": ">= 95%", "met": len(purs) > 0 and t4 >= 95},
        {"id": "audit_assigned", "label": "Audit problems assigned", "actual": t5, "goal": "100%", "met": t5 >= 100},
    ]

    score_map = {s["station_id"]: s for s in compute_all_warning_scores(week_start=wk)}
    station_rows = []
    tot_funds = 0.0
    tot_spent = 0.0
    tot_pd = 0
    tot_stock_val = 0.0
    for s in stations:
        sid = s["id"]
        spent = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, wk, wk_end)).fetchone()[0])
        approved = float(conn.execute("SELECT COALESCE(SUM(released_amount),0) FROM fund_releases WHERE station_id = ? AND week_start = ?", (sid, wk)).fetchone()[0])
        meals_served = int(conn.execute("SELECT COALESCE(SUM(people_served),0) FROM meal_logs WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, wk, wk_end)).fetchone()[0])
        att_pd = int(conn.execute(
            """
            SELECT COUNT(*) FROM attendance_records ar
            LEFT JOIN attendance_locks al ON al.station_id = ar.station_id AND al.date = ar.date
            WHERE ar.station_id = ? AND ar.is_current = 1 AND ar.date BETWEEN ? AND ?
              AND (ar.status = 'Present' OR (ar.status = 'Temporary duty' AND COALESCE(al.count_temp_duty, 1) = 1))
            """,
            (sid, wk, wk_end),
        ).fetchone()[0])
        att_days = int(conn.execute("SELECT COUNT(DISTINCT date) FROM attendance_locks WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, wk, wk_end)).fetchone()[0])
        fb = conn.execute("SELECT rating FROM meal_feedback WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, wk, wk_end)).fetchall()
        avg_r = round(sum(int(r["rating"]) for r in fb) / len(fb), 1) if len(fb) >= 5 else None
        meal_cost = float(conn.execute("SELECT COALESCE(SUM(total_cost),0) FROM stock_usage_logs WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, wk, wk_end)).fetchone()[0])
        cost_per_meal = round(meal_cost / meals_served) if meals_served > 0 else 0
        stk_val = round(sum(float(x["stock_value"]) for x in compute_stock_ledger(sid, as_of_date=wk_end)), 2)
        sc = score_map[sid]
        tot_funds += approved
        tot_spent += spent
        tot_pd += att_pd
        tot_stock_val += stk_val
        station_rows.append({
            "station_id": sid,
            "station_name": s["name"],
            "short_name": s["short_name"],
            "province": s["province"],
            "personnel_count": s["personnel_count"],
            "attendance_days": att_days,
            "attendance_person_days": att_pd,
            "meals_logged_month": meals_served,
            "meals_served_week": meals_served,
            "funds_approved_week": approved,
            "total_spent": spent,
            "meal_stock_cost": round(meal_cost, 2),
            "closing_stock_value": stk_val,
            "cost_per_meal": cost_per_meal,
            "avg_rating": avg_r,
            "rating_count": len(fb),
            "warning_score": sc["score"],
            "warning_level": sc["level"],
        })

    pending_conflicts = int(conn.execute("SELECT COUNT(*) FROM sync_logs WHERE status = 'flagged' AND substr(received_at,1,10) BETWEEN ? AND ?", (wk, wk_end)).fetchone()[0])
    week_has_data = bool(counts or funds or purs or dels or tot_pd > 0)
    return {
        "week_start": wk,
        "week_end": wk_end,
        "week_has_data": week_has_data,
        "targets": targets,
        "stations": station_rows,
        "summary": {
            "total_funds_allocated": round(tot_funds, 2),
            "total_spent": round(tot_spent, 2),
            "total_stock_value": round(tot_stock_val, 2),
            "total_person_days": tot_pd,
            "sunday_counts_done": len(counts),
            "findings_raised": len(finds),
            "findings_resolved": sum(1 for f in finds if f["status"] == "closed"),
            "visits_completed": sum(1 for v in visits_wk if v["status"] == "completed"),
            "visits_scheduled": sum(1 for v in visits_wk if v["status"] == "scheduled"),
        },
        "pending_conflicts": pending_conflicts,
        "generated_at": now_utc_iso(),
    }


def get_station_weather(station_id: str, override_mode: str = "normal") -> dict[str, Any]:
    conn = get_conn()
    st = conn.execute("SELECT lat, lon, elevation_m, is_coastal, avg_temp_dec, humidity_dec FROM stations WHERE id = ?", (station_id,)).fetchone()
    if override_mode == "cold_snap":
        return {"temp_c": 2, "humidity": 54, "precip_mm": 4.2, "condition": "Cold Snap / Freezing", "season": "winter", "source": "simulated_override", "advisory": "Thermogenic warming meals, broths, and hot tea prioritized (+200 kcal).", "calorie_adjustment": 200}
    if override_mode == "heatwave":
        return {"temp_c": 42, "humidity": 28, "precip_mm": 0, "condition": "Severe Heatwave", "season": "summer", "source": "simulated_override", "advisory": "Cooling hydration meals (raita, lassi, khichri, gourds) prioritized (-100 kcal).", "calorie_adjustment": -100}
    if override_mode == "monsoon":
        return {"temp_c": 29, "humidity": 86, "precip_mm": 24, "condition": "Heavy Monsoon Rain", "season": "monsoon", "source": "simulated_override", "advisory": "Freshly cooked, low-spoilage comfort dishes prioritized.", "calorie_adjustment": 0}
    if override_mode == "humid_coastal":
        return {"temp_c": 32, "humidity": 82, "precip_mm": 2, "condition": "Humid Coastal Breeze", "season": "summer", "source": "simulated_override", "advisory": "Lighter electrolyte-balanced meals and coastal fish enabled.", "calorie_adjustment": -50}

    # SSRF-safe fixed allowlisted host (Open-Meteo public API) with 2s timeout + offline fallback
    try:
        lat = f"{float(st['lat']):.2f}"
        lon = f"{float(st['lon']):.2f}"
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation&timezone=Asia%2FKarachi"
        req = urllib.request.Request(url, headers={"User-Agent": "MMAS-Python/1.0"})
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            if resp.status == 200:
                cur = json.loads(resp.read().decode("utf-8")).get("current") or {}
                if isinstance(cur.get("temperature_2m"), (int, float)):
                    temp = round(float(cur["temperature_2m"]))
                    hum = round(float(cur.get("relative_humidity_2m", st["humidity_dec"])))
                    prec = float(cur.get("precipitation", 0))
                    season = "winter" if temp <= 13 else ("summer" if temp >= 32 else ("monsoon" if prec > 8 else "autumn"))
                    cond = "Rain / Overcast" if prec > 5 else ("Cold & Crisp" if temp <= 5 else ("Cool & Clear" if temp <= 15 else ("Hot & Dry" if temp >= 34 else "Pleasant & Clear")))
                    adj = 200 if temp <= 5 else (100 if temp <= 12 else (-100 if temp >= 35 else 0))
                    adv = f"Cold weather ({temp}°C) — warming broths, iron-rich mains & hot tea prioritized (+{adj} kcal)." if adj > 0 else (f"Hot weather ({temp}°C) — light hydration-focused meals prioritized ({adj} kcal)." if adj < 0 else f"Moderate weather ({temp}°C, {hum}% RH) — balanced seasonal rotation recommended.")
                    return {"temp_c": temp, "humidity": hum, "precip_mm": prec, "condition": cond, "season": season, "source": "open_meteo_live", "advisory": adv, "calorie_adjustment": adj}
    except Exception:
        pass

    temp = round(float(st["avg_temp_dec"]))
    hum = round(float(st["humidity_dec"]))
    adj = 200 if temp <= 5 else (100 if temp <= 12 else (-100 if temp >= 35 else 0))
    cond = "Alpine Cold" if temp <= 5 else ("Cool Winter" if temp <= 14 else ("Mild & Humid Coastal" if st["is_coastal"] else "Dry & Pleasant"))
    adv = f"Regional winter profile ({temp}°C, {st['elevation_m']}m elev.) — warming meals recommended (+{adj} kcal)." if adj > 0 else f"Regional profile ({temp}°C, {hum}% RH) — seasonal balance with local staples."
    return {"temp_c": temp, "humidity": hum, "precip_mm": 0, "condition": cond, "season": "winter", "source": "climate_profile", "advisory": adv, "calorie_adjustment": adj}


DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
LOC_MULT = {"none": 0.0, "low": 0.4, "balanced": 1.0, "high": 1.6, "most": 2.3}


def generate_weekly_menu(params: dict[str, Any]) -> dict[str, Any]:
    conn = get_conn()
    station_id = params.get("station_id", "S01")
    raw_wk = params.get("week_start") or week_monday_iso()
    try:
        week_start = snap_to_monday(str(raw_wk))
    except Exception:
        week_start = week_monday_iso()
    target_calories = max(1800, min(4500, int(params.get("target_calories", 2800))))
    budget_per_day = max(250, min(1200, float(params.get("budget_per_day", 450))))
    loc_imp = params.get("location_importance", "balanced")
    activity = params.get("activity_profile", "standard")
    weather_mode = params.get("weather_mode", "normal")
    exclude_beef = bool(params.get("exclude_beef", False))
    exclude_mutton = bool(params.get("exclude_mutton", False))
    excluded_allergens = set(params.get("excluded_allergens") or [])

    st_row = conn.execute("SELECT * FROM stations WHERE id = ?", (station_id,)).fetchone()
    st = dict(st_row)
    weather = get_station_weather(station_id, weather_mode)
    stock_map = {r["item_id"]: r for r in compute_stock_ledger(station_id, as_of_date=add_days(week_start, 6))}
    loc_mult = LOC_MULT.get(loc_imp, 1.0)

    target_meal = {"breakfast": target_calories * 0.25, "lunch": target_calories * 0.40, "dinner": target_calories * 0.35}
    budget_meal = {"breakfast": budget_per_day * 0.24, "lunch": budget_per_day * 0.39, "dinner": budget_per_day * 0.37}

    raw_dishes = conn.execute("SELECT * FROM dishes").fetchall()
    scored_by_type: dict[str, list[dict[str, Any]]] = {"breakfast": [], "lunch": [], "dinner": []}

    for d in raw_dishes:
        regions = json.loads(d["regions_json"])
        seasons = json.loads(d["seasons_json"])
        w_tags = json.loads(d["weather_tags_json"])
        allergens = json.loads(d["allergens_json"])
        ingredients = json.loads(d["ingredients_json"])

        if d["coastal_only"] == 1 and st["is_coastal"] == 0:
            continue
        if "all" not in seasons and weather["season"] not in seasons:
            continue
        if activity == "vegetarian" and d["vegetarian"] == 0:
            continue
        if exclude_beef and d["main_protein_key"] == "beef":
            continue
        if exclude_mutton and d["main_protein_key"] == "mutton":
            continue
        if excluded_allergens.intersection(allergens):
            continue

        mt = d["meal_type"]
        cost_rs = round(float(d["cost_rs"]) * float(st["price_index"]))

        cal_diff = abs(float(d["calories"]) - target_meal[mt]) / target_meal[mt]
        cal_score = max(0.0, 25.0 - cal_diff * 42.0)

        clim_score = 10.0
        if weather["temp_c"] <= 12 and "cold_warming" in w_tags:
            clim_score += 12
        elif weather["temp_c"] >= 30 and "heat_cooling" in w_tags:
            clim_score += 12
        elif weather["precip_mm"] > 5 and "rain_comfort" in w_tags:
            clim_score += 12
        elif weather["humidity"] >= 72 and "humid_light" in w_tags:
            clim_score += 12
        elif "balanced" in w_tags:
            clim_score += 6
        clim_score = min(22.0, clim_score)

        loc_base = 20.0 if (d["coastal_only"] == 1 and st["is_coastal"] == 1) else (13.0 if "all" in regions else (20.0 if st["region"] in regions else 6.0))
        b_diff = (cost_rs - budget_meal[mt]) / budget_meal[mt]
        bud_score = 18.0 if b_diff <= 0 else max(0.0, 18.0 - b_diff * 28.0)

        nut_score = 9.0
        if activity in ("high_protein", "high_exertion"):
            nut_score += min(6.0, float(d["protein_g"]) / 8.0)
        elif activity == "low_sodium":
            nut_score += 6.0 if d["sodium_mg"] <= 550 else (2.0 if d["sodium_mg"] <= 700 else -2.0)
        elif activity == "light_office":
            nut_score += 5.0 if d["fiber_g"] >= 10 else 2.0
        else:
            nut_score += (3.0 if d["protein_g"] >= 20 else 1.0) + (3.0 if d["fiber_g"] >= 8 else 1.0)
        nut_score = max(0.0, min(15.0, nut_score))

        stk_score = 0.0
        for ing in ingredients:
            sr = stock_map.get(ing["item_id"])
            if sr and sr["is_bulk_ration"]:
                if sr["status"] == "enough":
                    stk_score += 2.5
                elif sr["status"] == "low":
                    stk_score -= 3.0
        stk_score = max(-6.0, min(8.0, stk_score))

        raw_total = round(cal_score + clim_score + (loc_base * loc_mult) * 0.7 + bud_score + nut_score + stk_score, 1)
        scored_by_type[mt].append({
            "id": d["id"],
            "name": d["name"],
            "meal_type": mt,
            "main_protein_key": d["main_protein_key"],
            "calories": int(d["calories"]),
            "protein_g": float(d["protein_g"]),
            "carbs_g": float(d["carbs_g"]),
            "fat_g": float(d["fat_g"]),
            "fiber_g": float(d["fiber_g"]),
            "iron_mg": float(d["iron_mg"]),
            "sodium_mg": float(d["sodium_mg"]),
            "cost_rs": cost_rs,
            "nutrition_note": d["nutrition_note"],
            "ingredients": ingredients,
            "factor_scores": {
                "climate": round((clim_score / 22.0) * 100),
                "location": round((loc_base / 20.0) * 100),
                "calories": round((cal_score / 25.0) * 100),
                "budget": round((bud_score / 18.0) * 100),
                "nutrition": round((nut_score / 15.0) * 100),
                "stock": round(max(10.0, min(100.0, 60.0 + stk_score * 5.0))),
            },
            "_raw": raw_total,
        })

    for mt in scored_by_type:
        scored_by_type[mt].sort(key=lambda x: x["_raw"], reverse=True)

    used_counts: dict[str, int] = {}

    def pick_best(pool: list[dict[str, Any]], prev_key: str, prev_id: str, rem_budget: float) -> dict[str, Any]:
        cands = [x for x in pool if x["id"] != prev_id and (not prev_key or x["main_protein_key"] != prev_key)] or pool
        best = cands[0]
        best_adj = -1e9
        for x in cands:
            rep = used_counts.get(x["id"], 0) * 12.0
            bpen = (x["cost_rs"] - rem_budget) * 0.2 if x["cost_rs"] > rem_budget + 30 else 0.0
            adj = x["_raw"] - rep - bpen
            if adj > best_adj:
                best_adj, best = adj, x
        used_counts[best["id"]] = used_counts.get(best["id"], 0) + 1
        return best

    meat_keys = {"chicken", "mutton", "beef", "fish"}
    require_daily_meat = activity != "vegetarian"

    plan: dict[str, dict[str, dict[str, Any]]] = {}
    prev_b, prev_l_key, prev_d_key = "", "", ""
    for day in DAYS:
        b = pick_best(scored_by_type["breakfast"], "", prev_b, budget_meal["breakfast"])
        l = pick_best(scored_by_type["lunch"], prev_l_key, "", max(80.0, budget_per_day - b["cost_rs"]) * 0.52)
        dinner_pool = scored_by_type["dinner"]
        # Guarantee meat at least once per day in lunch or dinner (unless vegetarian profile)
        if require_daily_meat and l["main_protein_key"] not in meat_keys:
            meat_dinners = [x for x in dinner_pool if x["main_protein_key"] in meat_keys]
            if meat_dinners:
                dinner_pool = meat_dinners
        d = pick_best(dinner_pool, prev_d_key, "", max(80.0, budget_per_day - b["cost_rs"] - l["cost_rs"]))
        # Extra safeguard: if dinner still lacks meat (rare edge case) and lunch lacks meat, pick best meat lunch
        if require_daily_meat and l["main_protein_key"] not in meat_keys and d["main_protein_key"] not in meat_keys:
            meat_lunches = [x for x in scored_by_type["lunch"] if x["main_protein_key"] in meat_keys]
            if meat_lunches:
                l = pick_best(meat_lunches, prev_l_key, "", max(80.0, budget_per_day - b["cost_rs"]) * 0.55)
        plan[day] = {"breakfast": b, "lunch": l, "dinner": d}
        prev_b, prev_l_key, prev_d_key = b["id"], l["main_protein_key"], d["main_protein_key"]

    daily_totals = []
    ing_totals: dict[str, float] = {}
    for day in DAYS:
        m = plan[day]
        cal = m["breakfast"]["calories"] + m["lunch"]["calories"] + m["dinner"]["calories"]
        cost = m["breakfast"]["cost_rs"] + m["lunch"]["cost_rs"] + m["dinner"]["cost_rs"]
        prot = round(m["breakfast"]["protein_g"] + m["lunch"]["protein_g"] + m["dinner"]["protein_g"])
        carbs = round(m["breakfast"]["carbs_g"] + m["lunch"]["carbs_g"] + m["dinner"]["carbs_g"])
        fat = round(m["breakfast"]["fat_g"] + m["lunch"]["fat_g"] + m["dinner"]["fat_g"])
        fiber = round(m["breakfast"]["fiber_g"] + m["lunch"]["fiber_g"] + m["dinner"]["fiber_g"])
        iron = round(m["breakfast"]["iron_mg"] + m["lunch"]["iron_mg"] + m["dinner"]["iron_mg"], 1)
        sodium = round(m["breakfast"]["sodium_mg"] + m["lunch"]["sodium_mg"] + m["dinner"]["sodium_mg"])
        loc_fit = round((m["breakfast"]["factor_scores"]["location"] + m["lunch"]["factor_scores"]["location"] + m["dinner"]["factor_scores"]["location"]) / 3)
        has_meat = (m["lunch"]["main_protein_key"] in meat_keys) or (m["dinner"]["main_protein_key"] in meat_keys)
        daily_totals.append({
            "day": day, "calories": cal, "cost_rs": cost, "protein_g": prot, "carbs_g": carbs,
            "fat_g": fat, "fiber_g": fiber, "iron_mg": iron, "sodium_mg": sodium, "loc_fit": loc_fit,
            "has_meat": has_meat,
            "cal_within_12": abs(cal - target_calories) / target_calories <= 0.12,
        })
        for mt in ("breakfast", "lunch", "dinner"):
            for ing in m[mt]["ingredients"]:
                ing_totals[ing["item_id"]] = ing_totals.get(ing["item_id"], 0.0) + float(ing["qty_per_person"]) * int(st["personnel_count"])

    food_meta = {r["id"]: r for r in conn.execute("SELECT id, name, unit, standard_price FROM food_items").fetchall()}
    shopping_list = []
    for iid, needed in ing_totals.items():
        fm = food_meta.get(iid)
        sr = stock_map.get(iid)
        in_stock = float(sr["remaining_qty"]) if sr else 0.0
        to_order = max(0.0, round(needed - in_stock * 0.6, 1))
        est_cost = round(to_order * float(fm["standard_price"] if fm else 100) * float(st["price_index"]))
        shopping_list.append({
            "item_id": iid, "name": fm["name"] if fm else iid, "unit": fm["unit"] if fm else "kg",
            "weekly_needed": round(needed, 1), "in_stock": round(in_stock, 1), "to_order": to_order,
            "est_cost_rs": est_cost, "stock_status": sr["status"] if sr else "enough",
        })
    shopping_list.sort(key=lambda x: x["est_cost_rs"], reverse=True)

    avg_prot = round(sum(d["protein_g"] for d in daily_totals) / 7)
    avg_carbs = round(sum(d["carbs_g"] for d in daily_totals) / 7)
    avg_fat = round(sum(d["fat_g"] for d in daily_totals) / 7)
    macro_total = max(1, avg_prot * 4 + avg_carbs * 4 + avg_fat * 9)

    return {
        "station": st,
        "weather": weather,
        "week_start": week_start,
        "target_calories": target_calories,
        "budget_per_day": budget_per_day,
        "location_importance": loc_imp,
        "activity_profile": activity,
        "plan": plan,
        "daily_totals": daily_totals,
        "shopping_list": shopping_list,
        "alternatives": scored_by_type,
        "stats": {
            "avg_calories": round(sum(d["calories"] for d in daily_totals) / 7),
            "avg_cost": round(sum(d["cost_rs"] for d in daily_totals) / 7),
            "avg_protein_g": avg_prot,
            "avg_carbs_g": avg_carbs,
            "avg_fat_g": avg_fat,
            "avg_fiber_g": round(sum(d["fiber_g"] for d in daily_totals) / 7),
            "avg_iron_mg": round(sum(d["iron_mg"] for d in daily_totals) / 7, 1),
            "avg_sodium_mg": round(sum(d["sodium_mg"] for d in daily_totals) / 7),
            "location_fit_pct": round(sum(d["loc_fit"] for d in daily_totals) / 7),
            "macro_pct": {
                "protein": round((avg_prot * 4 / macro_total) * 100),
                "carbs": round((avg_carbs * 4 / macro_total) * 100),
                "fat": round((avg_fat * 9 / macro_total) * 100),
            },
            "total_shopping_cost_rs": sum(i["est_cost_rs"] for i in shopping_list),
            "days_within_tolerance": sum(1 for d in daily_totals if d["cal_within_12"]),
            "meat_days_count": sum(1 for d in daily_totals if d["has_meat"]),
            "excluded_coastal_note": "Fish dishes automatically excluded for inland station availability." if st["is_coastal"] == 0 else "Coastal station — fresh fish dishes enabled and regionally boosted.",
        },
    }
