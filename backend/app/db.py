"""SQLite SaaS persistence layer: users, JWT auth, API keys, watchlists, runs, paper trades, alerts."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt

ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("QUANTPULSE_DB_PATH", ROOT_DIR / "data_cache" / "quantpulse.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

JWT_SECRET = os.getenv("QUANTPULSE_JWT_SECRET", "quantpulse-dev-secret-change-in-production-2026")
JWT_ALGO = "HS256"
DEMO_EMAIL = "demo@quantpulse.io"
PREDICTION_CACHE_TTL = int(os.getenv("QUANTPULSE_PREDICTION_CACHE_TTL", 6 * 3600))


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    actual = hash_password(password, salt=salt).split("$", 1)[1]
    return hmac.compare_digest(actual, expected_hex)


def create_access_token(user_id: int, email: str, plan: str) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "plan": plan,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
    except Exception:
        return None


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                plan TEXT NOT NULL DEFAULT 'pro_demo',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                key_prefix TEXT NOT NULL,
                key_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS watchlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                ticker TEXT NOT NULL,
                label TEXT DEFAULT '',
                added_at TEXT NOT NULL,
                UNIQUE(user_id, ticker)
            );

            CREATE TABLE IF NOT EXISTS analysis_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                ticker TEXT NOT NULL,
                period TEXT NOT NULL,
                label_method TEXT NOT NULL,
                horizon INTEGER NOT NULL,
                prob_up REAL NOT NULL,
                conformal_verdict TEXT NOT NULL,
                regime_name TEXT NOT NULL,
                roc_auc REAL NOT NULL,
                sharpe REAL NOT NULL,
                dsr REAL NOT NULL,
                quantpulse_score INTEGER NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS paper_trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                ticker TEXT NOT NULL,
                direction TEXT NOT NULL DEFAULT 'LONG',
                quantity REAL NOT NULL,
                entry_price REAL NOT NULL,
                current_price REAL,
                target_price REAL,
                stop_price REAL,
                signal_prob REAL,
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'OPEN',
                opened_at TEXT NOT NULL,
                closed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                ticker TEXT NOT NULL,
                condition_type TEXT NOT NULL,
                threshold REAL NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS prediction_cache (
                cache_key TEXT PRIMARY KEY,
                ticker TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                updated_at REAL NOT NULL,
                expires_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS predictions_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                ticker TEXT NOT NULL,
                horizon INTEGER NOT NULL,
                base_date TEXT NOT NULL,
                target_date TEXT NOT NULL,
                base_price REAL NOT NULL,
                prob_up REAL NOT NULL,
                predicted_dir TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                conformal_verdict TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(ticker, horizon, base_date)
            );
            """
        )

        # Ensure guest/demo user exists for frictionless first load
        cur = conn.execute("SELECT id FROM users WHERE email = ?", (DEMO_EMAIL,))
        row = cur.fetchone()
        if row is None:
            cur = conn.execute(
                "INSERT INTO users (email, full_name, password_hash, plan, created_at) VALUES (?, ?, ?, ?, ?)",
                (DEMO_EMAIL, "Demo Quant Analyst", hash_password("QuantPulse2026!"), "pro_demo", _now_iso()),
            )
            demo_id = int(cur.lastrowid)
            # Seed curated watchlist
            defaults = [
                ("TCS.NS", "IT Services Leader"),
                ("INFY.NS", "Infosys Core"),
                ("RELIANCE.NS", "Energy & Digital"),
                ("HDFCBANK.NS", "Banking Anchor"),
                ("NVDA", "AI Semiconductors"),
                ("MSFT", "Enterprise Cloud"),
                ("AAPL", "Consumer Tech"),
            ]
            for sym, lbl in defaults:
                conn.execute(
                    "INSERT OR IGNORE INTO watchlists (user_id, ticker, label, added_at) VALUES (?, ?, ?, ?)",
                    (demo_id, sym, lbl, _now_iso()),
                )
            # Seed example alert
            conn.execute(
                "INSERT INTO alerts (user_id, ticker, condition_type, threshold, active, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                (demo_id, "TCS.NS", "PROB_UP_ABOVE", 0.62, _now_iso()),
            )
            conn.execute(
                "INSERT INTO alerts (user_id, ticker, condition_type, threshold, active, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                (demo_id, "NVDA", "PROB_UP_ABOVE", 0.60, _now_iso()),
            )
        conn.commit()
    finally:
        conn.close()


def get_demo_user_id() -> int:
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM users WHERE email = ?", (DEMO_EMAIL,)).fetchone()
        return int(row["id"]) if row else 1
    finally:
        conn.close()


