import pandas as pd
import streamlit as st
from supabase import Client, create_client


@st.cache_resource
def get_supabase_client() -> Client | None:
    """Initializes and caches the Supabase client using Streamlit secrets."""
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
        return create_client(url, key)
    except Exception:
        return None


def save_voyage_record(record: dict) -> tuple[bool, str]:
    """Inserts a single calculated voyage record into Supabase."""
    client = get_supabase_client()
    if not client:
        return False, "Database not connected. Check Streamlit Secrets."
    try:
        client.table("voyage_logs").insert(record).execute()
        return True, "Voyage saved to cloud database!"
    except Exception as e:
        return False, f"Failed to save record: {e}"


def fetch_voyage_history() -> pd.DataFrame:
    """Fetches all saved voyage records ordered by newest first."""
    client = get_supabase_client()
    if not client:
        return pd.DataFrame()
    try:
        response = (
            client.table("voyage_logs")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )
        return pd.DataFrame(response.data)
    except Exception:
        return pd.DataFrame()
