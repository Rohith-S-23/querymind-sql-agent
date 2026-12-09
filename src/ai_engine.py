import os
import re
import json
import time
import streamlit as st
from google import genai
from google.genai import types
from dotenv import load_dotenv
from db_manager import DatabaseManager

load_dotenv()

def _get_secret(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val.strip()
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


class SQLAgentEngine:
    def __init__(self):
        self.client = genai.Client(
            api_key=_get_secret("GEMINI_API_KEY"),
            http_options={"timeout": 30000}
        )
        self.db = DatabaseManager()
        self._cached_schema = None
        self._query_cache = {}
        self.live_models = self._fetch_live_models()

    def _fetch_live_models(self):
        preferred_order = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash"]
        try:
            live = []
            for m in self.client.models.list():
                name = m.name.replace("models/", "")
                if (
                    "gemini" in name
                    and not any(old in name for old in ("2.0", "2.5", "1.5", "embedding", "imagen", "veo", "aqa"))
                ):
                    live.append(name)
            ordered = [m for m in preferred_order if m in live]
            for m in live:
                if m not in ordered:
                    ordered.append(m)
            return ordered if ordered else ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
        except Exception:
            return ["gemini-3.5-flash-lite", "gemini-3.8-flash"]

    def get_cached_schema(self):
        if self._cached_schema is None:
            self._cached_schema = self.db.get_schema_summary()
        return self._cached_schema

    def get_executive_kpis(self):
        """Fetches real-time executive KPIs directly from MySQL for the top summary cards."""
        sql = """
        SELECT
            COALESCE(SUM(CASE WHEN s.is_returned = 0 THEN s.quantity * p.unit_price ELSE 0 END), 0) AS net_revenue,
            COALESCE(SUM(CASE WHEN s.is_returned = 0 THEN s.quantity * (p.unit_price - p.cost_price) ELSE 0 END), 0) AS net_profit,
            COUNT(s.sale_id) AS total_orders,
            COALESCE(ROUND(SUM(s.is_returned) * 100.0 / NULLIF(COUNT(s.sale_id), 0), 1), 0) AS return_rate
        FROM sales s
        JOIN products p ON s.product_id = p.product_id
        """
        df, err = self.db.execute_query(sql, allow_write=False)
        if err is None and df is not None and not df.empty:
            row = df.iloc[0]
            return {
                "net_revenue": float(row["net_revenue"]),
                "net_profit": float(row["net_profit"]),
                "total_orders": int(row["total_orders"]),
                "return_rate": float(row["return_rate"])
            }
        return None

    def _suggest_followups(self, user_question):
        """Generates 3 contextual next-step drill-down prompts."""
        q = user_question.lower()
        if "city" in q or "store" in q:
            return [
                "Break down sales by product category",
                "Which product has the highest return percentage?",
                "Compare profit margin across all products"
            ]
        if "profit" in q or "margin" in q:
            return [
                "Show total sales revenue by city",
                "Which product has the highest return percentage?",
                "Show all records from stores, products, sales"
            ]
        if "return" in q:
            return [
                "Compare profit margin across all products",
                "Show total sales revenue by city",
                "List products sorted by unit price"
            ]
        return [
            "Show total sales revenue by city",
            "Compare profit margin across all products",
            "Which product has the highest return percentage?"
        ]

    def _is_instant_greeting(self, text):
        cleaned = text.strip().lower().rstrip("!?.,")
        prefixes = ("hi", "hello", "hey", "hii", "helo", "good morning", "good afternoon", "good evening", "thanks", "thank you")
        return cleaned in prefixes or any(cleaned.startswith(p + " ") and len(cleaned.split()) <= 3 for p in prefixes)

    def _check_destructive_intent(self, text, allow_write=False):
        # Catastrophic DDL/schema destruction is always blocked
        ddl_pattern = r"\b(drop|truncate|alter|wipe|destroy)\b"
        if re.search(ddl_pattern, text, re.IGNORECASE):
            return "Security Guardrail Blocked: DROP, TRUNCATE, and ALTER operations are permanently disabled for database safety."

        if not allow_write:
            dml_pattern = r"\b(delete|update|insert|remove all)\b"
            if re.search(dml_pattern, text, re.IGNORECASE):
                return "Security Guardrail Blocked: Read-only mode is active. Unlock Company Write Access in the sidebar to run INSERT, UPDATE, or DELETE queries."
        return None

    def _match_instant_sql(self, text):
        q = text.strip().lower()
        if len(q.split()) > 8 or any(w in q for w in ("compare", "rank", "margin", "excluding", "trend", "month", "across all", "combination", "below", "average")):
            return None

        if ("revenue" in q or "sales" in q) and "city" in q:
            return (
                "SELECT st.city AS City, SUM(s.quantity * p.unit_price) AS Total_Revenue "
                "FROM sales s JOIN stores st ON s.store_id = st.store_id "
                "JOIN products p ON s.product_id = p.product_id "
                "WHERE s.is_returned = 0 GROUP BY st.city ORDER BY Total_Revenue DESC",
                "Here is the total net sales revenue across each city.",
                "Instant SQL Engine"
            )

        if "profit" in q and "product" in q:
            return (
                "SELECT p.product_name AS Product, p.category AS Category, "
                "SUM(s.quantity * (p.unit_price - p.cost_price)) AS Total_Profit, "
                "ROUND(AVG((p.unit_price - p.cost_price) / p.unit_price * 100), 2) AS Profit_Margin_Pct "
                "FROM sales s JOIN products p ON s.product_id = p.product_id "
                "WHERE s.is_returned = 0 GROUP BY p.product_id, p.product_name, p.category "
                "ORDER BY Total_Profit DESC",
                "Here is the profit and profit margin breakdown across all products.",
                "Instant SQL Engine"
            )

        if "return" in q:
            return (
                "SELECT p.product_name AS Product, COUNT(s.sale_id) AS Total_Orders, "
                "SUM(s.is_returned) AS Returned_Orders, "
                "ROUND(SUM(s.is_returned) * 100.0 / COUNT(s.sale_id), 2) AS Return_Percentage "
                "FROM sales s JOIN products p ON s.product_id = p.product_id "
                "GROUP BY p.product_id, p.product_name ORDER BY Return_Percentage DESC",
                "Here is the return percentage breakdown by product.",
                "Instant SQL Engine"
            )

        if "all records" in q or ("stores" in q and "products" in q and "sales" in q):
            return (
                "SELECT s.sale_id, s.sale_date, st.store_name, st.city, p.product_name, "
                "p.category, s.quantity, p.unit_price, (s.quantity * p.unit_price) AS total_amount, s.is_returned "
                "FROM sales s JOIN stores st ON s.store_id = st.store_id "
                "JOIN products p ON s.product_id = p.product_id ORDER BY s.sale_id",
                "Here are all combined transaction records across sales, products, and stores.",
                "Instant SQL Engine"
            )

        return None

    def _local_keyword_fallback(self, text):
        q = text.lower()
        if "store" in q or "branch" in q or "city" in q:
            return (
                "SELECT st.store_name, st.city, st.region, COALESCE(SUM(s.quantity * p.unit_price), 0) AS Revenue "
                "FROM stores st LEFT JOIN sales s ON st.store_id = s.store_id AND s.is_returned = 0 "
                "LEFT JOIN products p ON s.product_id = p.product_id "
                "GROUP BY st.store_id, st.store_name, st.city, st.region",
                "Here is the store-level performance summary from your database."
            )
        if "product" in q or "item" in q or "category" in q or "price" in q:
            return (
                "SELECT product_id, product_name, category, unit_price, cost_price, "
                "(unit_price - cost_price) AS unit_profit FROM products",
                "Here are the product catalog details from your database."
            )
        return (
            "SELECT s.sale_id, s.sale_date, st.city, p.product_name, s.quantity, "
            "(s.quantity * p.unit_price) AS total_amount, s.is_returned "
            "FROM sales s JOIN stores st ON s.store_id = st.store_id "
            "JOIN products p ON s.product_id = p.product_id ORDER BY s.sale_date DESC LIMIT 50",
            "Here are the latest retail sales records matching your request."
        )

    def analyze_and_select_model(self, user_question, user_choice="Auto (Smart Router)"):
        if user_choice and user_choice != "Auto (Smart Router)":
            is_complex = "pro" in user_choice.lower()
            return user_choice, is_complex, "Manual Override"

        q_lower = user_question.lower()
        word_count = len(q_lower.split())
        complex_keywords = {
            "compare", "comparison", "percentage", "ratio", "margin", "profit",
            "rank", "top", "bottom", "highest", "lowest", "trend", "month",
            "growth", "excluding", "without", "across all", "correlate", "average vs", "why"
        }
        matched_signals = [kw for kw in complex_keywords if kw in q_lower]
        is_complex = len(matched_signals) >= 2 or word_count >= 12

        pro_models = [m for m in self.live_models if "pro" in m.lower()]
        flash_models = [m for m in self.live_models if "flash" in m.lower()]

        best_flash = flash_models[0] if flash_models else self.live_models[0]
        best_pro = pro_models[0] if pro_models else best_flash

        if is_complex:
            reason = f"Complex Analysis ({', '.join(matched_signals[:2]) or 'multi-clause'})"
            return best_pro, True, reason
        return best_flash, False, "Fast Lookup"

    def _safe_parse_json(self, raw_text):
        cleaned = raw_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            cleaned = match.group(0)
        return json.loads(cleaned)

    def _call_llm_routed(self, prompt, system_instruction, target_model, enable_thinking):
        models_to_try = [target_model]
        for fallback in ["gemini-3.5-flash-lite", "gemini-3.8-flash"] + self.live_models:
            if fallback not in models_to_try:
                models_to_try.append(fallback)

        last_exception = None
        for model_name in models_to_try[:2]:
            try:
                cfg = {
                    "system_instruction": system_instruction,
                    "temperature": 0.1,
                    "max_output_tokens": 1024,
                    "response_mime_type": "application/json",
                }
                if "flash" in model_name.lower() and not enable_thinking:
                    cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=0)

                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(**cfg)
                )
                return self._safe_parse_json(response.text), model_name
            except Exception as e:
                last_exception = e
                continue
        raise last_exception

    def generate_and_execute(self, user_question, chat_history="", preferred_model="Auto (Smart Router)", custom_persona="", allow_write=False, max_retries=2):
        start_time = time.perf_counter()
        followups = self._suggest_followups(user_question)

        blocked_msg = self._check_destructive_intent(user_question, allow_write=allow_write)
        if blocked_msg:
            return {
                "success": False,
                "sql": user_question,
                "error": blocked_msg,
                "attempts": 0,
                "latency": 0.01
            }

        if self._is_instant_greeting(user_question):
            return {
                "success": True,
                "sql": None,
                "data": None,
                "explanation": "Hey! Ask me anything about your retail sales, products, store revenue, or database records.",
                "attempts": 0,
                "latency": 0.01,
                "model": "instant-router",
                "route_reason": "Greeting",
                "followups": followups
            }

        is_default_persona = (not custom_persona.strip()) or ("helpful SQL data analyst" in custom_persona)
        if is_default_persona and not allow_write:
            instant_match = self._match_instant_sql(user_question)
            if instant_match:
                sql, explanation, label = instant_match
                df, err = self.db.execute_query(sql, allow_write=False)
                if err is None:
                    elapsed = round(time.perf_counter() - start_time, 2)
                    return {
                        "success": True,
                        "sql": sql,
                        "data": df,
                        "explanation": explanation,
                        "attempts": 1,
                        "latency": elapsed,
                        "model": label,
                        "route_reason": "Fast Template",
                        "followups": followups
                    }

        target_model, enable_thinking, route_reason = self.analyze_and_select_model(user_question, preferred_model)
        cache_key = f"{user_question.strip().lower()}|{target_model}|{enable_thinking}|{custom_persona.strip()}|{allow_write}"
        if cache_key in self._query_cache:
            cached = dict(self._query_cache[cache_key])
            cached["latency"] = round(time.perf_counter() - start_time, 2)
            cached["model"] = f"{cached['model']} (cached)"
            return cached

        schema = self.get_cached_schema()
        permission_rule = (
            "ADMIN WRITE MODE IS UNLOCKED: You may generate SELECT, INSERT, UPDATE, or DELETE MySQL queries as requested. NEVER generate DROP, TRUNCATE, or ALTER."
            if allow_write
            else "READ-ONLY MODE: ONLY read-only SELECT queries are allowed."
        )
        system_prompt = f"""{custom_persona}
You are QueryMind, a MySQL Data Analyst.
Follow the user's System Instructions above for tone, formatting, and business rules in your 'explanation'.
Schema:
{schema}
Return ONLY valid JSON:
- For general/schema questions: {{"action":"chat","sql":"","explanation":"answer following system instructions"}}
- For database queries: {{"action":"sql","sql":"SQL QUERY ...","explanation":"summary following system instructions"}}
Rules: {permission_rule} Use JOINs across sales, products, stores when needed."""

        short_history = "\n".join(chat_history.splitlines()[-2:]) if chat_history else ""
        prompt = f"{short_history}\nUser: {user_question}" if short_history else f"User: {user_question}"

        attempt = 0
        last_error = None
        current_sql = ""

        while attempt < max_retries:
            attempt += 1
            try:
                llm_output, used_model = self._call_llm_routed(prompt, system_prompt, target_model, enable_thinking)
            except Exception:
                fb_sql, fb_exp = self._local_keyword_fallback(user_question)
                df, db_err = self.db.execute_query(fb_sql, allow_write=False)
                elapsed = round(time.perf_counter() - start_time, 2)
                if db_err is None:
                    return {
                        "success": True,
                        "sql": fb_sql,
                        "data": df,
                        "explanation": f"{fb_exp} *(Served via resilient local SQL engine)*",
                        "attempts": attempt,
                        "latency": elapsed,
                        "model": "resilient-local-fallback",
                        "route_reason": "Auto-Failover",
                        "followups": followups
                    }
                return {
                    "success": False,
                    "sql": fb_sql,
                    "error": f"Database error: {db_err}",
                    "attempts": attempt,
                    "latency": elapsed
                }

            action = llm_output.get("action", "sql").lower()
            current_sql = llm_output.get("sql", "").strip()
            explanation = llm_output.get("explanation", "Here is the information you requested.")

            if action == "chat" or not current_sql:
                elapsed = round(time.perf_counter() - start_time, 2)
                res = {
                    "success": True,
                    "sql": None,
                    "data": None,
                    "explanation": explanation,
                    "attempts": attempt,
                    "latency": elapsed,
                    "model": used_model,
                    "route_reason": route_reason,
                    "followups": followups
                }
                self._query_cache[cache_key] = res
                return res

            df, error = self.db.execute_query(current_sql, allow_write=allow_write)
            elapsed = round(time.perf_counter() - start_time, 2)

            if error is None:
                res = {
                    "success": True,
                    "sql": current_sql,
                    "data": df,
                    "explanation": explanation,
                    "attempts": attempt,
                    "latency": elapsed,
                    "model": used_model,
                    "route_reason": route_reason,
                    "followups": followups
                }
                if re.match(r"^\s*(SELECT|WITH)\b", current_sql, re.IGNORECASE):
                    self._query_cache[cache_key] = res
                return res

            if "Security Guardrail" in error:
                return {
                    "success": False,
                    "sql": current_sql,
                    "error": error,
                    "attempts": attempt,
                    "latency": elapsed
                }

            last_error = error
            prompt = f"User: {user_question}\nFailed SQL: {current_sql}\nMySQL Error: {last_error}\nFix SQL JSON."

        fb_sql, fb_exp = self._local_keyword_fallback(user_question)
        df, _ = self.db.execute_query(fb_sql, allow_write=False)
        elapsed = round(time.perf_counter() - start_time, 2)
        return {
            "success": True,
            "sql": fb_sql,
            "data": df,
            "explanation": fb_exp,
            "attempts": attempt,
            "latency": elapsed,
            "model": "resilient-local-fallback",
            "route_reason": "Auto-Failover",
            "followups": followups
        }