def register_user(email: str, full_name: str, password: str) -> dict[str, Any]:
    email_norm = email.strip().lower()
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    conn = get_conn()
    try:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email_norm,)).fetchone()
        if existing:
            raise ValueError("An account with this email already exists.")
        cur = conn.execute(
            "INSERT INTO users (email, full_name, password_hash, plan, created_at) VALUES (?, ?, ?, ?, ?)",
            (email_norm, full_name.strip() or email_norm.split("@")[0], hash_password(password), "free", _now_iso()),
        )
        uid = int(cur.lastrowid)
        for sym in ["TCS.NS", "AAPL", "NVDA"]:
            conn.execute(
                "INSERT OR IGNORE INTO watchlists (user_id, ticker, label, added_at) VALUES (?, ?, ?, ?)",
                (uid, sym, "", _now_iso()),
            )
        conn.commit()
        token = create_access_token(uid, email_norm, "free")
        return {"id": uid, "email": email_norm, "full_name": full_name.strip(), "plan": "free", "token": token}
    finally:
        conn.close()


def authenticate_user(email: str, password: str) -> dict[str, Any]:
    email_norm = email.strip().lower()
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email_norm,)).fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            raise ValueError("Invalid email or password.")
        token = create_access_token(int(row["id"]), row["email"], row["plan"])
        return {
            "id": int(row["id"]),
            "email": row["email"],
            "full_name": row["full_name"],
            "plan": row["plan"],
            "token": token,
        }
    finally:
        conn.close()


def create_user_api_key(user_id: int, name: str) -> dict[str, Any]:
    raw_key = f"qp_live_{secrets.token_urlsafe(24)}"
    prefix = raw_key[:14]
    key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO api_keys (user_id, name, key_prefix, key_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, name.strip() or "Research Key", prefix, key_hash, _now_iso()),
        )
        conn.commit()
        return {"id": int(cur.lastrowid), "name": name, "key_prefix": prefix, "api_key": raw_key}
    finally:
        conn.close()


