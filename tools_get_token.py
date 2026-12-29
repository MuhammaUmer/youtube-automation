"""One-time OAuth consent: apne Google account se, apne channel ke liye.

Pehle Google Cloud Console mein apna project banao, YouTube Data API v3
enable karo, Desktop OAuth client banao, client_secret.json download
karke data/ mein rakho. Phir: python tools_get_token.py
Browser khulega, APNA account aur APNA channel select karo, Allow karo.
Token data/youtube-token.json mein save hoga. Kabhi share/commit mat karo.
"""
from pathlib import Path

from yt_auto.youtube_uploader import SCOPES


def main() -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow
    secret = Path("data/client_secret.json")
    if not secret.exists():
        raise SystemExit("data/client_secret.json missing. README step 3 dekho.")
    flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
    creds = flow.run_local_server(port=0)
    out = Path("data/youtube-token.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(creds.to_json())
    print(f"Token saved: {out} (share/commit kabhi nahi)")


if __name__ == "__main__":
    main()
