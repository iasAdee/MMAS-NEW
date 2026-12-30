"""Pure Python 3.11 HTTP server & REST API for the Mess Management and Audit System (MMAS)."""

from __future__ import annotations

import datetime as dt
import json
import mimetypes
import os
import re
import traceback
from http.server import BaseHTTPRequestHandler
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from .db import DAILY_MESS_RATE, get_conn, log_audit_trail
from .engine import (
    compute_all_warning_scores,
    compute_station_budget,
    compute_stock_ledger,
    compute_targets_and_report,
    compute_warning_score,
    generate_weekly_menu,
    get_station_weather,
)
from .security import (
    ROLE_ALLOWED_VIEWS,
    ROLE_LABELS,
    add_days,
    csv_cell,
    current_week_monday_iso,
    is_safe_date,
    is_same_person,
    is_valid_phone,
    now_utc_iso,
    previous_week_monday_iso,
    sanitize_str,
    sha256_hex,
    sign_token,
    snap_to_monday,
    today_iso,
    verify_secret,
    verify_token,
    week_monday_iso,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.realpath(os.path.join(BASE_DIR, "static"))
MAX_BODY_BYTES = 6 * 1024 * 1024  # 6 MB cap (supports bill/meal photo uploads)
SIGNAL_DELAY_LIMITS = {"good": 24.0, "strong": 24.0, "weak": 72.0, "remote": 120.0, "offline": 120.0}
MEAL_TYPES = ("breakfast", "lunch", "dinner")
VALID_ATT_STATUS = ("Present", "On leave", "R&R", "Temporary duty", "Absent")
AWAY_REQUIRING_APPROVAL = ("On leave", "R&R", "Temporary duty")


def _parse_iso_utc(value: str) -> dt.datetime | None:
    try:
        s = value.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        return None


def _row_dict(row: Any) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def _rows_list(rows: list[Any]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]


def _get_station_menu_for_date(station_id: str, date_str: str) -> dict[str, Any]:
    conn = get_conn()
    d = dt.date.fromisoformat(date_str)
    day_abbr = d.strftime("%a")  # Mon..Sun
    monday = (d - dt.timedelta(days=d.weekday())).isoformat()
    row = conn.execute(
        "SELECT week_start, plan_json, status, approved_by FROM weekly_menus WHERE station_id = ? AND week_start = ? ORDER BY CASE status WHEN 'approved' THEN 0 ELSE 1 END LIMIT 1",
        (station_id, monday),
    ).fetchone()
    is_fallback = False
    if not row:
        is_fallback = True
        row = conn.execute(
            "SELECT week_start, plan_json, status, approved_by FROM weekly_menus WHERE station_id = ? AND status = 'approved' ORDER BY week_start DESC LIMIT 1",
            (station_id,),
        ).fetchone()
    if row:
        try:
            plan = json.loads(row["plan_json"])
            day_plan = plan.get(day_abbr) or plan.get("Mon") or {}
            return {
                "breakfast": (day_plan.get("breakfast") or {}).get("name", "Paratha + milk tea"),
                "lunch": (day_plan.get("lunch") or {}).get("name", "Daal chana + roti (2) + salad"),
                "dinner": (day_plan.get("dinner") or {}).get("name", "Egg curry + roti (2)"),
                "status": row["status"],
                "menu_week": row["week_start"],
                "approved_by": row["approved_by"],
                "is_fallback": is_fallback,
            }
        except Exception:
            pass
    return {
        "breakfast": "Paratha + milk tea",
        "lunch": "Daal chana + roti (2) + salad",
        "dinner": "Egg curry + roti (2)",
        "status": "default",
        "menu_week": None,
        "approved_by": None,
        "is_fallback": True,
    }


def _get_present_headcount_info(station_id: str, date_str: str) -> tuple[int, bool]:
    """Return exact (headcount, attendance_locked) strictly from attendance_records / personnel."""
    conn = get_conn()
    lock_row = conn.execute(
        "SELECT count_temp_duty FROM attendance_locks WHERE station_id = ? AND date = ?",
        (station_id, date_str),
    ).fetchone()
    if lock_row is not None:
        count_td = bool(lock_row["count_temp_duty"])
        allowed_statuses = ("Present", "Temporary duty") if count_td else ("Present",)
        placeholders = ",".join("?" for _ in allowed_statuses)
        cnt = conn.execute(
            f"SELECT COUNT(*) FROM attendance_records WHERE station_id = ? AND date = ? AND is_current = 1 AND status IN ({placeholders})",
            (station_id, date_str, *allowed_statuses),
        ).fetchone()[0]
        return int(cnt), True
    # Attendance not saved for this date yet — use the exact station roster count
    roster_cnt = conn.execute("SELECT COUNT(*) FROM personnel WHERE station_id = ?", (station_id,)).fetchone()[0]
    if roster_cnt and roster_cnt > 0:
        return int(roster_cnt), False
    st = conn.execute("SELECT personnel_count FROM stations WHERE id = ?", (station_id,)).fetchone()
    return (int(st["personnel_count"]) if st else 36), False


def _get_present_headcount(station_id: str, date_str: str) -> int:
    cnt, _ = _get_present_headcount_info(station_id, date_str)
    return cnt


def _get_book_cash_and_stock(station_id: str, week_start: str) -> tuple[float, float, list[dict[str, Any]]]:
    wk = snap_to_monday(week_start)
    wk_end = add_days(wk, 6)
    budget = compute_station_budget(station_id, week_start=wk)
    book_cash = max(0.0, round(float(budget["remaining_budget"])))
    ledger = compute_stock_ledger(station_id, as_of_date=wk_end)
    bulk = [x for x in ledger if x["is_bulk_ration"]]
    book_stock_value = round(sum(x["remaining_qty"] * x["standard_price"] for x in bulk))
    items = [
        {
            "item_id": x["item_id"],
            "name": x["name"],
            "unit": x["unit"],
            "book_qty": x["remaining_qty"],
            "standard_price": x["standard_price"],
        }
        for x in bulk
    ]
    return book_cash, book_stock_value, items


class MMASHandler(BaseHTTPRequestHandler):
    server_version = "MMAS-Python/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress noisy per-request logs in production stdout
        return

    def _send_security_headers(self, is_api: bool = True) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        if is_api:
            self.send_header("Cache-Control", "no-store")

    def _send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_security_headers(is_api=True)
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str, extra: dict[str, Any] | None = None) -> None:
        payload: dict[str, Any] = {"error": message}
        if extra:
            payload.update(extra)
        self._send_json(status, payload)

    def _read_json(self) -> dict[str, Any] | None:
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            self._send_error(400, "Invalid Content-Length header.")
            return None
        if length < 0 or length > MAX_BODY_BYTES:
            self._send_error(413, "Request payload exceeds 6 MB limit.")
            return None
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                self._send_error(400, "JSON body must be an object.")
                return None
            return data
        except Exception:
            self._send_error(400, "Invalid JSON body.")
            return None

    def _current_user(self) -> dict[str, Any] | None:
        auth = self.headers.get("Authorization") or ""
        if not auth.startswith("Bearer "):
            return None
        token = auth[7:].strip()
        return verify_token(token)

    def _require_auth(self, allowed_roles: tuple[str, ...] | None = None) -> dict[str, Any] | None:
        user = self._current_user()
        if not user:
            self._send_error(401, "Please sign in to continue.")
            return None
        if allowed_roles and user.get("role") not in allowed_roles:
            role_label = ROLE_LABELS.get(str(user.get("role")), "your role")
            self._send_error(403, f"Action blocked: {role_label} cannot perform this operation.")
            return None
        return user

    def _resolve_station(self, user: dict[str, Any], requested: str | None) -> str:
        role = user.get("role")
        if role in ("station_in_charge", "cook", "committee") and user.get("station_id"):
            return str(user["station_id"])
        if requested and re.match(r"^S\d{2}$", requested):
            return requested
        return str(user.get("station_id") or "S11")

    def _serve_file(self, full_path: str, content_type: str | None = None) -> None:
        if not os.path.isfile(full_path):
            self._send_error(404, "Not found.")
            return
        with open(full_path, "rb") as f:
            data = f.read()
        ctype = content_type or mimetypes.guess_type(full_path)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype = f"{ctype}; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self._send_security_headers(is_api=False)
        self.end_headers()
        self.wfile.write(data)

    def _handle_static(self, path: str) -> None:
        if path in ("/", "/index.html"):
            self._serve_file(os.path.join(TEMPLATES_DIR, "index.html"), "text/html")
            return
        if path.startswith("/static/"):
            rel = unquote(path[len("/static/"):]).lstrip("/")
            if not rel or "\x00" in rel:
                self._send_error(403, "Forbidden.")
                return
            candidate = os.path.realpath(os.path.join(STATIC_DIR, rel))
            if not candidate.startswith(STATIC_DIR + os.sep):
                self._send_error(403, "Forbidden.")
                return
            self._serve_file(candidate)
            return
        if path.startswith("/api/"):
            self._send_error(404, "API route not found.")
            return
        # SPA fallback to index.html for unknown client routes
        self._serve_file(os.path.join(TEMPLATES_DIR, "index.html"), "text/html")

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}

        try:
            if not path.startswith("/api/"):
                if method in ("GET", "HEAD"):
                    self._handle_static(path)
                else:
                    self._send_error(405, "Method not allowed.")
                return

            # ---------- PUBLIC ROUTES ----------
            if method == "GET" and path == "/api/meta":
                return self._api_meta()
            if method == "POST" and path == "/api/auth/login":
                return self._api_login()
            if method == "POST" and path == "/api/feedback":
                return self._api_feedback_post()
            if method == "GET" and path == "/api/feedback/my-status":
                return self._api_feedback_my_status(qs)
            if method == "GET" and path == "/api/feedback/summary":
                return self._api_feedback_summary(qs)

            # ---------- AUTHENTICATED ROUTES ----------
            if method == "GET" and path == "/api/today":
                return self._api_today()
            if method == "GET" and path == "/api/attendance":
                return self._api_attendance_get(qs)
            if method == "POST" and path == "/api/attendance":
                return self._api_attendance_post()
            if method == "GET" and path == "/api/corrections":
                return self._api_corrections_get(qs)
            if method == "POST" and path == "/api/corrections":
                return self._api_corrections_post()
            m = re.match(r"^/api/corrections/(\d+)/decide$", path)
            if method == "POST" and m:
                return self._api_correction_decide(int(m.group(1)))

            if method == "GET" and path == "/api/funds":
                return self._api_funds_get(qs)
            if method == "POST" and path == "/api/funds/approve":
                return self._api_funds_approve()
            if method == "POST" and path == "/api/funds/approve-all":
                return self._api_funds_approve_all()

            if method == "GET" and path == "/api/suppliers":
                return self._api_suppliers_get(qs)
            if method == "POST" and path == "/api/suppliers":
                return self._api_suppliers_post()
            m = re.match(r"^/api/suppliers/(\d+)/approve$", path)
            if method == "POST" and m:
                return self._api_supplier_approve(int(m.group(1)))

            if method == "GET" and path == "/api/purchases":
                return self._api_purchases_get(qs)
            if method == "POST" and path == "/api/purchases":
                return self._api_purchases_post()

            if method == "GET" and path == "/api/ration/deliveries":
                return self._api_ration_get(qs)
            if method == "POST" and path == "/api/ration/deliveries":
                return self._api_ration_post()

            if method == "GET" and path == "/api/stock":
                return self._api_stock_get(qs)
            if method == "POST" and path == "/api/stock/waste":
                return self._api_stock_waste_post()

            if method == "GET" and path == "/api/menus":
                return self._api_menus_get(qs)
            if method == "GET" and path == "/api/menus/weather":
                return self._api_menus_weather(qs)
            if method == "POST" and path == "/api/menus/generate":
                return self._api_menus_generate()
            if method == "POST" and path == "/api/menus/save":
                return self._api_menus_save()
            if method == "POST" and path == "/api/menus/save-all":
                return self._api_menus_save_all()

            if method == "GET" and path == "/api/meals":
                return self._api_meals_get(qs)
            if method == "POST" and path == "/api/meals":
                return self._api_meals_post()
            m = re.match(r"^/api/meals/(\d+)$", path)
            if method == "PATCH" and m:
                return self._api_meals_update(int(m.group(1)))

            if method == "GET" and path == "/api/sunday-count":
                return self._api_sunday_count_get(qs)
            if method == "POST" and path == "/api/sunday-count":
                return self._api_sunday_count_post()

            if method == "GET" and path == "/api/hq/overview":
                return self._api_hq_overview(qs)
            m = re.match(r"^/api/hq/station/(S\d{2})$", path)
            if method == "GET" and m:
                return self._api_hq_station(m.group(1), qs)

            if method == "GET" and path == "/api/audit":
                return self._api_audit_get(qs)
            if method == "POST" and path == "/api/audit/visits":
                return self._api_audit_visit_post()
            m = re.match(r"^/api/audit/visits/(\d+)$", path)
            if method == "PATCH" and m:
                return self._api_audit_visit_patch(int(m.group(1)))
            if method == "POST" and path == "/api/audit/findings":
                return self._api_audit_finding_post()
            m = re.match(r"^/api/audit/findings/(\d+)$", path)
            if method == "PATCH" and m:
                return self._api_audit_finding_patch(int(m.group(1)))

            if method == "GET" and path == "/api/reports":
                return self._api_reports_get(qs)
            if method == "GET" and path == "/api/reports/export-csv":
                return self._api_reports_csv(qs)
            if method == "GET" and path == "/api/reports/station-preview":
                return self._api_station_report_preview(qs)
            if method == "GET" and path == "/api/reports/station":
                return self._api_station_reports_list(qs)
            if method == "POST" and path == "/api/reports/station/submit":
                return self._api_station_report_submit()
            m = re.match(r"^/api/reports/station/(\d+)$", path)
            if method == "GET" and m:
                return self._api_station_report_detail(int(m.group(1)))
            m = re.match(r"^/api/reports/station/(\d+)/review$", path)
            if method == "POST" and m:
                return self._api_station_report_review(int(m.group(1)))

            if method == "GET" and path == "/api/sync/logs":
                return self._api_sync_logs_get(qs)
            if method == "POST" and path == "/api/sync/upload":
                return self._api_sync_upload()
            m = re.match(r"^/api/sync/(\d+)/resolve$", path)
            if method == "POST" and m:
                return self._api_sync_resolve(int(m.group(1)))

            if method == "GET" and path == "/api/audit-trail":
                return self._api_audit_trail_get(qs)

            self._send_error(404, "API route not found.")
        except Exception:
            traceback.print_exc()
            self._send_error(500, "Internal server error. Please try again.")

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_HEAD(self) -> None:
        self._dispatch("HEAD")

    # ======================== META & AUTH ========================
    def _api_meta(self) -> None:
        conn = get_conn()
        stations = _rows_list(conn.execute("SELECT * FROM stations ORDER BY id ASC").fetchall())
        food_items = _rows_list(conn.execute("SELECT * FROM food_items ORDER BY is_bulk_ration DESC, name ASC").fetchall())
        demo_users = _rows_list(conn.execute("SELECT id, username, name, role, station_id FROM users ORDER BY role, name").fetchall())
        comm_rows = conn.execute("SELECT station_id, id, name, rank FROM personnel WHERE is_committee = 1 ORDER BY station_id, id").fetchall()
        committee_by_station: dict[str, list[dict[str, str]]] = {}
        for r in comm_rows:
            committee_by_station.setdefault(r["station_id"], []).append({
                "id": r["id"],
                "name": f"{r['name']} ({r['id']})",
                "rank": r["rank"],
            })
        roles = [
            {"id": rid, "label": label, "allowed_views": ROLE_ALLOWED_VIEWS[rid]}
            for rid, label in ROLE_LABELS.items()
        ]
        cur_wk = current_week_monday_iso()
        prev_wk = previous_week_monday_iso()
        next_wk = add_days(cur_wk, 7)
        wk_set = {next_wk, cur_wk, prev_wk, week_monday_iso()}
        for sql in (
            "SELECT DISTINCT week_start FROM fund_releases",
            "SELECT DISTINCT week_start FROM station_reports",
            "SELECT DISTINCT week_start FROM sunday_counts",
            "SELECT DISTINCT week_start FROM weekly_menus",
            "SELECT DISTINCT date FROM attendance_locks",
            "SELECT DISTINCT date FROM purchases",
            "SELECT DISTINCT week_start FROM audit_visits WHERE week_start IS NOT NULL",
        ):
            for r in conn.execute(sql).fetchall():
                if r[0] and is_safe_date(str(r[0])):
                    wk_set.add(snap_to_monday(str(r[0])))

        available_weeks = []
        for wk in sorted(wk_set, reverse=True):
            wk_end = add_days(wk, 6)
            has_data = bool(
                conn.execute("SELECT 1 FROM attendance_locks WHERE date >= ? AND date <= ? LIMIT 1", (wk, wk_end)).fetchone()
                or conn.execute("SELECT 1 FROM purchases WHERE date >= ? AND date <= ? LIMIT 1", (wk, wk_end)).fetchone()
                or conn.execute("SELECT 1 FROM fund_releases WHERE week_start = ? LIMIT 1", (wk,)).fetchone()
            )
            has_menu = bool(conn.execute("SELECT 1 FROM weekly_menus WHERE week_start = ? LIMIT 1", (wk,)).fetchone())
            tag = "Next week" if wk == next_wk else ("Current week" if wk == cur_wk else ("Previous week" if wk == prev_wk else ("Upcoming week" if wk > cur_wk else "Past week")))
            available_weeks.append({
                "week_start": wk,
                "week_end": wk_end,
                "tag": tag,
                "status": "complete" if (wk == prev_wk and has_data) else ("in_progress" if wk == cur_wk else ("upcoming" if wk > cur_wk else ("recorded" if has_data else "empty"))),
                "has_data": has_data,
                "has_menu": has_menu,
            })

        self._send_json(200, {
            "stations": stations,
            "food_items": food_items,
            "roles": roles,
            "daily_rate": DAILY_MESS_RATE,
            "today": today_iso(),
            "week_start": week_monday_iso(),
            "current_week_start": cur_wk,
            "current_week_end": add_days(cur_wk, 6),
            "previous_week_start": prev_wk,
            "previous_week_end": add_days(prev_wk, 6),
            "next_week_start": next_wk,
            "next_week_end": add_days(next_wk, 6),
            "available_weeks": available_weeks,
            "demo_users": demo_users,
            "committee_by_station": committee_by_station,
        })

    def _api_login(self) -> None:
        body = self._read_json()
        if body is None:
            return
        conn = get_conn()
        mode = sanitize_str(body.get("mode") or "demo", 20)

        if mode == "credentials":
            username = sanitize_str(body.get("username"), 80)
            pin = str(body.get("pin") or "")
            if not username or not pin:
                return self._send_error(400, "Enter both username and PIN.")
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            if not row or not verify_secret(pin, row["pin_hash"]):
                return self._send_error(401, "Invalid username or PIN.")
            role = row["role"]
            user_obj = {
                "user_id": row["id"],
                "username": row["username"],
                "name": row["name"],
                "role": role,
                "role_label": ROLE_LABELS[role],
                "station_id": row["station_id"],
                "allowed_views": ROLE_ALLOWED_VIEWS[role],
            }
            token = sign_token(user_obj)
            log_audit_trail(user_obj["name"], role, user_obj["station_id"], "sign_in", "users", f"Credentials sign-in ({username})", "WEB")
            return self._send_json(200, {"token": token, "user": user_obj})

        # Demo role sign-in
        role = sanitize_str(body.get("role"), 40)
        if role not in ROLE_LABELS:
            return self._send_error(400, "Choose a valid role.")
        station_id: str | None = None
        if role in ("station_in_charge", "cook", "committee", "mess_member"):
            station_id = sanitize_str(body.get("station_id") or "S11", 10)
            st = conn.execute("SELECT id FROM stations WHERE id = ?", (station_id,)).fetchone()
            if not st:
                return self._send_error(400, "Selected station does not exist.")

        default_names = {
            "station_in_charge": "SI Kashif Mehmood" if station_id == "S11" else f"SI {station_id}",
            "cook": "Sepoy Zeeshan Akram" if station_id == "S11" else f"Sepoy {station_id}",
            "committee": sanitize_str(body.get("member_name"), 80) or ("SI Imran Raza (S11-P05)" if station_id == "S11" else f"Committee Member ({station_id})"),
            "accounts": "Account Officer Salman Qureshi",
            "hq": "DC Rashid Anwar",
            "auditor": "MIS Officer Sana Tariq",
            "mess_member": "Anonymous Mess Member",
        }
        member_id = sanitize_str(body.get("member_id"), 40)
        if role == "mess_member" and member_id:
            uid = f"MEMBER-{station_id}-{re.sub(r'[^A-Za-z0-9_-]', '', member_id).upper()}"
            display_name = f"Mess Member ({member_id})"
        elif role == "committee":
            cname = sanitize_str(body.get("member_name"), 80) or ("SI Imran Raza (S11-P05)" if station_id == "S11" else f"Committee Member ({station_id})")
            uid = f"DEMO-committee-{station_id}-{sha256_hex(cname)[:8]}"
            display_name = cname
        else:
            uid = f"DEMO-{role}-{station_id or 'HQ'}"
            display_name = default_names[role]
        user_obj = {
            "user_id": uid,
            "username": f"demo_{role}",
            "name": display_name,
            "role": role,
            "role_label": ROLE_LABELS[role],
            "station_id": station_id,
            "allowed_views": ROLE_ALLOWED_VIEWS[role],
        }
        token = sign_token(user_obj)
        if role != "mess_member":
            log_audit_trail(user_obj["name"], role, station_id, "sign_in", "users", f"Demo role sign-in as {ROLE_LABELS[role]}", "WEB")
        return self._send_json(200, {"token": token, "user": user_obj})

    # ======================== ANONYMOUS FEEDBACK (ONE PER USER LOGIN) ========================
    def _api_feedback_my_status(self, qs: dict[str, str]) -> None:
        user = self._require_auth()
        if not user:
            return
        date_str = qs.get("date") if is_safe_date(qs.get("date")) else today_iso()
        user_hash = sha256_hex(f"mmas-fb:{user['user_id']}")
        conn = get_conn()
        rows = conn.execute(
            "SELECT meal_type FROM feedback_submissions WHERE user_hash = ? AND date = ?",
            (user_hash, date_str),
        ).fetchall()
        rated = {mt: False for mt in MEAL_TYPES}
        for r in rows:
            if r["meal_type"] in rated:
                rated[r["meal_type"]] = True
        return self._send_json(200, {"date": date_str, "rated": rated})

    def _api_feedback_post(self) -> None:
        user = self._require_auth()
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        station_id = sanitize_str(body.get("station_id") or user.get("station_id") or "S11", 10)
        meal_type = sanitize_str(body.get("meal_type"), 20).lower()
        date_str = today_iso()
        try:
            rating = int(body.get("rating"))
        except Exception:
            return self._send_error(400, "Rating must be a number from 1 to 5.")
        if meal_type not in MEAL_TYPES:
            return self._send_error(400, "Choose breakfast, lunch, or dinner.")
        if rating < 1 or rating > 5:
            return self._send_error(400, "Rating must be between 1 and 5.")
        conn = get_conn()
        if not conn.execute("SELECT 1 FROM stations WHERE id = ?", (station_id,)).fetchone():
            return self._send_error(400, "Invalid station.")

        # Enforce strictly ONE feedback per user login per meal per day.
        # Stored in a detached table (user_hash only) so meal_feedback remains anonymous.
        user_hash = sha256_hex(f"mmas-fb:{user['user_id']}")
        already = conn.execute(
            "SELECT 1 FROM feedback_submissions WHERE user_hash = ? AND date = ? AND meal_type = ?",
            (user_hash, date_str, meal_type),
        ).fetchone()
        if already:
            return self._send_error(409, f"You have already submitted feedback for {meal_type} today. Only one rating per login is allowed.")

        conn.execute(
            "INSERT INTO feedback_submissions (user_hash, date, meal_type) VALUES (?, ?, ?)",
            (user_hash, date_str, meal_type),
        )
        conn.execute(
            "INSERT INTO meal_feedback (station_id, date, meal_type, rating) VALUES (?, ?, ?, ?)",
            (station_id, date_str, meal_type, rating),
        )
        conn.commit()
        return self._send_json(201, {"ok": True, "meal_type": meal_type, "message": f"Thank you for rating {meal_type}."})

    def _api_feedback_summary(self, qs: dict[str, str]) -> None:
        station_id = sanitize_str(qs.get("station_id") or "S11", 10)
        date_str = qs.get("date") if is_safe_date(qs.get("date")) else today_iso()
        conn = get_conn()
        by_meal: dict[str, Any] = {}
        for mt in MEAL_TYPES:
            rows = conn.execute(
                "SELECT rating FROM meal_feedback WHERE station_id = ? AND date = ? AND meal_type = ?",
                (station_id, date_str, mt),
            ).fetchall()
            cnt = len(rows)
            if cnt >= 5:
                avg = round(sum(int(r["rating"]) for r in rows) / cnt, 1)
                by_meal[mt] = {"count": cnt, "average": avg, "hidden": False}
            else:
                by_meal[mt] = {"count": cnt, "average": None, "hidden": True}
        total_cnt = conn.execute("SELECT COUNT(*) FROM meal_feedback WHERE station_id = ?", (station_id,)).fetchone()[0]
        return self._send_json(200, {"station_id": station_id, "date": date_str, "meals": by_meal, "total_station_ratings": total_cnt, "min_threshold": 5})

    # ======================== TODAY CHECKLIST ========================
    def _api_today(self) -> None:
        user = self._require_auth()
        if not user:
            return
        conn = get_conn()
        role = user["role"]
        sid = self._resolve_station(user, None)
        today = today_iso()
        cur_wk = current_week_monday_iso()
        prev_wk = previous_week_monday_iso()
        wk = prev_wk
        wk_end = add_days(wk, 6)
        items: list[dict[str, Any]] = []

        if role == "station_in_charge":
            att_locked = bool(conn.execute("SELECT 1 FROM attendance_locks WHERE station_id = ? AND date = ?", (sid, today)).fetchone())
            purs_wk = conn.execute("SELECT COUNT(*) FROM purchases WHERE station_id = ? AND date >= ? AND date <= ?", (sid, wk, wk_end)).fetchone()[0]
            dels_wk = conn.execute("SELECT COUNT(*) FROM ration_deliveries WHERE station_id = ? AND date >= ? AND date <= ?", (sid, wk, wk_end)).fetchone()[0]
            meals_today = conn.execute("SELECT COUNT(*) FROM meal_logs WHERE station_id = ? AND date = ?", (sid, today)).fetchone()[0]
            meals_wk = conn.execute("SELECT COUNT(*) FROM meal_logs WHERE station_id = ? AND date >= ? AND date <= ?", (sid, wk, wk_end)).fetchone()[0]
            budget = compute_station_budget(sid, week_start=wk)
            low_stock = [x for x in compute_stock_ledger(sid, as_of_date=wk_end) if x["status"] == "low"]
            rep_row = conn.execute("SELECT status FROM station_reports WHERE station_id = ? AND week_start = ? ORDER BY id DESC LIMIT 1", (sid, wk)).fetchone()
            items = [
                {"title": "Record today's attendance", "detail": f"Locked for {today}" if att_locked else f"Current week ({cur_wk}): not saved yet for {today}", "status": "done" if att_locked else "warn", "view": "attendance"},
                {"title": "Previous week purchases", "detail": f"{purs_wk} purchase(s) in {wk} · Closing balance Rs {round(budget['remaining_budget']):,}", "status": "done" if purs_wk else "warn", "view": "purchases"},
                {"title": "Weigh ration deliveries", "detail": f"{dels_wk} delivery(ies) logged in week {wk}" if dels_wk else "No delivery recorded yet", "status": "done" if dels_wk else "warn", "view": "ration"},
                {"title": "Log meals", "detail": f"{meals_today}/3 today · {meals_wk}/21 in completed week {wk}", "status": "done" if meals_today >= 3 else "warn", "view": "meals"},
                {"title": "Weekly report to HQ", "detail": f"Week {wk}: {rep_row['status'].replace('_', ' ')}" if rep_row else "Generate expenses, stock, meals & feedback report with proofs", "status": "done" if (rep_row and rep_row["status"] == "approved") else ("warn" if rep_row else "info"), "view": "station_report"},
            ]
            if low_stock:
                names = ", ".join(x["name"] for x in low_stock[:3])
                items.append({"title": f"Low stock alert ({len(low_stock)})", "detail": f"Under 2 days cover: {names}", "status": "bad", "view": "ration"})
        elif role == "cook":
            meals_today = conn.execute("SELECT COUNT(*) FROM meal_logs WHERE station_id = ? AND date = ?", (sid, today)).fetchone()[0]
            meals_wk = conn.execute("SELECT COUNT(*) FROM meal_logs WHERE station_id = ? AND date >= ? AND date <= ?", (sid, wk, wk_end)).fetchone()[0]
            items = [
                {"title": "Log today's meals", "detail": f"{meals_today} of 3 logged today ({today}) · {meals_wk}/21 in week {wk}", "status": "done" if meals_today >= 3 else "warn", "view": "meals"},
                {"title": "Review HQ-approved menu", "detail": "View-only — follow planned dishes or note deviation", "status": "info", "view": "menu"},
                {"title": "Open meal rating tablet", "detail": "Anonymous feedback mode for mess members", "status": "info", "view": "feedback"},
            ]
        elif role == "committee":
            pending_corr = conn.execute("SELECT COUNT(*) FROM attendance_corrections WHERE station_id = ? AND status = 'pending'", (sid,)).fetchone()[0]
            sunday_done = bool(conn.execute("SELECT 1 FROM sunday_counts WHERE station_id = ? AND week_start = ?", (sid, wk)).fetchone())
            items = [
                {"title": "Corrections to check", "detail": f"{pending_corr} pending request(s) waiting for your second check" if pending_corr else "No pending corrections", "status": "warn" if pending_corr else "done", "view": "committee"},
                {"title": "Sunday cash & stock count", "detail": f"Signed for week {wk}" if sunday_done else "Pending — count with a second committee member", "status": "done" if sunday_done else "warn", "view": "committee"},
                {"title": "Weigh ration deliveries", "detail": "Two different checkers must watch weighing", "status": "info", "view": "ration"},
            ]
        elif role == "accounts":
            approved_prev = conn.execute("SELECT COUNT(*) FROM fund_releases WHERE week_start = ?", (wk,)).fetchone()[0]
            approved_cur = conn.execute("SELECT COUNT(*) FROM fund_releases WHERE week_start = ?", (cur_wk,)).fetchone()[0]
            total_st = conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
            items = [
                {"title": f"Previous week funds ({wk})", "detail": f"{approved_prev} / {total_st} stations approved and disbursed", "status": "done" if approved_prev >= total_st else "warn", "view": "funds"},
                {"title": f"Current week funds ({cur_wk})", "detail": f"{approved_cur} / {total_st} stations approved ({max(0, total_st - approved_cur)} waiting)", "status": "done" if approved_cur >= total_st else "warn", "view": "funds"},
                {"title": "Weekly reports & targets", "detail": "Switch between Previous week & Current week", "status": "info", "view": "reports"},
            ]
        elif role in ("hq", "auditor"):
            scores = compute_all_warning_scores(week_start=wk)
            high_cnt = sum(1 for s in scores if s["level"] == "High")
            open_find = conn.execute("SELECT COUNT(*) FROM audit_findings WHERE week_start = ? AND status IN ('open','overdue')", (wk,)).fetchone()[0]
            closed_find = conn.execute("SELECT COUNT(*) FROM audit_findings WHERE week_start = ? AND status = 'closed'", (wk,)).fetchone()[0]
            sched_visits = conn.execute("SELECT COUNT(*) FROM audit_visits WHERE week_start = ? AND status = 'scheduled'", (cur_wk,)).fetchone()[0]
            pending_shops = conn.execute("SELECT COUNT(*) FROM suppliers WHERE status = 'pending'").fetchone()[0]
            flagged_sync = conn.execute("SELECT COUNT(*) FROM sync_logs WHERE status = 'flagged' AND substr(received_at,1,10) >= ? AND substr(received_at,1,10) <= ?", (wk, wk_end)).fetchone()[0]
            sub_reps = conn.execute("SELECT COUNT(*) FROM station_reports WHERE week_start = ? AND status = 'submitted'", (wk,)).fetchone()[0]
            items = [
                {"title": "Submitted station reports", "detail": f"{sub_reps} report(s) waiting for HQ approval & audit review (week {wk})", "status": "warn" if sub_reps else "done", "view": "station_report"},
                {"title": "Review warning scores", "detail": f"{high_cnt} station(s) in High priority band in week {wk}", "status": "bad" if high_cnt else "done", "view": "hq_overview"},
                {"title": "Audit findings & resolutions", "detail": f"{open_find} open/overdue · {closed_find} resolved in week {wk} · {sched_visits} follow-up visit(s) scheduled this week", "status": "warn" if open_find else "done", "view": "audit"},
                {"title": "Pending supplier approvals", "detail": f"{pending_shops} shop(s) waiting for HQ approval", "status": "warn" if pending_shops else "done", "view": "purchases"},
                {"title": "Flagged offline syncs", "detail": f"{flagged_sync} entry/entries waiting for review", "status": "warn" if flagged_sync else "done", "view": "sync"},
            ]

        self._send_json(200, {"today": today, "week_start": wk, "current_week_start": cur_wk, "station_id": sid, "role": role, "items": items})

    # ======================== ATTENDANCE & CORRECTIONS ========================
    def _api_attendance_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "committee", "hq", "auditor", "accounts"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        date_str = qs.get("date") if is_safe_date(qs.get("date")) else today_iso()
        conn = get_conn()
        people = _rows_list(conn.execute("SELECT * FROM personnel WHERE station_id = ? ORDER BY id ASC", (sid,)).fetchall())
        lock_row = _row_dict(conn.execute("SELECT * FROM attendance_locks WHERE station_id = ? AND date = ?", (sid, date_str)).fetchone())
        records = _rows_list(conn.execute("SELECT * FROM attendance_records WHERE station_id = ? AND date = ? AND is_current = 1 ORDER BY person_id ASC", (sid, date_str)).fetchall())
        rec_map = {r["person_id"]: r for r in records}
        history = _rows_list(conn.execute("SELECT * FROM attendance_records WHERE station_id = ? AND date = ? AND is_current = 0 ORDER BY id DESC", (sid, date_str)).fetchall())
        corrections = _rows_list(conn.execute("SELECT * FROM attendance_corrections WHERE station_id = ? ORDER BY id DESC LIMIT 25", (sid,)).fetchall())

        roster = []
        for p in people:
            r = rec_map.get(p["id"])
            roster.append({
                **p,
                "status": r["status"] if r else "Present",
                "approval_no": r["approval_no"] if r and r["approval_no"] else "",
                "record_id": r["id"] if r else None,
            })

        count_td = bool(lock_row["count_temp_duty"]) if lock_row else True
        present = sum(1 for x in roster if x["status"] == "Present")
        temp_duty = sum(1 for x in roster if x["status"] == "Temporary duty")
        away = len(roster) - present
        person_days = present + (temp_duty if count_td else 0)
        self._send_json(200, {
            "station_id": sid,
            "date": date_str,
            "locked": lock_row is not None,
            "lock_info": lock_row,
            "count_temp_duty": count_td,
            "roster": roster,
            "history": history,
            "corrections": corrections,
            "totals": {
                "present": present,
                "temp_duty": temp_duty,
                "away": away,
                "person_days": person_days,
                "suggested_funds": person_days * DAILY_MESS_RATE,
            },
        })

    def _api_attendance_post(self) -> None:
        user = self._require_auth(("station_in_charge",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        date_str = sanitize_str(body.get("date") or today_iso(), 12)
        if not is_safe_date(date_str):
            return self._send_error(400, "Invalid date format.")
        conn = get_conn()
        if conn.execute("SELECT 1 FROM attendance_locks WHERE station_id = ? AND date = ?", (sid, date_str)).fetchone():
            return self._send_error(409, f"Attendance for {date_str} is already saved and locked. Use Request a correction.")
        entries = body.get("entries")
        if not isinstance(entries, list) or not entries:
            return self._send_error(400, "Attendance entries are required.")
        count_td = 1 if body.get("count_temp_duty", True) else 0
        device_id = sanitize_str(body.get("device_id") or f"DEV-{sid}-01", 40)

        for e in entries:
            st = sanitize_str(e.get("status"), 30)
            app_no = sanitize_str(e.get("approval_no"), 50)
            if st not in VALID_ATT_STATUS:
                return self._send_error(400, f"Invalid attendance status: {st}")
            if st in AWAY_REQUIRING_APPROVAL and not app_no:
                return self._send_error(400, f"Approval number is required for '{st}'.")

        now = now_utc_iso()
        for e in entries:
            pid = sanitize_str(e.get("person_id"), 30)
            st = sanitize_str(e.get("status"), 30)
            app_no = sanitize_str(e.get("approval_no"), 50) or None
            conn.execute(
                "INSERT INTO attendance_records (station_id, date, person_id, status, approval_no, entered_by, device_id, created_at, is_current) VALUES (?,?,?,?,?,?,?,?,1)",
                (sid, date_str, pid, st, app_no, user["name"], device_id, now),
            )
        conn.execute(
            "INSERT INTO attendance_locks (station_id, date, locked_by, device_id, locked_at, count_temp_duty) VALUES (?,?,?,?,?,?)",
            (sid, date_str, user["name"], device_id, now, count_td),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "save_attendance", "attendance_locks", f"Locked attendance for {date_str} ({len(entries)} personnel)", device_id)
        return self._send_json(201, {"ok": True, "message": f"Attendance saved and locked for {date_str}."})

    def _api_corrections_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "committee", "hq", "auditor"))
        if not user:
            return
        conn = get_conn()
        wk_param = qs.get("week_start")
        use_wk = bool(wk_param and wk_param != "all" and is_safe_date(wk_param))
        wk = snap_to_monday(wk_param) if use_wk else None
        wk_end = add_days(wk, 6) if wk else None
        if user["role"] in ("hq", "auditor") and not qs.get("station_id"):
            if wk:
                rows = _rows_list(conn.execute("SELECT * FROM attendance_corrections WHERE date >= ? AND date <= ? ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, id DESC", (wk, wk_end)).fetchall())
            else:
                rows = _rows_list(conn.execute("SELECT * FROM attendance_corrections ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, id DESC").fetchall())
            pending_total = conn.execute("SELECT COUNT(*) FROM attendance_corrections WHERE status = 'pending'").fetchone()[0]
        else:
            sid = self._resolve_station(user, qs.get("station_id"))
            if wk:
                rows = _rows_list(conn.execute("SELECT * FROM attendance_corrections WHERE station_id = ? AND date >= ? AND date <= ? ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, id DESC", (sid, wk, wk_end)).fetchall())
            else:
                rows = _rows_list(conn.execute("SELECT * FROM attendance_corrections WHERE station_id = ? ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, id DESC", (sid,)).fetchall())
            pending_total = conn.execute("SELECT COUNT(*) FROM attendance_corrections WHERE station_id = ? AND status = 'pending'", (sid,)).fetchone()[0]
        return self._send_json(200, {"corrections": rows, "pending_total": int(pending_total), "week_start": "all" if not use_wk else wk})

    def _api_corrections_post(self) -> None:
        user = self._require_auth(("station_in_charge",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        date_str = sanitize_str(body.get("date"), 12)
        person_id = sanitize_str(body.get("person_id"), 30)
        new_status = sanitize_str(body.get("new_status"), 30)
        approval_no = sanitize_str(body.get("approval_no"), 50)
        reason = sanitize_str(body.get("reason"), 240)

        if not is_safe_date(date_str) or not person_id:
            return self._send_error(400, "Choose a saved date and person.")
        if new_status not in VALID_ATT_STATUS:
            return self._send_error(400, "Choose a valid status.")
        if not reason:
            return self._send_error(400, "Give a short reason for the correction.")
        if new_status in AWAY_REQUIRING_APPROVAL and not approval_no:
            return self._send_error(400, f"Approval number is required for '{new_status}'.")

        conn = get_conn()
        rec = conn.execute(
            "SELECT * FROM attendance_records WHERE station_id = ? AND date = ? AND person_id = ? AND is_current = 1",
            (sid, date_str, person_id),
        ).fetchone()
        if not rec:
            return self._send_error(404, f"No saved attendance record found for {date_str}.")
        if rec["status"] == new_status:
            return self._send_error(400, f"Person is already marked as '{new_status}'.")
        dup = conn.execute(
            "SELECT 1 FROM attendance_corrections WHERE station_id = ? AND date = ? AND person_id = ? AND status = 'pending'",
            (sid, date_str, person_id),
        ).fetchone()
        if dup:
            return self._send_error(409, "A pending correction request already exists for this person and date.")
        p = conn.execute("SELECT name FROM personnel WHERE id = ?", (person_id,)).fetchone()
        person_name = p["name"] if p else person_id
        conn.execute(
            "INSERT INTO attendance_corrections (station_id,date,person_id,person_name,old_status,new_status,approval_no,reason,requested_by,requested_at,status) VALUES (?,?,?,?,?,?,?,?,?,?,'pending')",
            (sid, date_str, person_id, person_name, rec["status"], new_status, approval_no or None, reason, user["name"], now_utc_iso()),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "request_correction", "attendance_corrections", f"Requested {person_name} ({date_str}): {rec['status']} -> {new_status}", f"DEV-{sid}-01")
        return self._send_json(201, {"ok": True, "message": "Correction request sent to committee for second check."})

    def _api_correction_decide(self, corr_id: int) -> None:
        user = self._require_auth(("committee",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        decision = sanitize_str(body.get("decision"), 20).lower()
        note = sanitize_str(body.get("note"), 240)
        if decision not in ("approve", "reject"):
            return self._send_error(400, "Decision must be approve or reject.")
        if decision == "reject" and not note:
            return self._send_error(400, "A short note is required when rejecting a correction.")

        conn = get_conn()
        corr = conn.execute("SELECT * FROM attendance_corrections WHERE id = ?", (corr_id,)).fetchone()
        if not corr:
            return self._send_error(404, "Correction request not found.")
        if corr["status"] != "pending":
            return self._send_error(409, "This correction request has already been decided.")
        if is_same_person(user["name"], corr["requested_by"]):
            return self._send_error(403, "Separation of duties: you cannot check your own correction request.")

        now = now_utc_iso()
        if decision == "approve":
            old_rec = conn.execute(
                "SELECT * FROM attendance_records WHERE station_id = ? AND date = ? AND person_id = ? AND is_current = 1",
                (corr["station_id"], corr["date"], corr["person_id"]),
            ).fetchone()
            if old_rec:
                conn.execute("UPDATE attendance_records SET is_current = 0 WHERE id = ?", (old_rec["id"],))
                conn.execute(
                    "INSERT INTO attendance_records (station_id,date,person_id,status,approval_no,entered_by,device_id,created_at,supersedes_id,is_current) VALUES (?,?,?,?,?,?,?,?,?,1)",
                    (corr["station_id"], corr["date"], corr["person_id"], corr["new_status"], corr["approval_no"], f"{corr['requested_by']} (checked by {user['name']})", "COMMITTEE", now, old_rec["id"]),
                )
            conn.execute(
                "UPDATE attendance_corrections SET status='approved', checked_by=?, checked_at=?, checker_note=? WHERE id=?",
                (user["name"], now, note or "Approved after checking paper", corr_id),
            )
            log_audit_trail(user["name"], user["role"], corr["station_id"], "approve_correction", "attendance_corrections", f"Approved #{corr_id} ({corr['person_name']}): {corr['old_status']} -> {corr['new_status']} (old record retained)", "COMMITTEE")
            conn.commit()
            return self._send_json(200, {"ok": True, "message": "Correction approved. New record added and old record kept."})
        else:
            conn.execute(
                "UPDATE attendance_corrections SET status='rejected', checked_by=?, checked_at=?, checker_note=? WHERE id=?",
                (user["name"], now, note, corr_id),
            )
            log_audit_trail(user["name"], user["role"], corr["station_id"], "reject_correction", "attendance_corrections", f"Rejected #{corr_id} ({corr['person_name']}): {note}", "COMMITTEE")
            conn.commit()
            return self._send_json(200, {"ok": True, "message": "Correction rejected. Original record stays unchanged."})

    # ======================== WEEKLY FUNDS ========================
    def _compute_week_funds_rows(self, week_start: str) -> list[dict[str, Any]]:
        conn = get_conn()
        stations = conn.execute("SELECT id, name, short_name, personnel_count FROM stations ORDER BY id ASC").fetchall()
        releases = {
            r["station_id"]: dict(r)
            for r in conn.execute("SELECT * FROM fund_releases WHERE week_start = ?", (week_start,)).fetchall()
        }
        prev_balances = {}
        for r in conn.execute("SELECT station_id, balance_carried_out FROM fund_releases WHERE week_start < ? ORDER BY week_start ASC", (week_start,)).fetchall():
            prev_balances[r["station_id"]] = float(r["balance_carried_out"])

        rows = []
        end_date = add_days(week_start, 6)
        for s in stations:
            sid = s["id"]
            rel = releases.get(sid)
            if rel:
                rows.append({
                    "station_id": sid,
                    "station_name": s["name"],
                    "short_name": s["short_name"],
                    "person_days": int(rel["person_days"]),
                    "excluded_days": int(rel["excluded_days"]),
                    "daily_rate": float(rel["daily_rate"]),
                    "suggested_amount": float(rel["suggested_amount"]),
                    "released_amount": float(rel["released_amount"]),
                    "override_reason": rel["override_reason"],
                    "status": "approved",
                    "approved_by": rel["approved_by"],
                    "approved_at": rel["approved_at"],
                    "balance_carried_in": float(rel["balance_carried_in"]),
                })
            else:
                att = conn.execute(
                    "SELECT status FROM attendance_records WHERE station_id = ? AND date >= ? AND date <= ? AND is_current = 1",
                    (sid, week_start, end_date),
                ).fetchall()
                roster_sz = conn.execute("SELECT COUNT(*) FROM personnel WHERE station_id = ?", (sid,)).fetchone()[0]
                if att:
                    elig = sum(1 for a in att if a["status"] in ("Present", "Temporary duty"))
                    excl = sum(1 for a in att if a["status"] not in ("Present", "Temporary duty"))
                    pd = elig
                    ex = excl
                else:
                    cnt = roster_sz or int(s["personnel_count"])
                    pd = cnt * 6
                    ex = cnt
                rows.append({
                    "station_id": sid,
                    "station_name": s["name"],
                    "short_name": s["short_name"],
                    "person_days": pd,
                    "excluded_days": ex,
                    "daily_rate": DAILY_MESS_RATE,
                    "suggested_amount": pd * DAILY_MESS_RATE,
                    "released_amount": None,
                    "override_reason": None,
                    "status": "waiting",
                    "approved_by": None,
                    "approved_at": None,
                    "balance_carried_in": prev_balances.get(sid, 12000.0),
                })
        return rows

    def _api_funds_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("accounts", "hq", "auditor"))
        if not user:
            return
        wk = snap_to_monday(qs.get("week_start")) if is_safe_date(qs.get("week_start")) else week_monday_iso()
        rows = self._compute_week_funds_rows(wk)
        approved = [r for r in rows if r["status"] == "approved"]
        waiting = [r for r in rows if r["status"] == "waiting"]
        self._send_json(200, {
            "week_start": wk,
            "daily_rate": DAILY_MESS_RATE,
            "stations": rows,
            "summary": {
                "total_stations": len(rows),
                "approved_count": len(approved),
                "waiting_count": len(waiting),
                "waiting_amount": sum(r["suggested_amount"] for r in waiting),
                "approved_amount": sum(r["released_amount"] or 0 for r in approved),
            },
        })

    def _api_funds_approve(self) -> None:
        user = self._require_auth(("accounts",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = sanitize_str(body.get("station_id"), 10)
        wk_raw = sanitize_str(body.get("week_start") or week_monday_iso(), 12)
        if not is_safe_date(wk_raw):
            return self._send_error(400, "Invalid week start date.")
        wk = snap_to_monday(wk_raw)
        wk_end = add_days(wk, 6)
        override_reason = sanitize_str(body.get("override_reason"), 240)
        if not body.get("confirmed"):
            return self._send_error(400, "Tick the confirmation box before approving.")
        conn = get_conn()
        if conn.execute("SELECT 1 FROM fund_releases WHERE station_id = ? AND week_start = ?", (sid, wk)).fetchone():
            return self._send_error(409, f"Funds for {sid} week {wk} have already been approved.")
        rows = self._compute_week_funds_rows(wk)
        target = next((r for r in rows if r["station_id"] == sid), None)
        if not target:
            return self._send_error(404, "Station not found.")
        try:
            released = float(body.get("released_amount", target["suggested_amount"]))
        except Exception:
            return self._send_error(400, "Released amount must be a valid number.")
        if released < 0:
            return self._send_error(400, "Released amount cannot be negative.")
        if abs(released - target["suggested_amount"]) > 0.01 and not override_reason:
            return self._send_error(400, "Write a reason when changing the suggested amount.")
        wk_spent = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE station_id = ? AND date BETWEEN ? AND ?", (sid, wk, wk_end)).fetchone()[0] or 0)
        carried_out = round(float(target["balance_carried_in"]) + released - wk_spent, 2)
        conn.execute(
            "INSERT INTO fund_releases (station_id,week_start,person_days,excluded_days,daily_rate,suggested_amount,released_amount,override_reason,approved_by,approved_at,balance_carried_in,balance_carried_out) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, wk, target["person_days"], target["excluded_days"], DAILY_MESS_RATE, target["suggested_amount"], released, override_reason or None, user["name"], now_utc_iso(), target["balance_carried_in"], carried_out),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "approve_funds", "fund_releases", f"Approved Rs {int(released):,} for {wk} (suggested Rs {int(target['suggested_amount']):,})", "ACCOUNTS")
        return self._send_json(201, {"ok": True, "message": f"Approved Rs {int(released):,} for {target['station_name']} (week {wk})."})

    def _api_funds_approve_all(self) -> None:
        user = self._require_auth(("accounts",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        if not body.get("confirmed"):
            return self._send_error(400, "Tick the confirmation box before approving all waiting stations.")
        wk_raw = sanitize_str(body.get("week_start") or week_monday_iso(), 12)
        if not is_safe_date(wk_raw):
            return self._send_error(400, "Invalid week start date.")
        wk = snap_to_monday(wk_raw)
        wk_end = add_days(wk, 6)
        rows = self._compute_week_funds_rows(wk)
        waiting = [r for r in rows if r["status"] == "waiting"]
        if not waiting:
            return self._send_json(200, {"ok": True, "count": 0, "message": "No waiting stations to approve."})
        conn = get_conn()
        now = now_utc_iso()
        for t in waiting:
            wk_spent = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE station_id = ? AND date BETWEEN ? AND ?", (t["station_id"], wk, wk_end)).fetchone()[0] or 0)
            carried_out = round(float(t["balance_carried_in"]) + float(t["suggested_amount"]) - wk_spent, 2)
            conn.execute(
                "INSERT INTO fund_releases (station_id,week_start,person_days,excluded_days,daily_rate,suggested_amount,released_amount,override_reason,approved_by,approved_at,balance_carried_in,balance_carried_out) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (t["station_id"], wk, t["person_days"], t["excluded_days"], DAILY_MESS_RATE, t["suggested_amount"], t["suggested_amount"], None, user["name"], now, t["balance_carried_in"], carried_out),
            )
        conn.commit()
        log_audit_trail(user["name"], user["role"], None, "approve_funds_batch", "fund_releases", f"Batch approved {len(waiting)} waiting station(s) for week {wk}", "ACCOUNTS")
        return self._send_json(201, {"ok": True, "count": len(waiting), "message": f"Approved {len(waiting)} waiting station(s) at suggested amounts for week {wk}."})

    # ======================== SUPPLIERS (SHOPS) ========================
    def _api_suppliers_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "hq", "auditor", "accounts"))
        if not user:
            return
        conn = get_conn()
        if user["role"] in ("hq", "auditor", "accounts") and not qs.get("station_id"):
            sups = _rows_list(conn.execute("SELECT sp.*, s.name as station_name FROM suppliers sp JOIN stations s ON s.id = sp.station_id ORDER BY CASE sp.status WHEN 'pending' THEN 0 ELSE 1 END, sp.station_id, sp.id").fetchall())
        else:
            sid = self._resolve_station(user, qs.get("station_id"))
            sups = _rows_list(conn.execute("SELECT sp.*, s.name as station_name FROM suppliers sp JOIN stations s ON s.id = sp.station_id WHERE sp.station_id = ? ORDER BY sp.id ASC", (sid,)).fetchall())

        wk_param = qs.get("week_start")
        use_wk = bool(wk_param and wk_param != "all" and is_safe_date(wk_param))
        wk = snap_to_monday(wk_param) if use_wk else None
        wk_end = add_days(wk, 6) if wk else None
        for sp in sups:
            if wk:
                st_total = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE station_id = ? AND date >= ? AND date <= ?", (sp["station_id"], wk, wk_end)).fetchone()[0])
                purs = _rows_list(conn.execute(
                    "SELECT p.date, p.unit_price, p.usual_price, p.qty, p.total_amount, f.name as item_name, f.unit FROM purchases p JOIN food_items f ON f.id = p.item_id WHERE p.supplier_id = ? AND p.date >= ? AND p.date <= ? ORDER BY p.date DESC, p.id DESC LIMIT 12",
                    (sp["id"], wk, wk_end),
                ).fetchall())
                my_total = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE supplier_id = ? AND date >= ? AND date <= ?", (sp["id"], wk, wk_end)).fetchone()[0])
                p_cnt = int(conn.execute("SELECT COUNT(*) FROM purchases WHERE supplier_id = ? AND date >= ? AND date <= ?", (sp["id"], wk, wk_end)).fetchone()[0])
            else:
                st_total = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE station_id = ?", (sp["station_id"],)).fetchone()[0])
                purs = _rows_list(conn.execute(
                    "SELECT p.date, p.unit_price, p.usual_price, p.qty, p.total_amount, f.name as item_name, f.unit FROM purchases p JOIN food_items f ON f.id = p.item_id WHERE p.supplier_id = ? ORDER BY p.date DESC, p.id DESC LIMIT 12",
                    (sp["id"],),
                ).fetchall())
                my_total = float(conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM purchases WHERE supplier_id = ?", (sp["id"],)).fetchone()[0])
                p_cnt = int(conn.execute("SELECT COUNT(*) FROM purchases WHERE supplier_id = ?", (sp["id"],)).fetchone()[0])
            sp["total_spent"] = my_total
            sp["share_pct"] = round((my_total / st_total) * 100, 1) if st_total > 0 else 0.0
            sp["purchase_count"] = p_cnt
            sp["price_history"] = purs
        return self._send_json(200, {"suppliers": sups, "week_start": "all" if not use_wk else wk})

    def _api_suppliers_post(self) -> None:
        user = self._require_auth(("station_in_charge",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        name = sanitize_str(body.get("name"), 80)
        phone = sanitize_str(body.get("phone"), 30)
        if len(name) < 2:
            return self._send_error(400, "Enter the shop name.")
        if not is_valid_phone(phone):
            return self._send_error(400, "Enter a valid phone number (at least 10 digits).")
        conn = get_conn()
        seq = int(conn.execute("SELECT COUNT(*) FROM suppliers WHERE station_id = ?", (sid,)).fetchone()[0]) + 1
        code = f"{sid}-SUP-{seq:02d}"
        while conn.execute("SELECT 1 FROM suppliers WHERE code = ?", (code,)).fetchone():
            seq += 1
            code = f"{sid}-SUP-{seq:02d}"
        conn.execute(
            "INSERT INTO suppliers (code, station_id, name, phone, status, created_by, created_at) VALUES (?,?,?,?,'pending',?,?)",
            (code, sid, name, phone, user["name"], now_utc_iso()),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "add_supplier", "suppliers", f"Added shop {name} ({code}), waiting for HQ approval", f"DEV-{sid}-01")
        return self._send_json(201, {"ok": True, "code": code, "message": f"{name} added ({code}). Usable now; waiting for HQ approval."})

    def _api_supplier_approve(self, sup_id: int) -> None:
        user = self._require_auth(("hq",))
        if not user:
            return
        conn = get_conn()
        sp = conn.execute("SELECT * FROM suppliers WHERE id = ?", (sup_id,)).fetchone()
        if not sp:
            return self._send_error(404, "Supplier not found.")
        if sp["status"] == "approved":
            return self._send_json(200, {"ok": True, "message": "Supplier already approved."})
        conn.execute("UPDATE suppliers SET status='approved', approved_by=?, approved_at=? WHERE id=?", (user["name"], now_utc_iso(), sup_id))
        conn.commit()
        log_audit_trail(user["name"], user["role"], sp["station_id"], "approve_supplier", "suppliers", f"Approved shop {sp['name']} ({sp['code']})", "HQ-WEB-01")
        return self._send_json(200, {"ok": True, "message": f"{sp['name']} approved."})

    # ======================== PURCHASES & NO-BILL VOUCHER ========================
    def _api_purchases_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "hq", "auditor", "accounts"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        wk_param = qs.get("week_start")
        wk = snap_to_monday(wk_param) if (wk_param and wk_param != "all" and is_safe_date(wk_param)) else week_monday_iso()
        wk_end = add_days(wk, 6)
        conn = get_conn()
        st = conn.execute("SELECT price_index FROM stations WHERE id = ?", (sid,)).fetchone()
        pi = float(st["price_index"]) if st else 1.0
        if wk_param == "all":
            rows = _rows_list(conn.execute(
                """
                SELECT p.*, f.name as item_name, f.unit, sp.name as supplier_name, sp.code as supplier_code
                FROM purchases p
                JOIN food_items f ON f.id = p.item_id
                JOIN suppliers sp ON sp.id = p.supplier_id
                WHERE p.station_id = ?
                ORDER BY p.date DESC, p.id DESC LIMIT 60
                """,
                (sid,),
            ).fetchall())
        else:
            rows = _rows_list(conn.execute(
                """
                SELECT p.*, f.name as item_name, f.unit, sp.name as supplier_name, sp.code as supplier_code
                FROM purchases p
                JOIN food_items f ON f.id = p.item_id
                JOIN suppliers sp ON sp.id = p.supplier_id
                WHERE p.station_id = ? AND p.date >= ? AND p.date <= ?
                ORDER BY p.date DESC, p.id DESC LIMIT 60
                """,
                (sid, wk, wk_end),
            ).fetchall())
        for r in rows:
            # Exclude raw base64 data from list responses if oversized
            r["has_photo"] = bool(r.get("photo_data"))
            r.pop("photo_data", None)
            r["overprice_pct"] = round(((r["unit_price"] - r["usual_price"]) / r["usual_price"]) * 100, 1) if r["usual_price"] > 0 else 0.0

        usual_prices: dict[str, float] = {}
        for f in conn.execute("SELECT id, standard_price FROM food_items").fetchall():
            avg_row = conn.execute("SELECT AVG(unit_price) as a FROM purchases WHERE station_id = ? AND item_id = ?", (sid, f["id"])).fetchone()
            usual_prices[f["id"]] = round(float(avg_row["a"])) if (avg_row and avg_row["a"]) else round(float(f["standard_price"]) * pi)
        return self._send_json(200, {
            "station_id": sid,
            "week_start": "all" if wk_param == "all" else wk,
            "week_end": None if wk_param == "all" else wk_end,
            "purchases": rows,
            "usual_prices": usual_prices,
            "budget": compute_station_budget(sid, week_start=wk),
        })

    def _api_purchases_post(self) -> None:
        user = self._require_auth(("station_in_charge",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        item_id = sanitize_str(body.get("item_id"), 30)
        date_str = sanitize_str(body.get("date") or today_iso(), 12)
        proof_type = sanitize_str(body.get("proof_type"), 20)
        bill_no = sanitize_str(body.get("bill_no"), 50)
        photo_data = body.get("photo_data") if isinstance(body.get("photo_data"), str) else ""
        if len(photo_data) > 4_000_000:
            return self._send_error(400, "Photo is too large.")
        if not is_safe_date(date_str):
            return self._send_error(400, "Invalid date.")
        if proof_type not in ("printed", "handwritten", "no_bill"):
            return self._send_error(400, "Choose printed bill, handwritten receipt, or no bill (voucher).")

        try:
            supplier_id = int(body.get("supplier_id"))
            qty = float(body.get("qty"))
            unit_price = float(body.get("unit_price"))
        except Exception:
            return self._send_error(400, "Enter valid shop, quantity, and price.")
        if qty <= 0 or unit_price <= 0:
            return self._send_error(400, "Quantity and price must be greater than zero.")

        conn = get_conn()
        item = conn.execute("SELECT * FROM food_items WHERE id = ?", (item_id,)).fetchone()
        sup = conn.execute("SELECT * FROM suppliers WHERE id = ? AND station_id = ?", (supplier_id, sid)).fetchone()
        st = conn.execute("SELECT price_index FROM stations WHERE id = ?", (sid,)).fetchone()
        if not item or not sup:
            return self._send_error(400, "Selected item or shop was not found for this station.")

        usual_price = round(float(item["standard_price"]) * float(st["price_index"]))
        total_amount = round(qty * unit_price, 2)
        photo_hash = sha256_hex(photo_data) if photo_data else None
        weak_proof = 0
        voucher_no: str | None = None
        no_bill_reason: str | None = None
        second_checker: str | None = None

        if proof_type == "no_bill":
            no_bill_reason = sanitize_str(body.get("no_bill_reason"), 160)
            second_checker = sanitize_str(body.get("second_checker"), 80)
            if not no_bill_reason:
                return self._send_error(400, "Choose a reason why there is no bill.")
            if not second_checker:
                return self._send_error(400, "Select a second person who checked this purchase.")
            if is_same_person(user["name"], second_checker):
                return self._send_error(403, "Separation of duties: the second checker must be a different person from you.")
            if not body.get("both_checked"):
                return self._send_error(400, "Tick that both of you checked the shop, items, quantity, and price.")
            seq = int(conn.execute("SELECT COUNT(*) FROM purchases WHERE station_id = ? AND proof_type = 'no_bill'", (sid,)).fetchone()[0]) + 1
            voucher_no = f"NBV-{sid}-{seq:04d}"
            weak_proof = 1
        else:
            if not bill_no and not photo_data:
                return self._send_error(400, "Attach a photo of the bill or type the bill number before saving.")

        # 2-day repeated bill check
        dup_from = add_days(date_str, -2)
        dup_row = conn.execute(
            "SELECT id, date, bill_no FROM purchases WHERE station_id = ? AND supplier_id = ? AND item_id = ? AND ABS(total_amount - ?) < 1.0 AND date >= ? AND date <= ?",
            (sid, supplier_id, item_id, total_amount, dup_from, date_str),
        ).fetchone()
        dup_confirmed = 1 if body.get("duplicate_confirmed") else 0
        is_repeated = 0
        if dup_row:
            if not dup_confirmed:
                return self._send_error(
                    409,
                    f"Same shop, item, and amount (Rs {int(total_amount):,}) already saved on {dup_row['date']}. Tick the box to confirm this is a different purchase.",
                    {"repeated_warning": True},
                )
            is_repeated = 1

        now = now_utc_iso()
        photo_reused = False
        if photo_hash:
            if conn.execute("SELECT 1 FROM photo_registry WHERE photo_hash = ?", (photo_hash,)).fetchone():
                photo_reused = True
            else:
                conn.execute("INSERT INTO photo_registry VALUES (?,?,?,?)", (photo_hash, sid, f"purchase:{date_str}", now))

        conn.execute(
            """
            INSERT INTO purchases (station_id,date,item_id,supplier_id,qty,unit_price,usual_price,total_amount,proof_type,bill_no,voucher_no,photo_data,photo_hash,weak_proof,no_bill_reason,second_checker,duplicate_confirmed,is_repeated_flag,entered_by,device_id,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (sid, date_str, item_id, supplier_id, qty, unit_price, usual_price, total_amount, proof_type, bill_no or None, voucher_no, photo_data or None, photo_hash, weak_proof, no_bill_reason, second_checker, dup_confirmed, is_repeated, user["name"], f"DEV-{sid}-01", now),
        )
        conn.commit()
        budget_after = compute_station_budget(sid, week_start=snap_to_monday(date_str))
        label = voucher_no or bill_no or "photo bill"
        log_audit_trail(user["name"], user["role"], sid, "add_purchase", "purchases", f"Saved {qty} {item['unit']} {item['name']} for Rs {int(total_amount):,} ({proof_type}: {label}) — Remaining budget Rs {round(budget_after['remaining_budget']):,}", f"DEV-{sid}-01")
        msg = f"No-bill voucher {voucher_no} saved (weakest proof — flagged for officer review)." if weak_proof else f"Purchase saved ({label}). Budget reduced by Rs {int(total_amount):,} (Remaining: Rs {round(budget_after['remaining_budget']):,})."
        if budget_after["remaining_budget"] < 0:
            msg += " Warning: spending now exceeds total allocated budget."
        if photo_reused:
            msg += " Note: this photo fingerprint matches an earlier upload."
        return self._send_json(201, {"ok": True, "voucher_no": voucher_no, "weak_proof": bool(weak_proof), "photo_reused": photo_reused, "budget": budget_after, "message": msg})

    # ======================== RATION DELIVERY & STOCK ========================
    def _api_ration_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "committee", "hq", "auditor"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        wk_param = qs.get("week_start")
        wk = snap_to_monday(wk_param) if (wk_param and wk_param != "all" and is_safe_date(wk_param)) else week_monday_iso()
        wk_end = add_days(wk, 6)
        conn = get_conn()
        if wk_param == "all":
            rows = _rows_list(conn.execute(
                "SELECT d.*, f.name as item_name, f.unit FROM ration_deliveries d JOIN food_items f ON f.id = d.item_id WHERE d.station_id = ? ORDER BY d.date DESC, d.id DESC LIMIT 40",
                (sid,),
            ).fetchall())
        else:
            rows = _rows_list(conn.execute(
                "SELECT d.*, f.name as item_name, f.unit FROM ration_deliveries d JOIN food_items f ON f.id = d.item_id WHERE d.station_id = ? AND d.date >= ? AND d.date <= ? ORDER BY d.date DESC, d.id DESC LIMIT 40",
                (sid, wk, wk_end),
            ).fetchall())
        return self._send_json(200, {"station_id": sid, "week_start": "all" if wk_param == "all" else wk, "week_end": None if wk_param == "all" else wk_end, "deliveries": rows})

    def _api_ration_post(self) -> None:
        user = self._require_auth(("station_in_charge", "committee"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        item_id = sanitize_str(body.get("item_id"), 30)
        date_str = sanitize_str(body.get("date") or today_iso(), 12)
        checker_1 = sanitize_str(body.get("checker_1"), 80)
        checker_2 = sanitize_str(body.get("checker_2"), 80)
        if not is_safe_date(date_str):
            return self._send_error(400, "Invalid date.")
        try:
            qty_sent = float(body.get("qty_sent"))
            qty_weighed = float(body.get("qty_weighed"))
        except Exception:
            return self._send_error(400, "Enter valid sent and weighed quantities.")
        if qty_sent <= 0 or qty_weighed < 0:
            return self._send_error(400, "Quantities must be positive.")
        if not checker_1 or not checker_2:
            return self._send_error(400, "Select two checkers who watched the weighing.")
        if is_same_person(checker_1, checker_2):
            return self._send_error(403, "Separation of duties: Checker 1 and Checker 2 must be two different people.")
        if not body.get("both_watched"):
            return self._send_error(400, "Tick that both checkers watched the weighing.")

        conn = get_conn()
        item = conn.execute("SELECT * FROM food_items WHERE id = ?", (item_id,)).fetchone()
        if not item:
            return self._send_error(400, "Invalid ration item.")
        shortage_qty = round(qty_sent - qty_weighed, 2)
        shortage_pct = round((shortage_qty / qty_sent) * 100, 2)
        is_flag = 1 if shortage_pct > 1.0 else 0
        conn.execute(
            "INSERT INTO ration_deliveries (station_id,date,item_id,qty_sent,qty_weighed,shortage_qty,shortage_pct,is_shortage_flag,checker_1,checker_2,entered_by,device_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, date_str, item_id, qty_sent, qty_weighed, shortage_qty, shortage_pct, is_flag, checker_1, checker_2, user["name"], f"DEV-{sid}-01", now_utc_iso()),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "ration_delivery", "ration_deliveries", f"{item['name']}: sent {qty_sent} / weighed {qty_weighed} ({shortage_pct:.1f}% short). Checkers: {checker_1}, {checker_2}", f"DEV-{sid}-01")
        msg = f"Short by {shortage_qty:.1f} {item['unit']} ({shortage_pct:.1f}%) — reported to HQ and weighed qty added to stock." if is_flag else f"Delivery saved (matches note). Weighed {qty_weighed} {item['unit']} added to stock."
        return self._send_json(201, {"ok": True, "is_shortage_flag": bool(is_flag), "shortage_pct": shortage_pct, "message": msg})

    def _api_stock_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "cook", "committee", "hq", "auditor"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        wk_param = qs.get("week_start")
        wk = snap_to_monday(wk_param) if (wk_param and is_safe_date(wk_param)) else week_monday_iso()
        wk_end = add_days(wk, 6)
        items = compute_stock_ledger(sid, as_of_date=wk_end)
        conn = get_conn()
        waste = _rows_list(conn.execute(
            "SELECT w.*, f.name as item_name, f.unit FROM waste_logs w JOIN food_items f ON f.id = w.item_id WHERE w.station_id = ? AND w.date >= ? AND w.date <= ? ORDER BY w.id DESC LIMIT 30",
            (sid, wk, wk_end),
        ).fetchall())
        usage_logs = _rows_list(conn.execute(
            "SELECT u.*, f.name as item_name, f.unit FROM stock_usage_logs u JOIN food_items f ON f.id = u.item_id WHERE u.station_id = ? AND u.date >= ? AND u.date <= ? ORDER BY u.id DESC LIMIT 60",
            (sid, wk, wk_end),
        ).fetchall())
        summary = {
            "low_count": sum(1 for x in items if x["status"] == "low"),
            "amber_count": sum(1 for x in items if x["status"] == "amber"),
            "enough_count": sum(1 for x in items if x["status"] == "enough"),
        }
        return self._send_json(200, {
            "station_id": sid,
            "week_start": wk,
            "week_end": wk_end,
            "as_of": wk_end,
            "items": items,
            "waste_logs": waste,
            "usage_logs": usage_logs,
            "budget": compute_station_budget(sid, week_start=wk),
            "summary": summary,
        })

    def _api_stock_waste_post(self) -> None:
        user = self._require_auth(("station_in_charge", "cook"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        item_id = sanitize_str(body.get("item_id"), 30)
        reason = sanitize_str(body.get("reason"), 200)
        try:
            qty = float(body.get("qty"))
        except Exception:
            return self._send_error(400, "Enter a valid waste quantity.")
        if qty <= 0 or not reason:
            return self._send_error(400, "Enter waste quantity and reason.")
        conn = get_conn()
        if not conn.execute("SELECT 1 FROM food_items WHERE id = ?", (item_id,)).fetchone():
            return self._send_error(400, "Invalid item.")
        date_raw = sanitize_str(body.get("date") or today_iso(), 12)
        waste_date = date_raw if is_safe_date(date_raw) else today_iso()
        conn.execute(
            "INSERT INTO waste_logs (station_id,date,item_id,qty,reason,entered_by,created_at) VALUES (?,?,?,?,?,?,?)",
            (sid, waste_date, item_id, qty, reason, user["name"], now_utc_iso()),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "log_waste", "waste_logs", f"Waste {qty} of {item_id} ({waste_date}): {reason}", f"DEV-{sid}-01")
        return self._send_json(201, {"ok": True, "message": "Waste logged and stock updated."})

    # ======================== MENU PLANNING ========================
    def _api_menus_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor", "station_in_charge", "cook"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        wk_raw = qs.get("week_start")
        wk = snap_to_monday(wk_raw) if (wk_raw and is_safe_date(wk_raw)) else week_monday_iso()
        conn = get_conn()
        row = conn.execute("SELECT * FROM weekly_menus WHERE station_id = ? AND week_start = ?", (sid, wk)).fetchone()
        saved_weeks = [
            {"week_start": r["week_start"], "status": r["status"], "approved_by": r["approved_by"]}
            for r in conn.execute(
                "SELECT week_start, status, approved_by FROM weekly_menus WHERE station_id = ? ORDER BY week_start DESC LIMIT 16",
                (sid,),
            ).fetchall()
        ]
        if not row:
            return self._send_json(200, {"station_id": sid, "week_start": wk, "menu": None, "saved_weeks": saved_weeks})
        menu = dict(row)
        menu["weather_summary"] = json.loads(menu.pop("weather_summary_json"))
        menu["plan"] = json.loads(menu.pop("plan_json"))
        menu["shopping_list"] = json.loads(menu.pop("shopping_list_json"))
        menu["stats"] = json.loads(menu.pop("stats_json"))
        return self._send_json(200, {"station_id": sid, "week_start": wk, "menu": menu, "saved_weeks": saved_weeks})

    def _api_menus_weather(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor", "station_in_charge", "cook"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        mode = sanitize_str(qs.get("mode") or "normal", 24)
        return self._send_json(200, {"station_id": sid, "weather": get_station_weather(sid, mode)})

    def _api_menus_generate(self) -> None:
        user = self._require_auth(("hq",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        wk_raw = sanitize_str(body.get("week_start") or week_monday_iso(), 12)
        body["station_id"] = sid
        body["week_start"] = snap_to_monday(wk_raw) if is_safe_date(wk_raw) else week_monday_iso()
        result = generate_weekly_menu(body)
        return self._send_json(200, result)

    def _api_menus_save(self) -> None:
        user = self._require_auth(("hq",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = sanitize_str(body.get("station_id"), 10)
        wk_raw = sanitize_str(body.get("week_start") or week_monday_iso(), 12)
        if not is_safe_date(wk_raw):
            return self._send_error(400, "Invalid week start date.")
        wk = snap_to_monday(wk_raw)
        status = sanitize_str(body.get("status") or "draft", 20)
        if status not in ("draft", "approved"):
            return self._send_error(400, "Status must be draft or approved.")
        if not isinstance(body.get("plan"), dict):
            return self._send_error(400, "Menu plan is required.")
        conn = get_conn()
        st = conn.execute("SELECT id, name, short_name FROM stations WHERE id = ?", (sid,)).fetchone()
        if not st:
            return self._send_error(404, f"Station '{sid}' not found.")
        now = now_utc_iso()
        approved_by = user["name"] if status == "approved" else None
        approved_at = now if status == "approved" else None
        conn.execute(
            """
            INSERT INTO weekly_menus (station_id,week_start,status,target_calories,budget_per_day,location_importance,activity_profile,weather_mode,weather_summary_json,plan_json,shopping_list_json,stats_json,created_by,created_at,approved_by,approved_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(station_id, week_start) DO UPDATE SET
              status=excluded.status, target_calories=excluded.target_calories, budget_per_day=excluded.budget_per_day,
              location_importance=excluded.location_importance, activity_profile=excluded.activity_profile, weather_mode=excluded.weather_mode,
              weather_summary_json=excluded.weather_summary_json, plan_json=excluded.plan_json, shopping_list_json=excluded.shopping_list_json,
              stats_json=excluded.stats_json, approved_by=excluded.approved_by, approved_at=excluded.approved_at
            """,
            (
                sid, wk, status, int(body.get("target_calories", 2800)), float(body.get("budget_per_day", 450)),
                sanitize_str(body.get("location_importance") or "balanced", 20),
                sanitize_str(body.get("activity_profile") or "standard", 30),
                sanitize_str(body.get("weather_mode") or "normal", 24),
                json.dumps(body.get("weather") or {}), json.dumps(body["plan"]),
                json.dumps(body.get("shopping_list") or []), json.dumps(body.get("stats") or {}),
                user["name"], now, approved_by, approved_at,
            ),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "save_menu", "weekly_menus", f"Saved {status} menu for {st['short_name']} ({sid}) week {wk}", "HQ-WEB-01")
        return self._send_json(201, {
            "ok": True,
            "station_id": sid,
            "week_start": wk,
            "status": status,
            "approved_by": approved_by,
            "approved_at": approved_at,
            "message": f"Menu {'approved and pushed to ' + st['short_name'] if status == 'approved' else 'saved as draft for ' + st['short_name']} (week {wk} to {add_days(wk, 6)}).",
        })

    def _api_menus_save_all(self) -> None:
        user = self._require_auth(("hq",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        if not body.get("confirmed"):
            return self._send_error(400, "Confirm before applying this menu to all stations.")
        wk_raw = sanitize_str(body.get("week_start") or week_monday_iso(), 12)
        if not is_safe_date(wk_raw):
            return self._send_error(400, "Invalid week start date.")
        wk = snap_to_monday(wk_raw)
        status = sanitize_str(body.get("status") or "approved", 20)
        if status not in ("draft", "approved"):
            return self._send_error(400, "Status must be draft or approved.")
        if not isinstance(body.get("plan"), dict):
            return self._send_error(400, "Menu plan is required.")
        conn = get_conn()
        stations = conn.execute("SELECT id FROM stations ORDER BY id ASC").fetchall()
        now = now_utc_iso()
        approved_by = user["name"] if status == "approved" else None
        approved_at = now if status == "approved" else None
        params_common = (
            status, int(body.get("target_calories", 2800)), float(body.get("budget_per_day", 450)),
            sanitize_str(body.get("location_importance") or "balanced", 20),
            sanitize_str(body.get("activity_profile") or "standard", 30),
            sanitize_str(body.get("weather_mode") or "normal", 24),
            json.dumps(body.get("weather") or {}), json.dumps(body["plan"]),
            json.dumps(body.get("shopping_list") or []), json.dumps(body.get("stats") or {}),
            user["name"], now, approved_by, approved_at,
        )
        for st in stations:
            conn.execute(
                """
                INSERT INTO weekly_menus (station_id,week_start,status,target_calories,budget_per_day,location_importance,activity_profile,weather_mode,weather_summary_json,plan_json,shopping_list_json,stats_json,created_by,created_at,approved_by,approved_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(station_id, week_start) DO UPDATE SET
                  status=excluded.status, target_calories=excluded.target_calories, budget_per_day=excluded.budget_per_day,
                  location_importance=excluded.location_importance, activity_profile=excluded.activity_profile, weather_mode=excluded.weather_mode,
                  weather_summary_json=excluded.weather_summary_json, plan_json=excluded.plan_json, shopping_list_json=excluded.shopping_list_json,
                  stats_json=excluded.stats_json, approved_by=excluded.approved_by, approved_at=excluded.approved_at
                """,
                (st["id"], wk, *params_common),
            )
        conn.commit()
        log_audit_trail(user["name"], user["role"], "ALL", "save_menu_all", "weekly_menus", f"Saved {status} menu across all {len(stations)} stations for week {wk}", "HQ-WEB-01")
        return self._send_json(201, {
            "ok": True,
            "count": len(stations),
            "week_start": wk,
            "status": status,
            "approved_by": approved_by,
            "approved_at": approved_at,
            "message": f"Menu {'approved and pushed' if status == 'approved' else 'saved as draft'} for all {len(stations)} stations (week {wk} to {add_days(wk, 6)}).",
        })

    # ======================== MEAL SERVICE LOG ========================
    def _api_meals_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("cook", "station_in_charge", "hq", "auditor"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        date_str = qs.get("date") if is_safe_date(qs.get("date")) else today_iso()
        conn = get_conn()
        planned = _get_station_menu_for_date(sid, date_str)
        present_cnt, att_locked = _get_present_headcount_info(sid, date_str)
        logs = _rows_list(conn.execute("SELECT * FROM meal_logs WHERE station_id = ? AND date = ? ORDER BY id ASC", (sid, date_str)).fetchall())
        usage_rows = _rows_list(conn.execute(
            "SELECT u.*, f.name as item_name, f.unit FROM stock_usage_logs u JOIN food_items f ON f.id = u.item_id WHERE u.station_id = ? AND u.date = ? ORDER BY u.id ASC",
            (sid, date_str),
        ).fetchall())
        usage_by_meal: dict[int, list[dict[str, Any]]] = {}
        for u in usage_rows:
            if u.get("meal_log_id") is not None:
                usage_by_meal.setdefault(int(u["meal_log_id"]), []).append(u)
        for l in logs:
            l["has_photo"] = bool(l.get("photo_data"))
            l.pop("photo_data", None)
            ded = usage_by_meal.get(int(l["id"]), [])
            l["stock_deductions"] = ded
            l["meal_stock_cost"] = round(sum(float(x["total_cost"]) for x in ded), 2)

        dishes_raw = conn.execute("SELECT id, name, meal_type, calories, cost_rs, ingredients_json FROM dishes ORDER BY meal_type, name").fetchall()
        food_meta = {r["id"]: {"name": r["name"], "unit": r["unit"], "standard_price": float(r["standard_price"])} for r in conn.execute("SELECT id, name, unit, standard_price FROM food_items").fetchall()}
        dishes = []
        for dr in dishes_raw:
            ings = json.loads(dr["ingredients_json"])
            enriched = [
                {
                    "item_id": i["item_id"],
                    "item_name": food_meta.get(i["item_id"], {}).get("name", i["item_id"]),
                    "unit": food_meta.get(i["item_id"], {}).get("unit", "kg"),
                    "qty_per_person": float(i["qty_per_person"]),
                    "standard_price": food_meta.get(i["item_id"], {}).get("standard_price", 100.0),
                }
                for i in ings
            ]
            dishes.append({
                "id": dr["id"],
                "name": dr["name"],
                "meal_type": dr["meal_type"],
                "calories": dr["calories"],
                "cost_rs": dr["cost_rs"],
                "ingredients": enriched,
            })

        return self._send_json(200, {
            "station_id": sid,
            "date": date_str,
            "planned_menu": planned,
            "people_present": present_cnt,
            "attendance_locked": att_locked,
            "logs": logs,
            "dishes": dishes,
            "budget": compute_station_budget(sid, week_start=snap_to_monday(date_str)),
        })

    def _api_meals_post(self) -> None:
        user = self._require_auth(("station_in_charge", "cook"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        date_str = sanitize_str(body.get("date") or today_iso(), 12)
        meal_type = sanitize_str(body.get("meal_type"), 20).lower()
        served_as_planned = 1 if body.get("served_as_planned", True) else 0
        actual_menu = sanitize_str(body.get("actual_menu"), 200)
        deviation_reason = sanitize_str(body.get("deviation_reason"), 240)
        dish_id = sanitize_str(body.get("dish_id"), 20)
        photo_data = body.get("photo_data") if isinstance(body.get("photo_data"), str) else ""
        if len(photo_data) > 4_000_000:
            return self._send_error(400, "Photo is too large.")
        if meal_type not in MEAL_TYPES:
            return self._send_error(400, "Choose breakfast, lunch, or dinner.")
        if not is_safe_date(date_str):
            return self._send_error(400, "Invalid date.")
        try:
            people_served = int(body.get("people_served"))
        except Exception:
            return self._send_error(400, "Enter number of people served.")
        if people_served <= 0:
            return self._send_error(400, "People served must be at least 1.")

        conn = get_conn()
        planned_obj = _get_station_menu_for_date(sid, date_str)
        planned_menu = planned_obj.get(meal_type, "Approved meal")
        if not served_as_planned:
            if not actual_menu and dish_id:
                drow = conn.execute("SELECT name FROM dishes WHERE id = ?", (dish_id,)).fetchone()
                if drow:
                    actual_menu = drow["name"]
            if not actual_menu or not deviation_reason:
                return self._send_error(400, "Enter what was actually served and the reason for the change.")
        else:
            actual_menu = planned_menu
            deviation_reason = ""

        if conn.execute("SELECT 1 FROM meal_logs WHERE station_id = ? AND date = ? AND meal_type = ?", (sid, date_str, meal_type)).fetchone():
            return self._send_error(409, f"{meal_type.title()} is already logged for {date_str}.")

        people_present = _get_present_headcount(sid, date_str)
        photo_hash = sha256_hex(photo_data) if photo_data else None
        photo_reused = 0
        now = now_utc_iso()
        if photo_hash:
            existing = conn.execute("SELECT station_id, context FROM photo_registry WHERE photo_hash = ?", (photo_hash,)).fetchone()
            if existing:
                photo_reused = 1
            else:
                conn.execute("INSERT INTO photo_registry VALUES (?,?,?,?)", (photo_hash, sid, f"meal_log:{date_str}:{meal_type}", now))

        cur = conn.execute(
            "INSERT INTO meal_logs (station_id,date,meal_type,planned_menu,served_as_planned,actual_menu,deviation_reason,people_served,people_present,photo_data,photo_hash,photo_reused_flag,entered_by,device_id,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (sid, date_str, meal_type, planned_menu, served_as_planned, actual_menu, deviation_reason or None, people_served, people_present, photo_data or None, photo_hash, photo_reused, user["name"], f"DEV-{sid}-{'SI' if user['role'] == 'station_in_charge' else 'COOK'}", now),
        )
        meal_log_id = cur.lastrowid

        # Match dish ingredients for exact stock & value deduction
        deductions, total_meal_cost = self._apply_meal_stock_deductions(
            conn, sid, date_str, meal_log_id, meal_type, dish_id, actual_menu, people_served, now,
        )

        conn.commit()
        budget_after = compute_station_budget(sid, week_start=snap_to_monday(date_str))
        hc_var = abs(people_served - people_present) / max(1, people_present) > 0.15
        log_audit_trail(user["name"], user["role"], sid, "log_meal", "meal_logs", f"Logged {meal_type} ({people_served} served, {actual_menu}) — deducted {len(deductions)} stock item(s), Rs {round(total_meal_cost):,} value{' [deviation]' if not served_as_planned else ''}{' [photo reused]' if photo_reused else ''}", f"DEV-{sid}-{'SI' if user['role'] == 'station_in_charge' else 'COOK'}")
        msg = f"{meal_type.title()} saved ({people_served} served). Deducted {len(deductions)} stock item(s) worth Rs {round(total_meal_cost):,}."
        if photo_reused:
            msg += " Flagged: photo matches an earlier upload."
        if hc_var:
            msg += f" Notice: headcount differs >15% from present staff ({people_present})."
        return self._send_json(201, {
            "ok": True,
            "photo_reused": bool(photo_reused),
            "headcount_flag": hc_var,
            "stock_deductions": deductions,
            "total_meal_cost": round(total_meal_cost, 2),
            "budget": budget_after,
            "message": msg,
        })

    def _apply_meal_stock_deductions(
        self,
        conn: Any,
        sid: str,
        date_str: str,
        meal_log_id: int,
        meal_type: str,
        dish_id: str,
        actual_menu: str,
        people_served: int,
        now: str,
    ) -> tuple[list[dict[str, Any]], float]:
        matched_dish = None
        if dish_id:
            matched_dish = conn.execute("SELECT * FROM dishes WHERE id = ?", (dish_id,)).fetchone()
        if not matched_dish:
            matched_dish = conn.execute("SELECT * FROM dishes WHERE LOWER(name) = LOWER(?)", (actual_menu,)).fetchone()
        if not matched_dish:
            matched_dish = conn.execute("SELECT * FROM dishes WHERE meal_type = ? ORDER BY ABS(cost_rs - 130) ASC LIMIT 1", (meal_type,)).fetchone()

        food_meta = {
            r["id"]: {"name": r["name"], "unit": r["unit"], "standard_price": float(r["standard_price"])}
            for r in conn.execute("SELECT id, name, unit, standard_price FROM food_items").fetchall()
        }
        deductions: list[dict[str, Any]] = []
        total_meal_cost = 0.0
        if matched_dish:
            ings = json.loads(matched_dish["ingredients_json"])
            for ing in ings:
                iid = ing["item_id"]
                q_used = round(people_served * float(ing["qty_per_person"]), 2)
                if q_used <= 0:
                    continue
                fm = food_meta.get(iid, {"name": iid, "unit": "kg", "standard_price": 100.0})
                u_cost = fm["standard_price"]
                t_cost = round(q_used * u_cost, 2)
                total_meal_cost += t_cost
                conn.execute(
                    "INSERT INTO stock_usage_logs (station_id,date,meal_log_id,item_id,qty_used,unit_cost,total_cost,dish_name,people_served,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (sid, date_str, meal_log_id, iid, q_used, u_cost, t_cost, actual_menu, people_served, now),
                )
                deductions.append({"item_id": iid, "item_name": fm["name"], "unit": fm["unit"], "qty_used": q_used, "total_cost": t_cost})
        return deductions, round(total_meal_cost, 2)

    def _api_meals_update(self, meal_id: int) -> None:
        user = self._require_auth(("station_in_charge", "cook"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        conn = get_conn()
        row = conn.execute("SELECT * FROM meal_logs WHERE id = ?", (meal_id,)).fetchone()
        if not row:
            return self._send_error(404, "Meal log not found.")
        sid = row["station_id"]
        if user.get("station_id") and sid != user["station_id"]:
            return self._send_error(403, "You can only edit meals for your own station.")

        date_str = row["date"]
        meal_type = row["meal_type"]
        old_menu = row["actual_menu"]
        old_served = int(row["people_served"])
        planned_menu = row["planned_menu"]

        served_as_planned = 1 if body.get("served_as_planned", bool(row["served_as_planned"])) else 0
        actual_menu = sanitize_str(body.get("actual_menu"), 200)
        deviation_reason = sanitize_str(body.get("deviation_reason"), 240)
        dish_id = sanitize_str(body.get("dish_id"), 20)
        photo_data = body.get("photo_data") if isinstance(body.get("photo_data"), str) else ""
        if len(photo_data) > 4_000_000:
            return self._send_error(400, "Photo is too large.")
        try:
            people_served = int(body.get("people_served"))
        except Exception:
            return self._send_error(400, "Enter number of people served.")
        if people_served <= 0:
            return self._send_error(400, "People served must be at least 1.")

        if not served_as_planned:
            if not actual_menu and dish_id:
                drow = conn.execute("SELECT name FROM dishes WHERE id = ?", (dish_id,)).fetchone()
                if drow:
                    actual_menu = drow["name"]
            if not actual_menu or not deviation_reason:
                return self._send_error(400, "Enter what was actually served and the reason for the change.")
        else:
            actual_menu = planned_menu
            deviation_reason = ""

        people_present = _get_present_headcount(sid, date_str)
        now = now_utc_iso()
        photo_hash = row["photo_hash"]
        photo_reused = int(row["photo_reused_flag"] or 0)
        new_photo_data = row["photo_data"]
        if photo_data:
            new_photo_data = photo_data
            photo_hash = sha256_hex(photo_data)
            existing_ph = conn.execute(
                "SELECT context FROM photo_registry WHERE photo_hash = ?", (photo_hash,),
            ).fetchone()
            if existing_ph and existing_ph["context"] != f"meal_log:{date_str}:{meal_type}":
                photo_reused = 1
            elif not existing_ph:
                photo_reused = 0
                conn.execute("INSERT INTO photo_registry VALUES (?,?,?,?)", (photo_hash, sid, f"meal_log:{date_str}:{meal_type}", now))

        conn.execute(
            """
            UPDATE meal_logs
            SET served_as_planned = ?, actual_menu = ?, deviation_reason = ?,
                people_served = ?, people_present = ?, photo_data = ?,
                photo_hash = ?, photo_reused_flag = ?
            WHERE id = ?
            """,
            (served_as_planned, actual_menu, deviation_reason or None, people_served, people_present, new_photo_data, photo_hash, photo_reused, meal_id),
        )
        conn.execute("DELETE FROM stock_usage_logs WHERE meal_log_id = ?", (meal_id,))
        deductions, total_meal_cost = self._apply_meal_stock_deductions(
            conn, sid, date_str, meal_id, meal_type, dish_id, actual_menu, people_served, now,
        )
        conn.commit()

        budget_after = compute_station_budget(sid, week_start=snap_to_monday(date_str))
        hc_var = abs(people_served - people_present) / max(1, people_present) > 0.15
        log_audit_trail(
            user["name"], user["role"], sid, "update_meal", "meal_logs",
            f"Updated {meal_type} on {date_str}: '{old_menu}' ({old_served}) -> '{actual_menu}' ({people_served}), stock value Rs {round(total_meal_cost):,}",
            f"DEV-{sid}-{'SI' if user['role'] == 'station_in_charge' else 'COOK'}",
        )
        msg = f"Updated {meal_type} on {date_str} ({people_served} served). Recalculated {len(deductions)} stock item(s) worth Rs {round(total_meal_cost):,}."
        if photo_reused:
            msg += " Flagged: photo matches an earlier upload."
        if hc_var:
            msg += f" Notice: headcount differs >15% from present staff ({people_present})."
        return self._send_json(200, {
            "ok": True,
            "meal_id": meal_id,
            "photo_reused": bool(photo_reused),
            "headcount_flag": hc_var,
            "stock_deductions": deductions,
            "total_meal_cost": total_meal_cost,
            "budget": budget_after,
            "message": msg,
        })

    # ======================== SUNDAY COUNT ========================
    def _api_sunday_count_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("committee", "hq", "auditor"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        wk = snap_to_monday(qs.get("week_start")) if is_safe_date(qs.get("week_start")) else week_monday_iso()
        book_cash, book_stock_val, items = _get_book_cash_and_stock(sid, wk)
        conn = get_conn()
        saved = _row_dict(conn.execute("SELECT * FROM sunday_counts WHERE station_id = ? AND week_start = ?", (sid, wk)).fetchone())
        if saved:
            saved["items"] = json.loads(saved.pop("items_json"))
        history = _rows_list(conn.execute("SELECT week_start, book_cash, counted_cash, cash_diff_pct, stock_diff_pct, signer_1, signer_2, flagged_to_hq, on_time, signed_at FROM sunday_counts WHERE station_id = ? ORDER BY week_start DESC LIMIT 8", (sid,)).fetchall())
        return self._send_json(200, {
            "station_id": sid,
            "week_start": wk,
            "book_cash": book_cash,
            "book_stock_value": book_stock_val,
            "items": items,
            "saved_count": saved,
            "history": history,
        })

    def _api_sunday_count_post(self) -> None:
        user = self._require_auth(("committee",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        wk_raw = sanitize_str(body.get("week_start") or week_monday_iso(), 12)
        if not is_safe_date(wk_raw):
            return self._send_error(400, "Invalid week start date.")
        wk = snap_to_monday(wk_raw)
        signer_2 = sanitize_str(body.get("signer_2"), 80)
        if not signer_2:
            return self._send_error(400, "Select the second committee member.")
        if is_same_person(user["name"], signer_2):
            return self._send_error(403, "Separation of duties: the second signer must be a different committee member.")
        if not body.get("confirmed"):
            return self._send_error(400, "Tick that both of you counted together and the figures are correct.")
        conn = get_conn()
        if conn.execute("SELECT 1 FROM sunday_counts WHERE station_id = ? AND week_start = ?", (sid, wk)).fetchone():
            return self._send_error(409, f"Sunday count for week {wk} is already signed.")
        book_cash, book_stock_val, items = _get_book_cash_and_stock(sid, wk)
        try:
            counted_cash = float(body.get("counted_cash"))
        except Exception:
            return self._send_error(400, "Enter a valid cash counted amount.")
        counted_items = body.get("items") or {}
        counted_stock_val = 0.0
        for it in items:
            iid = it["item_id"]
            val = float(counted_items.get(iid, it["book_qty"]))
            counted_stock_val += max(0.0, val) * it["standard_price"]
        counted_stock_val = round(counted_stock_val)
        cash_diff = round(counted_cash - book_cash)
        cash_diff_pct = round((cash_diff / max(1.0, book_cash)) * 100, 2)
        stock_diff = round(counted_stock_val - book_stock_val)
        stock_diff_pct = round((stock_diff / max(1.0, book_stock_val)) * 100, 2)
        flagged = 1 if (abs(cash_diff_pct) > 1.0 or abs(stock_diff_pct) > 2.0) else 0
        conn.execute(
            "INSERT INTO sunday_counts (station_id,week_start,book_cash,counted_cash,cash_diff,cash_diff_pct,book_stock_value,counted_stock_value,stock_diff,stock_diff_pct,items_json,signer_1,signer_2,on_time,flagged_to_hq,signed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?)",
            (sid, wk, book_cash, counted_cash, cash_diff, cash_diff_pct, book_stock_val, counted_stock_val, stock_diff, stock_diff_pct, json.dumps(counted_items), user["name"], signer_2, flagged, now_utc_iso()),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "sunday_count", "sunday_counts", f"Signed weekly count ({wk}). Cash diff {cash_diff_pct:.2f}%, Stock diff {stock_diff_pct:.2f}%. Signer 2: {signer_2}", "COMMITTEE")
        msg = "Weekly report signed and flagged to HQ for review due to difference above threshold." if flagged else "Weekly report signed. Cash and stock match books within threshold."
        return self._send_json(201, {"ok": True, "flagged_to_hq": bool(flagged), "message": msg})

    # ======================== HQ OVERVIEW & DOSSIER ========================
    def _api_hq_overview(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor"))
        if not user:
            return
        wk_start = snap_to_monday(qs.get("week_start")) if is_safe_date(qs.get("week_start")) else week_monday_iso()
        wk_end = add_days(wk_start, 6)

        conn = get_conn()
        station_rows = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM stations ORDER BY id ASC").fetchall()}
        scores = compute_all_warning_scores(week_start=wk_start)

        # Batch-load weekly operational aggregates for fast response
        p_agg: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            """
            SELECT station_id,
                   COUNT(*) as cnt,
                   COALESCE(SUM(total_amount), 0) as spend,
                   SUM(CASE WHEN weak_proof = 1 THEN 1 ELSE 0 END) as weak_cnt,
                   SUM(CASE WHEN usual_price > 0 AND unit_price > usual_price * 1.25 THEN 1 ELSE 0 END) as high_price_cnt,
                   SUM(CASE WHEN is_repeated_flag = 1 THEN 1 ELSE 0 END) as rep_cnt
            FROM purchases
            WHERE date >= ? AND date <= ?
            GROUP BY station_id
            """,
            (wk_start, wk_end),
        ).fetchall():
            p_agg[r["station_id"]] = dict(r)

        d_agg: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            """
            SELECT station_id,
                   COUNT(*) as cnt,
                   SUM(CASE WHEN is_shortage_flag = 1 THEN 1 ELSE 0 END) as short_cnt,
                   COALESCE(MAX(shortage_pct), 0) as max_short_pct
            FROM ration_deliveries
            WHERE date >= ? AND date <= ?
            GROUP BY station_id
            """,
            (wk_start, wk_end),
        ).fetchall():
            d_agg[r["station_id"]] = dict(r)

        m_agg: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            """
            SELECT station_id,
                   COUNT(*) as cnt,
                   COALESCE(SUM(people_served), 0) as served,
                   SUM(CASE WHEN served_as_planned = 0 THEN 1 ELSE 0 END) as dev_cnt,
                   SUM(CASE WHEN photo_reused_flag = 1 THEN 1 ELSE 0 END) as reused_cnt
            FROM meal_logs
            WHERE date >= ? AND date <= ?
            GROUP BY station_id
            """,
            (wk_start, wk_end),
        ).fetchall():
            m_agg[r["station_id"]] = dict(r)

        att_agg: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            """
            SELECT station_id, COUNT(DISTINCT date) as days_logged
            FROM attendance_locks
            WHERE date >= ? AND date <= ?
            GROUP BY station_id
            """,
            (wk_start, wk_end),
        ).fetchall():
            att_agg[r["station_id"]] = dict(r)

        fb_agg: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            """
            SELECT station_id, COUNT(*) as cnt, AVG(rating) as avg_r
            FROM meal_feedback
            WHERE date >= ? AND date <= ?
            GROUP BY station_id
            """,
            (wk_start, wk_end),
        ).fetchall():
            cnt = int(r["cnt"])
            fb_agg[r["station_id"]] = {
                "count": cnt,
                "avg": round(float(r["avg_r"]), 2) if cnt >= 5 and r["avg_r"] is not None else None,
            }

        f_agg: dict[str, dict[str, int]] = {}
        for r in conn.execute(
            """
            SELECT station_id,
                   COUNT(*) as raised_cnt,
                   SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END) as open_cnt,
                   SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END) as overdue_cnt,
                   SUM(CASE WHEN status = 'closed' THEN 1 ELSE 0 END) as closed_cnt
            FROM audit_findings
            WHERE week_start = ?
            GROUP BY station_id
            """,
            (wk_start,),
        ).fetchall():
            f_agg[r["station_id"]] = {
                "raised": int(r["raised_cnt"] or 0),
                "open": int(r["open_cnt"] or 0),
                "overdue": int(r["overdue_cnt"] or 0),
                "closed": int(r["closed_cnt"] or 0),
            }

        v_agg: dict[str, dict[str, int]] = {}
        for r in conn.execute(
            """
            SELECT station_id,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as comp_cnt,
                   SUM(CASE WHEN status = 'scheduled' THEN 1 ELSE 0 END) as sched_cnt
            FROM audit_visits
            WHERE COALESCE(week_start, substr(visit_date,1,10)) >= ? AND COALESCE(week_start, substr(visit_date,1,10)) <= ?
            GROUP BY station_id
            """,
            (wk_start, wk_end),
        ).fetchall():
            v_agg[r["station_id"]] = {"completed": int(r["comp_cnt"] or 0), "scheduled": int(r["sched_cnt"] or 0)}

        fr_agg: dict[str, float] = {}
        for r in conn.execute("SELECT station_id, released_amount FROM fund_releases WHERE week_start = ?", (wk_start,)).fetchall():
            fr_agg[r["station_id"]] = float(r["released_amount"] or 0.0)

        sc_agg: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            "SELECT station_id, flagged_to_hq, on_time FROM sunday_counts WHERE week_start = ?",
            (wk_start,),
        ).fetchall():
            sc_agg[r["station_id"]] = {"has_count": True, "flagged": bool(r["flagged_to_hq"]), "on_time": bool(r["on_time"])}

        rep_agg: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            """
            SELECT id, station_id, status, submitted_at, reviewed_at
            FROM station_reports
            WHERE week_start = ?
            ORDER BY id ASC
            """,
            (wk_start,),
        ).fetchall():
            rep_agg[r["station_id"]] = {"id": int(r["id"]), "status": r["status"], "submitted_at": r["submitted_at"], "reviewed_at": r["reviewed_at"]}

        def _station_type(name: str) -> str:
            nl = name.lower()
            if nl.startswith("hq"):
                return "HQ"
            if nl.startswith("sub-office"):
                return "Sub-Office"
            if nl.startswith("mes"):
                return "MES"
            return "DES"

        enriched: list[dict[str, Any]] = []
        total_weekly_spend = 0.0
        total_meals_served = 0
        total_weak_proofs = 0
        total_shortages = 0
        total_personnel = 0
        reports_submitted = 0

        total_funds_allocated = 0.0
        total_findings_raised = 0
        total_findings_resolved = 0
        total_visits_completed = 0
        total_visits_scheduled = 0

        for s in scores:
            sid = s["station_id"]
            st = station_rows.get(sid, {})
            b = compute_station_budget(sid, week_start=wk_start)
            pa = p_agg.get(sid, {})
            da = d_agg.get(sid, {})
            ma = m_agg.get(sid, {})
            aa = att_agg.get(sid, {})
            fba = fb_agg.get(sid, {"count": 0, "avg": None})
            fa = f_agg.get(sid, {"raised": 0, "open": 0, "overdue": 0, "closed": 0})
            va = v_agg.get(sid, {"completed": 0, "scheduled": 0})
            sca = sc_agg.get(sid, {"has_count": False, "flagged": False, "on_time": False})
            repa = rep_agg.get(sid)

            weekly_spend = round(float(pa.get("spend") or 0.0), 2)
            funds_rel = round(float(fr_agg.get(sid, 0.0)), 2)
            total_alloc = float(b.get("total_allocated") or 0.0)
            budget_used_pct = round(min(999.0, (float(b.get("total_purchases") or 0.0) / total_alloc) * 100.0), 1) if total_alloc > 0 else 0.0
            meals_logged = int(ma.get("cnt") or 0)
            meals_served = int(ma.get("served") or 0)
            weak_cnt = int(pa.get("weak_cnt") or 0)
            short_cnt = int(da.get("short_cnt") or 0)
            pers = int(st.get("personnel_count") or 0)

            total_weekly_spend += weekly_spend
            total_funds_allocated += funds_rel
            total_meals_served += meals_served
            total_weak_proofs += weak_cnt
            total_shortages += short_cnt
            total_personnel += pers
            total_findings_raised += fa["raised"]
            total_findings_resolved += fa["closed"]
            total_visits_completed += va["completed"]
            total_visits_scheduled += va["scheduled"]
            if repa:
                reports_submitted += 1

            enriched.append({
                **s,
                "city": st.get("city", ""),
                "province": st.get("province", ""),
                "region": st.get("region", ""),
                "climate_zone": st.get("climate_zone", ""),
                "lat": float(st.get("lat") or 30.0),
                "lon": float(st.get("lon") or 70.0),
                "elevation_m": int(st.get("elevation_m") or 0),
                "is_coastal": bool(st.get("is_coastal")),
                "signal_quality": st.get("signal_quality", "good"),
                "distance_km": int(st.get("distance_km") or 0),
                "price_index": float(st.get("price_index") or 1.0),
                "personnel_count": pers,
                "avg_temp_dec": int(st.get("avg_temp_dec") or 18),
                "humidity_dec": int(st.get("humidity_dec") or 48),
                "station_type": _station_type(st.get("name", s["station_name"])),
                "funds_allocated": funds_rel,
                "total_allocated": round(total_alloc, 2),
                "total_purchases": round(float(b.get("total_purchases") or 0.0), 2),
                "remaining_budget": round(float(b.get("remaining_budget") or 0.0), 2),
                "current_stock_value": round(float(b.get("current_stock_value") or 0.0), 2),
                "weekly_spend": weekly_spend,
                "budget_used_pct": budget_used_pct,
                "purchases_count": int(pa.get("cnt") or 0),
                "weak_proof_count": weak_cnt,
                "high_price_count": int(pa.get("high_price_cnt") or 0),
                "repeated_bill_count": int(pa.get("rep_cnt") or 0),
                "deliveries_count": int(da.get("cnt") or 0),
                "shortage_count": short_cnt,
                "max_shortage_pct": round(float(da.get("max_short_pct") or 0.0), 1),
                "meals_logged": meals_logged,
                "meals_served": meals_served,
                "deviations_count": int(ma.get("dev_cnt") or 0),
                "photo_reused_count": int(ma.get("reused_cnt") or 0),
                "attendance_days_logged": int(aa.get("days_logged") or 0),
                "feedback_count": fba["count"],
                "feedback_avg": fba["avg"],
                "findings_raised": fa["raised"],
                "open_findings": fa["open"],
                "overdue_findings": fa["overdue"],
                "findings_resolved": fa["closed"],
                "visits_completed": va["completed"],
                "visits_scheduled": va["scheduled"],
                "has_sunday_count": sca["has_count"],
                "sunday_flagged": sca["flagged"],
                "latest_report_id": repa["id"] if repa else None,
                "latest_report_status": repa["status"] if repa else "none",
            })

        ranked = sorted(enriched, key=lambda x: x["score"], reverse=True)
        pending_shops = int(conn.execute("SELECT COUNT(*) FROM suppliers WHERE status = 'pending'").fetchone()[0])
        flagged_sync = int(conn.execute("SELECT COUNT(*) FROM sync_logs WHERE status = 'flagged' AND substr(received_at,1,10) >= ? AND substr(received_at,1,10) <= ?", (wk_start, wk_end)).fetchone()[0])
        overdue_findings = int(conn.execute("SELECT COUNT(*) FROM audit_findings WHERE week_start = ? AND status = 'overdue'", (wk_start,)).fetchone()[0])
        week_has_data = any(
            x["attendance_days_logged"] > 0 or x["purchases_count"] > 0 or x["meals_logged"] > 0 or x["funds_allocated"] > 0
            for x in enriched
        )
        return self._send_json(200, {
            "week_start": wk_start,
            "week_end": wk_end,
            "week_has_data": week_has_data,
            "stations": enriched,
            "ranked": ranked,
            "look_first": [s for s in ranked if s["score"] >= 9][:8],
            "summary": {
                "high": sum(1 for s in enriched if s["level"] == "High"),
                "medium": sum(1 for s in enriched if s["level"] == "Medium"),
                "low": sum(1 for s in enriched if s["level"] == "Low"),
                "pending_shops": pending_shops,
                "flagged_sync": flagged_sync,
                "overdue_findings": overdue_findings,
                "findings_raised": total_findings_raised,
                "findings_resolved": total_findings_resolved,
                "visits_completed": total_visits_completed,
                "visits_scheduled": total_visits_scheduled,
                "funds_allocated": round(total_funds_allocated, 2),
                "total_weekly_spend": round(total_weekly_spend, 2),
                "total_meals_served": total_meals_served,
                "total_weak_proofs": total_weak_proofs,
                "total_shortages": total_shortages,
                "total_personnel": total_personnel,
                "reports_submitted": reports_submitted,
                "avg_score": round(sum(s["score"] for s in enriched) / max(1, len(enriched)), 1),
            },
            "disclaimer": "A warning score is not proof of wrongdoing. It only helps HQ choose where to look first.",
        })

    def _api_hq_station(self, sid: str, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor"))
        if not user:
            return
        wk_start = snap_to_monday(qs.get("week_start")) if is_safe_date(qs.get("week_start")) else week_monday_iso()
        wk_end = add_days(wk_start, 6)
        conn = get_conn()
        st = _row_dict(conn.execute("SELECT * FROM stations WHERE id = ?", (sid,)).fetchone())
        if not st:
            return self._send_error(404, "Station not found.")
        score = compute_warning_score(sid, week_start=wk_start)
        budget = compute_station_budget(sid, week_start=wk_start)
        stocks = compute_stock_ledger(sid, as_of_date=wk_end)
        purchases = _rows_list(conn.execute("SELECT p.date, p.qty, p.unit_price, p.usual_price, p.total_amount, p.proof_type, p.bill_no, p.voucher_no, p.weak_proof, p.is_repeated_flag, f.name as item_name, f.unit, sp.name as supplier_name FROM purchases p JOIN food_items f ON f.id = p.item_id JOIN suppliers sp ON sp.id = p.supplier_id WHERE p.station_id = ? AND p.date >= ? AND p.date <= ? ORDER BY p.date DESC, p.id DESC LIMIT 30", (sid, wk_start, wk_end)).fetchall())
        deliveries = _rows_list(conn.execute("SELECT d.date, d.qty_sent, d.qty_weighed, d.shortage_pct, d.is_shortage_flag, d.checker_1, d.checker_2, f.name as item_name, f.unit FROM ration_deliveries d JOIN food_items f ON f.id = d.item_id WHERE d.station_id = ? AND d.date >= ? AND d.date <= ? ORDER BY d.date DESC LIMIT 20", (sid, wk_start, wk_end)).fetchall())
        meals = _rows_list(conn.execute("SELECT id, date, meal_type, planned_menu, actual_menu, served_as_planned, deviation_reason, people_served, people_present, photo_reused_flag FROM meal_logs WHERE station_id = ? AND date >= ? AND date <= ? ORDER BY date DESC, id DESC LIMIT 30", (sid, wk_start, wk_end)).fetchall())
        counts = _rows_list(conn.execute("SELECT week_start, book_cash, counted_cash, cash_diff_pct, book_stock_value, counted_stock_value, stock_diff_pct, signer_1, signer_2, flagged_to_hq, on_time FROM sunday_counts WHERE station_id = ? AND week_start = ? ORDER BY week_start DESC", (sid, wk_start)).fetchall())
        findings = _rows_list(conn.execute("SELECT * FROM audit_findings WHERE station_id = ? AND week_start = ? ORDER BY id DESC", (sid, wk_start)).fetchall())
        visits = _rows_list(conn.execute("SELECT * FROM audit_visits WHERE station_id = ? AND COALESCE(week_start, substr(visit_date,1,10)) >= ? AND COALESCE(week_start, substr(visit_date,1,10)) <= ? ORDER BY visit_date DESC, id DESC", (sid, wk_start, wk_end)).fetchall())
        fb = conn.execute("SELECT rating FROM meal_feedback WHERE station_id = ? AND date >= ? AND date <= ?", (sid, wk_start, wk_end)).fetchall()
        fb_avg = round(sum(int(r["rating"]) for r in fb) / len(fb), 2) if len(fb) >= 5 else None
        fb_dist = {str(k): sum(1 for r in fb if int(r["rating"]) == k) for k in range(1, 6)}
        att_rows = conn.execute(
            """
            SELECT l.date, l.count_temp_duty,
                   SUM(CASE WHEN r.status = 'Present' THEN 1 ELSE 0 END) as present_cnt,
                   SUM(CASE WHEN r.status = 'Temporary duty' THEN 1 ELSE 0 END) as td_cnt,
                   SUM(CASE WHEN r.status IN ('On leave','R&R','Absent') THEN 1 ELSE 0 END) as away_cnt,
                   COUNT(r.id) as total_cnt
            FROM attendance_locks l
            LEFT JOIN attendance_records r ON r.station_id = l.station_id AND r.date = l.date AND r.is_current = 1
            WHERE l.station_id = ? AND l.date >= ? AND l.date <= ?
            GROUP BY l.date
            ORDER BY l.date ASC
            """,
            (sid, wk_start, wk_end),
        ).fetchall()
        attendance_days = [
            {
                "date": r["date"],
                "present": int(r["present_cnt"] or 0),
                "temp_duty": int(r["td_cnt"] or 0),
                "away": int(r["away_cnt"] or 0),
                "total": int(r["total_cnt"] or 0),
                "eligible": int(r["present_cnt"] or 0) + (int(r["td_cnt"] or 0) if r["count_temp_duty"] else 0),
            }
            for r in att_rows
        ]
        fund_rel = _row_dict(conn.execute("SELECT * FROM fund_releases WHERE station_id = ? AND week_start = ?", (sid, wk_start)).fetchone())
        latest_rep = _row_dict(conn.execute("SELECT id, title, week_start, week_end, status, submitted_by, submitted_at, reviewed_by, reviewed_at, review_note FROM station_reports WHERE station_id = ? AND week_start = ? ORDER BY id DESC LIMIT 1", (sid, wk_start)).fetchone())
        return self._send_json(200, {
            "station": st,
            "week_start": wk_start,
            "week_end": wk_end,
            "warning": score,
            "budget": budget,
            "fund_release": fund_rel,
            "stock_summary": {
                "low": sum(1 for x in stocks if x["status"] == "low"),
                "amber": sum(1 for x in stocks if x["status"] == "amber"),
                "ok": sum(1 for x in stocks if x["status"] == "enough"),
                "items": stocks,
            },
            "attendance_days_logged": len(attendance_days),
            "attendance_days": attendance_days,
            "purchases": purchases,
            "deliveries": deliveries,
            "meals": meals,
            "sunday_counts": counts,
            "findings": findings,
            "visits": visits,
            "latest_report": latest_rep,
            "feedback": {"count": len(fb), "average": fb_avg, "hidden": len(fb) < 5, "distribution": fb_dist},
        })

    # ======================== AUDIT VISITS & FINDINGS ========================
    def _api_audit_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor"))
        if not user:
            return
        wk_param = qs.get("week_start")
        use_all = wk_param == "all"
        wk = snap_to_monday(wk_param) if (not use_all and is_safe_date(wk_param)) else week_monday_iso()
        wk_end = add_days(wk, 6)
        conn = get_conn()
        if use_all:
            visits = _rows_list(conn.execute("SELECT v.*, s.name as station_name FROM audit_visits v JOIN stations s ON s.id = v.station_id ORDER BY v.visit_date DESC, v.id DESC").fetchall())
            findings = _rows_list(conn.execute("SELECT f.*, s.name as station_name FROM audit_findings f JOIN stations s ON s.id = f.station_id ORDER BY CASE f.status WHEN 'overdue' THEN 0 WHEN 'open' THEN 1 ELSE 2 END, f.id DESC").fetchall())
        else:
            visits = _rows_list(conn.execute("SELECT v.*, s.name as station_name FROM audit_visits v JOIN stations s ON s.id = v.station_id WHERE COALESCE(v.week_start, substr(v.visit_date,1,10)) >= ? AND COALESCE(v.week_start, substr(v.visit_date,1,10)) <= ? ORDER BY v.visit_date DESC, v.id DESC", (wk, wk_end)).fetchall())
            findings = _rows_list(conn.execute("SELECT f.*, s.name as station_name FROM audit_findings f JOIN stations s ON s.id = f.station_id WHERE f.week_start = ? ORDER BY CASE f.status WHEN 'overdue' THEN 0 WHEN 'open' THEN 1 ELSE 2 END, f.id DESC", (wk,)).fetchall())
        counts = {
            "open": sum(1 for f in findings if f["status"] == "open"),
            "overdue": sum(1 for f in findings if f["status"] == "overdue"),
            "closed": sum(1 for f in findings if f["status"] == "closed"),
            "scheduled": sum(1 for v in visits if v["status"] == "scheduled"),
            "completed": sum(1 for v in visits if v["status"] == "completed"),
        }
        return self._send_json(200, {"week_start": "all" if use_all else wk, "week_end": None if use_all else wk_end, "visits": visits, "findings": findings, "counts": counts})

    def _api_audit_visit_post(self) -> None:
        user = self._require_auth(("hq",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = sanitize_str(body.get("station_id"), 10)
        visit_date = sanitize_str(body.get("visit_date"), 12)
        note = sanitize_str(body.get("note"), 240)
        if not is_safe_date(visit_date):
            return self._send_error(400, "Choose a valid visit date.")
        conn = get_conn()
        if not conn.execute("SELECT 1 FROM stations WHERE id = ?", (sid,)).fetchone():
            return self._send_error(400, "Station not found.")
        wk = snap_to_monday(visit_date)
        conn.execute(
            "INSERT INTO audit_visits (station_id,week_start,visit_date,note,status,scheduled_by,created_at) VALUES (?,?,?,?,'scheduled',?,?)",
            (sid, wk, visit_date, note or "Unannounced check based on warning review", user["name"], now_utc_iso()),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "schedule_visit", "audit_visits", f"Scheduled surprise visit for {sid} on {visit_date}", "HQ-WEB-01")
        return self._send_json(201, {"ok": True, "message": f"Surprise visit scheduled for {sid} on {visit_date}."})

    def _api_audit_visit_patch(self, visit_id: int) -> None:
        user = self._require_auth(("hq", "auditor"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        status = sanitize_str(body.get("status"), 20)
        summary = sanitize_str(body.get("findings_summary"), 400)
        if status not in ("scheduled", "completed", "cancelled"):
            return self._send_error(400, "Invalid visit status.")
        conn = get_conn()
        v = conn.execute("SELECT station_id FROM audit_visits WHERE id = ?", (visit_id,)).fetchone()
        if not v:
            return self._send_error(404, "Visit not found.")
        if status == "completed":
            conn.execute(
                "UPDATE audit_visits SET status=?, completed_by=?, completed_at=?, findings_summary=COALESCE(NULLIF(?,''), findings_summary) WHERE id=?",
                (status, user["name"], now_utc_iso(), summary, visit_id),
            )
        else:
            conn.execute("UPDATE audit_visits SET status=? WHERE id=?", (status, visit_id))
        conn.commit()
        log_audit_trail(user["name"], user["role"], v["station_id"], "update_visit", "audit_visits", f"Visit #{visit_id} marked {status}" + (f": {summary}" if summary else ""), "HQ-WEB-01")
        return self._send_json(200, {"ok": True, "message": f"Visit marked {status}."})

    def _api_audit_finding_post(self) -> None:
        user = self._require_auth(("auditor", "hq"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = sanitize_str(body.get("station_id"), 10)
        finding = sanitize_str(body.get("finding"), 400)
        severity = sanitize_str(body.get("severity") or "medium", 20).lower()
        owner = sanitize_str(body.get("responsible_person"), 100)
        deadline = sanitize_str(body.get("deadline"), 12)
        wk = snap_to_monday(body.get("week_start") or week_monday_iso())
        source_type = sanitize_str(body.get("source_type") or "inspection", 40)
        if not finding or not owner or not is_safe_date(deadline):
            return self._send_error(400, "Finding description, responsible person, and deadline are required.")
        if severity not in ("low", "medium", "high"):
            return self._send_error(400, "Severity must be low, medium, or high.")
        conn = get_conn()
        if not conn.execute("SELECT 1 FROM stations WHERE id = ?", (sid,)).fetchone():
            return self._send_error(400, "Station not found.")
        now = now_utc_iso()
        conn.execute(
            "INSERT INTO audit_findings (station_id,week_start,source_type,finding,severity,responsible_person,deadline,status,created_by,created_at,updated_at) VALUES (?,?,?,?,?,?,?,'open',?,?,?)",
            (sid, wk, source_type, finding, severity, owner, deadline, user["name"], now, now),
        )
        conn.commit()
        log_audit_trail(user["name"], user["role"], sid, "add_finding", "audit_findings", f"Added {severity} finding for week {wk} (owner: {owner}, due {deadline}): {finding[:100]}", "AUDIT")
        return self._send_json(201, {"ok": True, "message": "Audit finding added (append-only; original records unchanged)."})

    def _api_audit_finding_patch(self, finding_id: int) -> None:
        user = self._require_auth(("hq", "auditor"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        status = sanitize_str(body.get("status"), 20)
        resolution_note = sanitize_str(body.get("resolution_note"), 400)
        if status not in ("open", "overdue", "closed"):
            return self._send_error(400, "Status must be open, overdue, or closed.")
        conn = get_conn()
        f = conn.execute("SELECT station_id FROM audit_findings WHERE id = ?", (finding_id,)).fetchone()
        if not f:
            return self._send_error(404, "Finding not found.")
        now = now_utc_iso()
        if status == "closed":
            note_val = resolution_note or "Verified and closed by HQ."
            conn.execute(
                "UPDATE audit_findings SET status=?, resolved_by=?, resolved_at=?, resolution_note=?, updated_at=? WHERE id=?",
                (status, user["name"], now, note_val, now, finding_id),
            )
        else:
            conn.execute("UPDATE audit_findings SET status=?, updated_at=? WHERE id=?", (status, now, finding_id))
        conn.commit()
        log_audit_trail(user["name"], user["role"], f["station_id"], "update_finding", "audit_findings", f"Finding #{finding_id} status -> {status}" + (f" ({resolution_note})" if resolution_note else ""), "HQ-WEB-01")
        return self._send_json(200, {"ok": True, "message": f"Finding marked {status}."})

    # ======================== REPORTS & CSV ========================
    def _api_reports_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor", "accounts"))
        if not user:
            return
        wk = snap_to_monday(qs.get("week_start")) if is_safe_date(qs.get("week_start")) else week_monday_iso()
        return self._send_json(200, compute_targets_and_report(week_start=wk))

    def _api_reports_csv(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor", "accounts"))
        if not user:
            return
        wk = snap_to_monday(qs.get("week_start")) if is_safe_date(qs.get("week_start")) else week_monday_iso()
        report = compute_targets_and_report(week_start=wk)
        headers = ["Station ID", "Station Name", "Province", "Week Start", "Personnel", "Attendance Days", "Person-Days", "Meals Logged", "Meals Served", "Approved Funds (Week Rs)", "Total Spent (Rs)", "Closing Stock Value (Rs)", "Cost per Meal (Rs)", "Avg Rating", "Ratings Count", "Warning Score", "Warning Level"]
        lines = [",".join(csv_cell(h) for h in headers)]
        for s in report["stations"]:
            avg_txt = f"{s['avg_rating']:.1f}" if s["avg_rating"] is not None else "Hidden (<5)"
            lines.append(",".join(csv_cell(v) for v in [
                s["station_id"], s["station_name"], s["province"], report["week_start"], s["personnel_count"],
                s["attendance_days"], s["attendance_person_days"], s["meals_logged_week"], s["meals_served_week"],
                s["funds_approved_week"], s["total_spent"], s["closing_stock_value"],
                s["cost_per_meal"], avg_txt, s["rating_count"], s["warning_score"], s["warning_level"],
            ]))
        payload = ("\r\n".join(lines) + "\r\n").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="mmas_station_report_{wk}.csv"')
        self.send_header("Content-Length", str(len(payload)))
        self._send_security_headers(is_api=True)
        self.end_headers()
        self.wfile.write(payload)

    # ======================== COMPLETE STATION REPORT -> HQ APPROVAL & AUDIT ========================
    def _build_station_report_data(self, sid: str, week_start: str) -> dict[str, Any]:
        conn = get_conn()
        week_start = snap_to_monday(week_start)
        week_end = add_days(week_start, 6)
        st_row = conn.execute("SELECT * FROM stations WHERE id = ?", (sid,)).fetchone()
        station = dict(st_row) if st_row else {"id": sid, "name": sid, "short_name": sid, "city": "", "province": "", "personnel_count": 36}
        budget = compute_station_budget(sid, week_start=week_start)

        # Expenses & proofs
        purchases = _rows_list(conn.execute(
            """
            SELECT p.*, f.name as item_name, f.unit, sp.name as supplier_name
            FROM purchases p
            JOIN food_items f ON f.id = p.item_id
            JOIN suppliers sp ON sp.id = p.supplier_id
            WHERE p.station_id = ? AND p.date >= ? AND p.date <= ?
            ORDER BY p.date ASC, p.id ASC
            """,
            (sid, week_start, week_end),
        ).fetchall())
        proofs: list[dict[str, Any]] = []
        expense_rows: list[dict[str, Any]] = []
        for p in purchases:
            photo = p.pop("photo_data", None)
            has_photo = bool(photo)
            ref = p.get("voucher_no") or p.get("bill_no") or ("Photo proof" if has_photo else "—")
            expense_rows.append({**p, "has_photo": has_photo, "proof_ref": ref})
            proofs.append({
                "kind": "purchase",
                "date": p["date"],
                "title": f"{p['item_name']} — {p['supplier_name']} ({round(float(p['total_amount'])):,} Rs)",
                "proof_type": p["proof_type"],
                "reference": ref,
                "weak_proof": bool(p["weak_proof"]),
                "photo_hash": p.get("photo_hash"),
                "photo_data": photo if (photo and len(photo) < 900_000) else None,
                "second_checker": p.get("second_checker"),
            })

        # Stocks ledger as of week_end (includes actual meal usage deductions)
        stocks = compute_stock_ledger(sid, as_of_date=week_end)

        # Meals logged + ingredient usage deductions
        meals = _rows_list(conn.execute(
            "SELECT * FROM meal_logs WHERE station_id = ? AND date >= ? AND date <= ? ORDER BY date ASC, id ASC",
            (sid, week_start, week_end),
        ).fetchall())
        usage_rows = _rows_list(conn.execute(
            "SELECT u.*, f.name as item_name, f.unit FROM stock_usage_logs u JOIN food_items f ON f.id = u.item_id WHERE u.station_id = ? AND u.date >= ? AND u.date <= ? ORDER BY u.id ASC",
            (sid, week_start, week_end),
        ).fetchall())
        usage_by_meal: dict[int, list[dict[str, Any]]] = {}
        for u in usage_rows:
            if u.get("meal_log_id") is not None:
                usage_by_meal.setdefault(int(u["meal_log_id"]), []).append(u)

        meal_rows: list[dict[str, Any]] = []
        for m in meals:
            photo = m.pop("photo_data", None)
            has_photo = bool(photo)
            ded = usage_by_meal.get(int(m["id"]), [])
            meal_cost = round(sum(float(x["total_cost"]) for x in ded), 2)
            meal_rows.append({
                **m,
                "has_photo": has_photo,
                "stock_items_used": len(ded),
                "meal_stock_cost": meal_cost,
                "deductions": ded,
            })
            if has_photo or m.get("photo_hash"):
                proofs.append({
                    "kind": "meal_photo",
                    "date": m["date"],
                    "title": f"{m['meal_type'].title()} meal log — {m['actual_menu']} ({m['people_served']} served)",
                    "proof_type": "reused_flag" if m["photo_reused_flag"] else "meal_photo",
                    "reference": (m.get("photo_hash") or "")[:16] or "uploaded",
                    "weak_proof": bool(m["photo_reused_flag"]),
                    "photo_hash": m.get("photo_hash"),
                    "photo_data": photo if (photo and len(photo) < 900_000) else None,
                    "second_checker": None,
                })

        # Anonymous feedback summary (ZERO user identifiers)
        fb_rows = conn.execute(
            "SELECT meal_type, rating FROM meal_feedback WHERE station_id = ? AND date >= ? AND date <= ?",
            (sid, week_start, week_end),
        ).fetchall()
        fb_total = len(fb_rows)
        fb_avg = round(sum(int(r["rating"]) for r in fb_rows) / fb_total, 2) if fb_total >= 5 else None
        fb_dist = {str(k): 0 for k in range(1, 6)}
        by_meal: dict[str, list[int]] = {"breakfast": [], "lunch": [], "dinner": []}
        for r in fb_rows:
            fb_dist[str(r["rating"])] = fb_dist.get(str(r["rating"]), 0) + 1
            if r["meal_type"] in by_meal:
                by_meal[r["meal_type"]].append(int(r["rating"]))
        fb_by_meal = {
            mt: {"count": len(vals), "avg": round(sum(vals) / len(vals), 2) if len(vals) >= 5 else None}
            for mt, vals in by_meal.items()
        }

        # Ration deliveries in week
        deliveries = _rows_list(conn.execute(
            "SELECT d.*, f.name as item_name, f.unit FROM ration_deliveries d JOIN food_items f ON f.id = d.item_id WHERE d.station_id = ? AND d.date >= ? AND d.date <= ? ORDER BY d.date ASC",
            (sid, week_start, week_end),
        ).fetchall())
        for d in deliveries:
            proofs.append({
                "kind": "ration_weighing",
                "date": d["date"],
                "title": f"{d['item_name']} weighing (sent {d['qty_sent']} / weighed {d['qty_weighed']} {d['unit']})",
                "proof_type": "shortage_flag" if d["is_shortage_flag"] else "dual_checked",
                "reference": f"{d['checker_1']} + {d['checker_2']}",
                "weak_proof": bool(d["is_shortage_flag"]),
                "photo_hash": None,
                "photo_data": None,
                "second_checker": d["checker_2"],
            })

        att_lock_cnt = int(conn.execute("SELECT COUNT(DISTINCT date) FROM attendance_locks WHERE station_id = ? AND date >= ? AND date <= ?", (sid, week_start, week_end)).fetchone()[0])
        att_rows = conn.execute("SELECT status FROM attendance_records WHERE station_id = ? AND date >= ? AND date <= ? AND is_current = 1", (sid, week_start, week_end)).fetchall()
        att_pd = sum(1 for r in att_rows if r["status"] in ("Present", "Temporary duty"))
        att_ex = sum(1 for r in att_rows if r["status"] not in ("Present", "Temporary duty"))
        fund_rel = _row_dict(conn.execute("SELECT * FROM fund_releases WHERE station_id = ? AND week_start = ?", (sid, week_start)).fetchone())
        audit_findings = _rows_list(conn.execute("SELECT id, finding, severity, responsible_person, deadline, status, resolved_by, resolved_at, resolution_note FROM audit_findings WHERE station_id = ? AND week_start = ? ORDER BY id DESC", (sid, week_start)).fetchall())
        audit_visits = _rows_list(conn.execute("SELECT id, visit_date, status, scheduled_by, completed_by, completed_at, findings_summary FROM audit_visits WHERE station_id = ? AND COALESCE(week_start, substr(visit_date,1,10)) >= ? AND COALESCE(week_start, substr(visit_date,1,10)) <= ? ORDER BY visit_date DESC", (sid, week_start, week_end)).fetchall())

        return {
            "station": {
                "id": station["id"],
                "name": station["name"],
                "short_name": station.get("short_name", sid),
                "city": station.get("city", ""),
                "province": station.get("province", ""),
                "personnel_count": station.get("personnel_count", 36),
            },
            "week_start": week_start,
            "week_end": week_end,
            "attendance_summary": {"days_logged": att_lock_cnt, "person_days": att_pd, "excluded_days": att_ex},
            "fund_release": fund_rel,
            "budget": budget,
            "expenses": expense_rows,
            "expenses_total": round(sum(float(p["total_amount"]) for p in expense_rows), 2),
            "weak_proof_count": sum(1 for p in expense_rows if p["weak_proof"]),
            "deliveries": deliveries,
            "stocks": stocks,
            "meals": meal_rows,
            "meals_total_served": sum(int(m["people_served"]) for m in meal_rows),
            "meals_total_cost": round(sum(float(m["meal_stock_cost"]) for m in meal_rows), 2),
            "audit_findings": audit_findings,
            "audit_visits": audit_visits,
            "feedback": {
                "total_count": fb_total,
                "avg_rating": fb_avg,
                "hidden_reason": None if fb_total >= 5 else "Shown only when at least 5 anonymous ratings exist",
                "distribution": fb_dist,
                "by_meal": fb_by_meal,
            },
            "proofs": proofs,
        }

    def _api_station_report_preview(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "hq", "auditor", "accounts"))
        if not user:
            return
        sid = self._resolve_station(user, qs.get("station_id"))
        wk = snap_to_monday(qs.get("week_start")) if is_safe_date(qs.get("week_start")) else week_monday_iso()
        return self._send_json(200, self._build_station_report_data(sid, wk))

    def _api_station_reports_list(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("station_in_charge", "hq", "auditor", "accounts"))
        if not user:
            return
        conn = get_conn()
        wk_param = qs.get("week_start")
        use_all = wk_param == "all"
        wk = snap_to_monday(wk_param) if (not use_all and wk_param and is_safe_date(wk_param)) else (None if use_all else week_monday_iso())
        where_parts: list[str] = []
        params: list[Any] = []
        if user["role"] == "station_in_charge":
            where_parts.append("r.station_id = ?")
            params.append(self._resolve_station(user, None))
        else:
            status_f = sanitize_str(qs.get("status"), 20)
            if status_f in ("submitted", "approved", "returned", "audit_flagged"):
                where_parts.append("r.status = ?")
                params.append(status_f)
        if wk:
            where_parts.append("r.week_start = ?")
            params.append(wk)
        where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
        rows = _rows_list(conn.execute(
            f"""
            SELECT r.id, r.station_id, s.name as station_name, r.week_start, r.week_end, r.title, r.notes,
                   r.status, r.submitted_by, r.submitted_at, r.reviewed_by, r.reviewed_at, r.review_note,
                   r.summary_json, r.proofs_json
            FROM station_reports r
            JOIN stations s ON s.id = r.station_id
            {where_sql}
            ORDER BY r.id DESC LIMIT 100
            """,
            tuple(params),
        ).fetchall())
        for r in rows:
            try:
                summ = json.loads(r.pop("summary_json"))
                pr = json.loads(r.pop("proofs_json"))
                r["expenses_total"] = summ.get("expenses_total", 0)
                r["remaining_budget"] = (summ.get("budget") or {}).get("remaining_budget", 0)
                r["meals_count"] = len(summ.get("meals") or [])
                r["feedback_count"] = (summ.get("feedback") or {}).get("total_count", 0)
                r["proof_count"] = len(pr)
                r["weak_proof_count"] = summ.get("weak_proof_count", 0)
            except Exception:
                r["expenses_total"] = 0
                r["remaining_budget"] = 0
                r["meals_count"] = 0
                r["feedback_count"] = 0
                r["proof_count"] = 0
                r["weak_proof_count"] = 0
        c_where = "WHERE week_start = ?" if wk else ""
        c_params = (wk,) if wk else ()
        counts = {
            "submitted": conn.execute(f"SELECT COUNT(*) FROM station_reports {c_where}{' AND ' if c_where else 'WHERE '}status = 'submitted'", c_params).fetchone()[0],
            "approved": conn.execute(f"SELECT COUNT(*) FROM station_reports {c_where}{' AND ' if c_where else 'WHERE '}status = 'approved'", c_params).fetchone()[0],
            "returned": conn.execute(f"SELECT COUNT(*) FROM station_reports {c_where}{' AND ' if c_where else 'WHERE '}status = 'returned'", c_params).fetchone()[0],
            "audit_flagged": conn.execute(f"SELECT COUNT(*) FROM station_reports {c_where}{' AND ' if c_where else 'WHERE '}status = 'audit_flagged'", c_params).fetchone()[0],
        }
        return self._send_json(200, {"week_start": "all" if use_all else wk, "reports": rows, "counts": counts})

    def _api_station_report_detail(self, report_id: int) -> None:
        user = self._require_auth(("station_in_charge", "hq", "auditor", "accounts"))
        if not user:
            return
        conn = get_conn()
        row = conn.execute(
            "SELECT r.*, s.name as station_name FROM station_reports r JOIN stations s ON s.id = r.station_id WHERE r.id = ?",
            (report_id,),
        ).fetchone()
        if not row:
            return self._send_error(404, "Station report not found.")
        if user["role"] == "station_in_charge" and row["station_id"] != user.get("station_id"):
            return self._send_error(403, "You can only view reports for your own station.")
        out = dict(row)
        out["summary"] = json.loads(out.pop("summary_json"))
        out["proofs"] = json.loads(out.pop("proofs_json"))
        return self._send_json(200, {"report": out})

    def _api_station_report_submit(self) -> None:
        user = self._require_auth(("station_in_charge",))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        sid = self._resolve_station(user, body.get("station_id"))
        wk_raw = sanitize_str(body.get("week_start") or week_monday_iso(), 12)
        if not is_safe_date(wk_raw):
            return self._send_error(400, "Invalid week start date.")
        wk = snap_to_monday(wk_raw)
        title = sanitize_str(body.get("title"), 120) or f"Weekly Station Report — {sid} ({wk})"
        notes = sanitize_str(body.get("notes"), 800)
        extra_name = sanitize_str(body.get("extra_proof_name"), 120)
        extra_data = body.get("extra_proof_data") if isinstance(body.get("extra_proof_data"), str) else ""
        if len(extra_data) > 3_500_000:
            return self._send_error(400, "Attached proof file is too large (max ~2.5 MB).")

        snapshot = self._build_station_report_data(sid, wk)
        proofs = snapshot.pop("proofs", [])
        if extra_name or extra_data:
            proofs.append({
                "kind": "supporting_doc",
                "date": today_iso(),
                "title": extra_name or "Supporting document uploaded by Station In-charge",
                "proof_type": "attachment",
                "reference": extra_name or "uploaded-proof",
                "weak_proof": False,
                "photo_hash": sha256_hex(extra_data) if extra_data else None,
                "photo_data": extra_data if extra_data else None,
                "second_checker": None,
            })
        now = now_utc_iso()
        conn = get_conn()
        cur = conn.execute(
            """
            INSERT INTO station_reports (station_id,week_start,week_end,title,notes,summary_json,proofs_json,status,submitted_by,submitted_at,created_at)
            VALUES (?,?,?,?,?,?,?,'submitted',?,?,?)
            """,
            (sid, wk, snapshot["week_end"], title, notes or None, json.dumps(snapshot), json.dumps(proofs), user["name"], now, now),
        )
        conn.commit()
        rep_id = cur.lastrowid
        log_audit_trail(user["name"], user["role"], sid, "submit_station_report", "station_reports", f"Submitted report #{rep_id} for week {wk} with {len(proofs)} proof item(s) (Expenses: Rs {round(snapshot['expenses_total']):,}, Remaining budget: Rs {round(snapshot['budget']['remaining_budget']):,})", f"DEV-{sid}-01")
        return self._send_json(201, {"ok": True, "report_id": rep_id, "message": f"Complete report #{rep_id} sent to HQ for approval & audit with {len(proofs)} proof(s)."})

    def _api_station_report_review(self, report_id: int) -> None:
        user = self._require_auth(("hq", "auditor"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        status = sanitize_str(body.get("status"), 20)
        note = sanitize_str(body.get("review_note"), 600)
        if status not in ("approved", "returned", "audit_flagged"):
            return self._send_error(400, "Choose approved, returned, or audit_flagged.")
        if status in ("returned", "audit_flagged") and not note:
            return self._send_error(400, "Enter a review note explaining why this report is returned or flagged for audit.")
        if status == "approved" and user["role"] != "hq":
            return self._send_error(403, "Only HQ Officer (DC) can give final approval on station reports.")

        conn = get_conn()
        row = conn.execute("SELECT station_id, week_start FROM station_reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return self._send_error(404, "Station report not found.")
        now = now_utc_iso()
        conn.execute(
            "UPDATE station_reports SET status=?, reviewed_by=?, reviewed_at=?, review_note=? WHERE id=?",
            (status, user["name"], now, note or "Verified and approved by HQ.", report_id),
        )
        if status == "audit_flagged":
            conn.execute(
                "INSERT INTO audit_findings (station_id,week_start,source_type,finding,severity,responsible_person,deadline,status,created_by,created_at,updated_at) VALUES (?,?,'station_report',?,'high',?,?,'open',?,?,?)",
                (row["station_id"], snap_to_monday(row["week_start"]), f"Report #{report_id} ({row['week_start']}) flagged: {note}", f"SI ({row['station_id']})", add_days(today_iso(), 7), user["name"], now, now),
            )
        conn.commit()
        log_audit_trail(user["name"], user["role"], row["station_id"], f"report_{status}", "station_reports", f"Report #{report_id} marked {status}: {note or 'Approved'}", "HQ-WEB-01")
        return self._send_json(200, {"ok": True, "status": status, "message": f"Report #{report_id} marked {status.replace('_', ' ')}."})

    # ======================== OFFLINE SYNC ========================
    def _api_sync_logs_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth()
        if not user:
            return
        wk_param = qs.get("week_start")
        use_all = wk_param == "all"
        wk = snap_to_monday(wk_param) if (not use_all and wk_param and is_safe_date(wk_param)) else (None if use_all else week_monday_iso())
        wk_end = add_days(wk, 6) if wk else None
        conn = get_conn()
        if user["role"] in ("hq", "auditor", "accounts"):
            if wk:
                rows = _rows_list(conn.execute("SELECT * FROM sync_logs WHERE substr(received_at,1,10) >= ? AND substr(received_at,1,10) <= ? ORDER BY CASE status WHEN 'flagged' THEN 0 ELSE 1 END, id DESC LIMIT 60", (wk, wk_end)).fetchall())
            else:
                rows = _rows_list(conn.execute("SELECT * FROM sync_logs ORDER BY CASE status WHEN 'flagged' THEN 0 ELSE 1 END, id DESC LIMIT 60").fetchall())
        else:
            sid = self._resolve_station(user, qs.get("station_id"))
            if wk:
                rows = _rows_list(conn.execute("SELECT * FROM sync_logs WHERE station_id = ? AND substr(received_at,1,10) >= ? AND substr(received_at,1,10) <= ? ORDER BY id DESC LIMIT 40", (sid, wk, wk_end)).fetchall())
            else:
                rows = _rows_list(conn.execute("SELECT * FROM sync_logs WHERE station_id = ? ORDER BY id DESC LIMIT 40", (sid,)).fetchall())
        for r in rows:
            try:
                r["payload"] = json.loads(r.pop("payload_json"))
            except Exception:
                r["payload"] = {}
        return self._send_json(200, {"week_start": "all" if use_all else wk, "logs": rows})

    def _api_sync_upload(self) -> None:
        user = self._require_auth()
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        entries = body.get("entries")
        signal_quality = sanitize_str(body.get("signal_quality") or "weak", 20).lower()
        if not isinstance(entries, list) or not entries:
            return self._send_error(400, "No queued entries to upload.")
        limit_hrs = SIGNAL_DELAY_LIMITS.get(signal_quality, 72.0)
        conn = get_conn()
        now_dt = dt.datetime.now(dt.timezone.utc)
        now_str = now_utc_iso()
        results = []
        flagged_cnt = 0

        for e in entries[:50]:
            local_uuid = sanitize_str(e.get("local_uuid") or f"uuid-{int(now_dt.timestamp()*1000)}", 80)
            sid = self._resolve_station(user, e.get("station_id"))
            rec_type = sanitize_str(e.get("record_type") or "attendance", 40)
            payload = e.get("payload") if isinstance(e.get("payload"), dict) else {}
            device_id = sanitize_str(e.get("device_id") or f"DEV-{sid}-OFF", 40)
            entered_at_str = sanitize_str(e.get("entered_at") or now_str, 40)
            entered_dt = _parse_iso_utc(entered_at_str) or now_dt
            diff_hrs = round((now_dt - entered_dt).total_seconds() / 3600.0, 1)

            is_future = 1 if diff_hrs < -0.17 else 0  # >10 min in the future
            is_late = 1 if diff_hrs > limit_hrs else 0
            is_conflict = 0
            notes = []

            if is_future:
                notes.append(f"Device clock is {abs(diff_hrs):.1f}h ahead of HQ server clock.")
            if is_late:
                notes.append(f"Uploaded {diff_hrs:.1f}h late (allowed limit for {signal_quality} signal: {int(limit_hrs)}h).")

            # Check conflicts — NEVER delete or overwrite existing record
            if e.get("simulate_conflict"):
                is_conflict = 1
                notes.append("Conflicting version detected for an already locked record. Both versions retained for HQ review.")
            elif rec_type == "attendance" and is_safe_date(payload.get("date")):
                if conn.execute("SELECT 1 FROM attendance_locks WHERE station_id = ? AND date = ?", (sid, payload["date"])).fetchone():
                    is_conflict = 1
                    notes.append(f"Attendance for {payload['date']} is already locked at HQ. Both versions retained.")
            elif rec_type == "meal_log" and is_safe_date(payload.get("date")) and payload.get("meal_type"):
                if conn.execute("SELECT 1 FROM meal_logs WHERE station_id = ? AND date = ? AND meal_type = ?", (sid, payload["date"], payload["meal_type"])).fetchone():
                    is_conflict = 1
                    notes.append(f"Meal log {payload['meal_type']} for {payload['date']} already exists. Both versions retained.")

            status = "flagged" if (is_future or is_late or is_conflict) else "stored"
            if status == "flagged":
                flagged_cnt += 1
            note_txt = " ".join(notes) if notes else "Stored normally with HQ received timestamp."
            conn.execute(
                "INSERT INTO sync_logs (local_uuid,station_id,record_type,payload_json,device_id,entered_by,entered_at,received_at,signal_quality,delay_hours,is_late,is_future_clock,is_conflict,conflict_note,status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (local_uuid, sid, rec_type, json.dumps(payload), device_id, user["name"], entered_at_str, now_str, signal_quality, diff_hrs, is_late, is_future, is_conflict, note_txt, status),
            )
            results.append({"local_uuid": local_uuid, "status": status, "note": note_txt})

        conn.commit()
        log_audit_trail(user["name"], user["role"], user.get("station_id"), "sync_upload", "sync_logs", f"Uploaded {len(results)} offline entry/entries ({flagged_cnt} flagged)", "SYNC")
        return self._send_json(201, {"ok": True, "received_at": now_str, "stored": len(results) - flagged_cnt, "flagged": flagged_cnt, "results": results})

    def _api_sync_resolve(self, log_id: int) -> None:
        user = self._require_auth(("hq", "auditor"))
        if not user:
            return
        body = self._read_json()
        if body is None:
            return
        note = sanitize_str(body.get("note") or "Reviewed by officer", 240)
        conn = get_conn()
        row = conn.execute("SELECT station_id, conflict_note FROM sync_logs WHERE id = ?", (log_id,)).fetchone()
        if not row:
            return self._send_error(404, "Sync record not found.")
        updated_note = f"{row['conflict_note']} | Resolution: {note}"
        conn.execute("UPDATE sync_logs SET status='reviewed', conflict_note=?, resolved_by=?, resolved_at=? WHERE id=?", (updated_note, user["name"], now_utc_iso(), log_id))
        conn.commit()
        log_audit_trail(user["name"], user["role"], row["station_id"], "resolve_sync", "sync_logs", f"Reviewed sync #{log_id}: {note}", "HQ-WEB-01")
        return self._send_json(200, {"ok": True, "message": "Flagged sync record marked reviewed."})

    # ======================== IMMUTABLE AUDIT TRAIL ========================
    def _api_audit_trail_get(self, qs: dict[str, str]) -> None:
        user = self._require_auth(("hq", "auditor", "accounts"))
        if not user:
            return
        wk_param = qs.get("week_start")
        conn = get_conn()
        if wk_param and wk_param != "all" and is_safe_date(wk_param):
            wk = snap_to_monday(wk_param)
            wk_end = add_days(wk, 6)
            rows = _rows_list(conn.execute("SELECT * FROM audit_trail WHERE substr(created_at,1,10) >= ? AND substr(created_at,1,10) <= ? ORDER BY id DESC LIMIT 120", (wk, wk_end)).fetchall())
        else:
            rows = _rows_list(conn.execute("SELECT * FROM audit_trail ORDER BY id DESC LIMIT 120").fetchall())
        return self._send_json(200, {"entries": rows})