def list_user_api_keys(user_id: int) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT id, name, key_prefix, created_at FROM api_keys WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def save_analysis_run(user_id: int, result: dict[str, Any]) -> int:
    meta = result["meta"]
    fc = result["forecast"]
    qp = result["backtest"]["strategies"][0]
    conn = get_conn()
    try:
        cur = conn.execute(
            """
            INSERT INTO analysis_runs (
                user_id, ticker, period, label_method, horizon,
                prob_up, conformal_verdict, regime_name,
                roc_auc, sharpe, dsr, quantpulse_score,
                payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                meta["ticker"],
                meta["period"],
                meta["label_method"],
                meta["horizon"],
                fc["prob_up"],
                fc["conformal"]["verdict"],
                result["regime"]["current"]["short"],
                result["models"]["ensemble_metrics"]["roc_auc"],
                qp["sharpe"],
                qp["dsr"],
                fc["quantpulse_score"],
                json.dumps(result),
                _now_iso(),
            ),
        )
        run_id = int(cur.lastrowid)
        # Keep history tidy (max 40 runs per user)
        conn.execute(
            """
            DELETE FROM analysis_runs
            WHERE user_id = ? AND id NOT IN (
                SELECT id FROM analysis_runs WHERE user_id = ? ORDER BY id DESC LIMIT 40
            )
            """,
            (user_id, user_id),
        )
        conn.commit()
        return run_id
    finally:
        conn.close()


def list_analysis_runs(user_id: int, limit: int = 20) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT id, ticker, period, label_method, horizon, prob_up, conformal_verdict,
                   regime_name, roc_auc, sharpe, dsr, quantpulse_score, created_at
            FROM analysis_runs WHERE user_id = ? ORDER BY id DESC LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_analysis_run(run_id: int) -> dict[str, Any] | None:
    conn = get_conn()
    try:
        row = conn.execute("SELECT payload_json FROM analysis_runs WHERE id = ?", (run_id,)).fetchone()
        return json.loads(row["payload_json"]) if row else None
    finally:
        conn.close()


def get_watchlist(user_id: int) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT id, ticker, label, added_at FROM watchlists WHERE user_id = ? ORDER BY id ASC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def add_watchlist_item(user_id: int, ticker: str, label: str = "") -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO watchlists (user_id, ticker, label, added_at) VALUES (?, ?, ?, ?)",
            (user_id, ticker.upper().strip(), label.strip(), _now_iso()),
        )
        conn.commit()
    finally:
        conn.close()
    return get_watchlist(user_id)


def remove_watchlist_item(user_id: int, ticker: str) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        conn.execute("DELETE FROM watchlists WHERE user_id = ? AND ticker = ?", (user_id, ticker.upper().strip()))
        conn.commit()
    finally:
        conn.close()
    return get_watchlist(user_id)


def list_paper_trades(user_id: int) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM paper_trades WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_paper_trade(user_id: int, data: dict[str, Any]) -> dict[str, Any]:
    conn = get_conn()
    try:
        cur = conn.execute(
            """
            INSERT INTO paper_trades (
                user_id, ticker, direction, quantity, entry_price, current_price,
                target_price, stop_price, signal_prob, notes, status, opened_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?)
            """,
            (
                user_id,
                data["ticker"].upper().strip(),
                data.get("direction", "LONG"),
                float(data["quantity"]),
                float(data["entry_price"]),
                float(data["entry_price"]),
                data.get("target_price"),
                data.get("stop_price"),
                data.get("signal_prob"),
                data.get("notes", ""),
                _now_iso(),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM paper_trades WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def close_paper_trade(user_id: int, trade_id: int, exit_price: float) -> dict[str, Any] | None:
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE paper_trades SET status = 'CLOSED', current_price = ?, closed_at = ? WHERE id = ? AND user_id = ?",
            (float(exit_price), _now_iso(), trade_id, user_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM paper_trades WHERE id = ? AND user_id = ?", (trade_id, user_id)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_alerts(user_id: int) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM alerts WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_alert(user_id: int, ticker: str, condition_type: str, threshold: float) -> dict[str, Any]:
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO alerts (user_id, ticker, condition_type, threshold, active, created_at) VALUES (?, ?, ?, ?, 1, ?)",
            (user_id, ticker.upper().strip(), condition_type, float(threshold), _now_iso()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM alerts WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def delete_alert(user_id: int, alert_id: int) -> None:
    conn = get_conn()
    try:
        conn.execute("DELETE FROM alerts WHERE id = ? AND user_id = ?", (alert_id, user_id))
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# API Key Verification, Prediction Cache & Live Accuracy Tracking
# ---------------------------------------------------------------------------

def verify_api_key(raw_key: str) -> tuple[int, str] | None:
    """Validate incoming X-API-Key against SHA-256 hash stored in DB."""
    if not raw_key or not raw_key.startswith("qp_live_"):
        return None
    key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    conn = get_conn()
    try:
        row = conn.execute(
            """
            SELECT u.id, u.plan FROM api_keys k
            JOIN users u ON u.id = k.user_id
            WHERE k.key_hash = ?
            """,
            (key_hash,),
        ).fetchone()
        return (int(row["id"]), str(row["plan"])) if row else None
    finally:
        conn.close()


def make_prediction_cache_key(ticker: str, period: str, label_method: str, horizon: int, alpha: float) -> str:
    raw = f"{ticker.upper().strip()}|{period}|{label_method}|{horizon}|{alpha:.2f}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def get_cached_prediction(cache_key: str) -> tuple[dict[str, Any], float] | None:
    now_ts = datetime.now(timezone.utc).timestamp()
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT payload_json, updated_at, expires_at FROM prediction_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
        if not row or float(row["expires_at"]) < now_ts:
            return None
        return json.loads(row["payload_json"]), float(row["updated_at"])
    except Exception:
        return None
    finally:
        conn.close()


def set_cached_prediction(cache_key: str, ticker: str, payload: dict[str, Any], ttl_seconds: int = PREDICTION_CACHE_TTL) -> None:
    now_ts = datetime.now(timezone.utc).timestamp()
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO prediction_cache (cache_key, ticker, payload_json, updated_at, expires_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                payload_json = excluded.payload_json,
                updated_at = excluded.updated_at,
                expires_at = excluded.expires_at
            """,
            (cache_key, ticker.upper().strip(), json.dumps(payload), now_ts, now_ts + ttl_seconds),
        )
        conn.commit()
    finally:
        conn.close()


def count_cached_predictions() -> int:
    conn = get_conn()
    try:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM prediction_cache").fetchone()
        return int(row["cnt"]) if row else 0
    finally:
        conn.close()


def log_prediction_snapshot(user_id: int, result: dict[str, Any]) -> None:
    """Persist live prediction snapshot for future accuracy auditing."""
    meta = result["meta"]
    fc = result["forecast"]
    ai = result.get("ai_analysis") or {}
    base_dt = datetime.fromisoformat(result["quote"]["as_of"])
    # Approximate calendar target date from trading days (H * 7 / 5)
    target_dt = base_dt + timedelta(days=int(round(meta["horizon"] * 1.45)))
    pred_dir = "UP" if fc["prob_up"] >= 0.5 else "DOWN"
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO predictions_log (
                user_id, ticker, horizon, base_date, target_date, base_price,
                prob_up, predicted_dir, risk_score, conformal_verdict, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                meta["ticker"],
                int(meta["horizon"]),
                str(result["quote"]["as_of"]),
                target_dt.strftime("%Y-%m-%d"),
                float(result["quote"]["price"]),
                float(fc["prob_up"]),
                pred_dir,
                int(ai.get("risk_score", 50)),
                str(fc["conformal"]["verdict"]),
                _now_iso(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def list_prediction_logs(limit: int = 50) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM predictions_log ORDER BY base_date DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
