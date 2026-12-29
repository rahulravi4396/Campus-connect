import os
from pathlib import Path
from flask import Flask
import httpx
from supabase import create_client, Client
from postgrest import APIError
from dotenv import load_dotenv
from markupsafe import escape

load_dotenv(Path(__file__).with_name(".env"))

supabase_url = os.environ.get("SUPABASE_URL") or os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY") or os.environ.get(
    "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY"
)

if not supabase_url or not supabase_key:
    raise RuntimeError(
        "Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY (or NEXT_PUBLIC_SUPABASE_URL "
        "and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY) in "
        f"{Path(__file__).with_name('.env')}"
    )
if "<" in supabase_url or ">" in supabase_url or "<" in supabase_key or ">" in supabase_key:
    raise RuntimeError("Replace placeholder values in .env with real Supabase credentials.")

app = Flask(__name__)

supabase: Client = create_client(
    supabase_url,
    supabase_key
)


@app.route('/')
def index():
    try:
        response = supabase.table("Users").select("*").limit(100).execute()
    except httpx.HTTPError as error:
        app.logger.exception("Could not connect to Supabase")
        return render_error("Could not connect to Supabase."), 502
    except APIError as error:
        app.logger.error("Error loading Users: %s", getattr(error, "message", error))
        return render_error("Error loading users from the database."), 502

    users = response.data or []

    user_items = []
    for user in users:
        if not isinstance(user, dict):
            continue
        email = str(user.get("email") or "Email unavailable")
        user_items.append(f"<li>{escape(email)}</li>")

    if user_items:
        content = "<ul>" + "".join(user_items) + "</ul>"
    else:
        content = (
            '<p class="empty">No users found in the Supabase <code>Users</code> table.</p>'
            '<p class="empty">Add a row in Supabase Table Editor or create an RLS select '
            "policy before viewing users here.</p>"
        )

    return render_page(content)


@app.route("/health")
def health():
    return {"status": "ok"}, 200


def render_page(content):
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Campus Connect - Users</title>
  <style>
    :root {{ color-scheme: light; font-family: Arial, sans-serif; }}
    body {{ margin: 0; background: #f4f6f8; color: #1f2937; }}
    main {{ max-width: 760px; margin: 48px auto; padding: 24px; }}
    .card {{ background: white; border-radius: 10px; padding: 24px;
             box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08); }}
    h1 {{ margin-top: 0; }}
    ul {{ line-height: 1.8; }}
    .empty {{ color: #6b7280; }}
  </style>
</head>
<body>
  <main>
    <section class="card" aria-live="polite">
      <h1>Users</h1>
      {content}
    </section>
  </main>
</body>
</html>"""


def render_error(message):
    return render_page(f'<p class="empty">{escape(message)}</p>')


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)