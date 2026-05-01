#!/usr/bin/env python3
"""YouTube Music library management CLI — auth via Chrome browser cookies."""

import sys
import os
import json
import time
import hashlib
import shutil
import subprocess
import argparse
import http.cookiejar
from pathlib import Path

try:
    from ytmusicapi import YTMusic
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Run: pip3 install ytmusicapi browser-cookie3")
    sys.exit(1)

AUTH_CACHE = Path.home() / ".cache" / "ytmusic-skill" / "browser.json"
COOKIE_TMP = Path.home() / ".cache" / "ytmusic-skill" / "chrome_cookies.txt"

# ── Auth ──────────────────────────────────────────────────────────────────────

def _build_auth_from_cookies(cookie_file: Path) -> dict:
    cj = http.cookiejar.MozillaCookieJar(str(cookie_file))
    cj.load(ignore_discard=True, ignore_expires=True)
    cookies = {c.name: c.value for c in cj
               if "youtube.com" in c.domain or "google.com" in c.domain}

    if "LOGIN_INFO" not in cookies:
        raise RuntimeError("LOGIN_INFO cookie missing — make sure Chrome has an active YouTube session")

    sapisid = cookies.get("__Secure-3PAPISID", cookies.get("SAPISID", ""))
    if not sapisid:
        raise RuntimeError("SAPISID not found in Chrome cookies")

    ts = int(time.time())
    sapisidhash = hashlib.sha1(
        f"{ts} {sapisid} https://music.youtube.com".encode()
    ).hexdigest()

    cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items()) + "; SOCS=CAI"
    return {
        "cookie": cookie_str,
        "authorization": f"SAPISIDHASH {ts}_{sapisidhash}",
        "x-goog-authuser": "0",
        "x-origin": "https://music.youtube.com",
    }


def _refresh_auth():
    """Export Chrome cookies via yt-dlp and rebuild browser.json."""
    AUTH_CACHE.parent.mkdir(parents=True, exist_ok=True)

    # Use a single known video to trigger a full session cookie dump
    result = subprocess.run(
        ["yt-dlp", "--cookies-from-browser", "chrome",
         "--cookies", str(COOKIE_TMP),
         "--skip-download", "--quiet", "--no-warnings",
         "--flat-playlist",
         "https://www.youtube.com/watch?v=dQw4w9WgXcQ"],
        capture_output=True, text=True, timeout=30
    )
    if not COOKIE_TMP.exists():
        raise RuntimeError(f"yt-dlp cookie export failed: {result.stderr[:200]}")

    auth = _build_auth_from_cookies(COOKIE_TMP)
    AUTH_CACHE.write_text(json.dumps(auth, indent=2))
    return auth


def _get_yt(force_refresh: bool = False) -> YTMusic:
    if force_refresh or not AUTH_CACHE.exists():
        _refresh_auth()

    yt = YTMusic(str(AUTH_CACHE))

    # Quick auth check
    try:
        yt.get_library_playlists(limit=1)
    except Exception:
        # Auth stale — refresh and retry once
        _refresh_auth()
        yt = YTMusic(str(AUTH_CACHE))

    return yt


# ── Helpers ───────────────────────────────────────────────────────────────────

def _track_line(t: dict, show_index: int | None = None) -> str:
    title = t.get("title", "?")
    artist = (t.get("artists") or [{}])[0].get("name", "?")
    explicit = "E " if t.get("isExplicit") else "  "
    vid = t.get("videoId", "")
    prefix = f"{show_index:3}. " if show_index is not None else ""
    return f"{prefix}{explicit}{title} — {artist}  [{vid}]"


def _resolve_playlist(yt: YTMusic, name_or_id: str) -> tuple[str, str]:
    """Return (playlistId, title) matching name_or_id."""
    playlists = yt.get_library_playlists(limit=50)
    # Exact ID match
    for p in playlists:
        if p["playlistId"] == name_or_id:
            return p["playlistId"], p["title"]
    # Case-insensitive name match
    needle = name_or_id.lower()
    matches = [p for p in playlists if needle in p["title"].lower()]
    if len(matches) == 1:
        return matches[0]["playlistId"], matches[0]["title"]
    if len(matches) > 1:
        names = ", ".join(p["title"] for p in matches)
        raise SystemExit(f"Ambiguous playlist name '{name_or_id}': {names}")
    raise SystemExit(f"Playlist not found: '{name_or_id}'")


# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_liked(args):
    yt = _get_yt()
    liked = yt.get_liked_songs(limit=args.limit)
    tracks = liked.get("tracks", [])
    print(f"Liked Music — {len(tracks)} tracks (newest first)\n")
    for i, t in enumerate(tracks, 1):
        print(_track_line(t, i))


def cmd_playlists(args):
    yt = _get_yt()
    playlists = yt.get_library_playlists(limit=50)
    print(f"{'#':<4} {'Title':<40} {'Count':>6}  ID")
    print("-" * 70)
    for i, p in enumerate(playlists, 1):
        count = str(p.get("count", "?"))
        print(f"{i:<4} {p['title']:<40} {count:>6}  {p['playlistId']}")


def cmd_playlist(args):
    yt = _get_yt()
    pl_id, pl_title = _resolve_playlist(yt, args.playlist)
    pl = yt.get_playlist(pl_id, limit=args.limit)
    tracks = pl.get("tracks", [])
    print(f"{pl_title} — {len(tracks)} tracks\n")
    for i, t in enumerate(tracks, 1):
        print(_track_line(t, i))


def cmd_search(args):
    yt = _get_yt()
    query = " ".join(args.query)
    results = yt.search(query, filter="songs", limit=args.limit)
    print(f"Search: '{query}'\n")
    for i, r in enumerate(results, 1):
        print(_track_line(r, i))


def cmd_add(args):
    yt = _get_yt()
    pl_id, pl_title = _resolve_playlist(yt, args.playlist)
    query = " ".join(args.query)

    results = yt.search(query, filter="songs", limit=10)
    if not results:
        raise SystemExit(f"No results for '{query}'")

    # Pick the best explicit match if requested, otherwise first result
    target = results[0]
    if args.explicit:
        explicit_match = next((r for r in results if r.get("isExplicit")), None)
        if explicit_match:
            target = explicit_match

    vid = target.get("videoId")
    title = target.get("title", "?")
    artist = (target.get("artists") or [{}])[0].get("name", "?")
    explicit_flag = " [E]" if target.get("isExplicit") else ""

    result = yt.add_playlist_items(pl_id, [vid])
    if isinstance(result, dict) and result.get("status") == "STATUS_SUCCEEDED":
        print(f"Added to '{pl_title}': {title} — {artist}{explicit_flag}")
    else:
        print(f"Add result: {result}")


def cmd_remove(args):
    yt = _get_yt()
    pl_id, pl_title = _resolve_playlist(yt, args.playlist)
    pl = yt.get_playlist(pl_id, limit=200)
    tracks = pl.get("tracks", [])

    needle = " ".join(args.title).lower()
    matches = [t for t in tracks if needle in t.get("title", "").lower()]
    if not matches:
        raise SystemExit(f"No track matching '{needle}' in '{pl_title}'")
    if len(matches) > 1:
        print(f"Multiple matches for '{needle}':")
        for i, t in enumerate(matches, 1):
            print(f"  {i}. {_track_line(t)}")
        raise SystemExit("Be more specific.")

    t = matches[0]
    vid = t.get("videoId")
    set_vid = t.get("setVideoId")
    title = t.get("title", "?")
    artist = (t.get("artists") or [{}])[0].get("name", "?")

    result = yt.remove_playlist_items(pl_id, [{"videoId": vid, "setVideoId": set_vid}])
    if result == "STATUS_SUCCEEDED":
        print(f"Removed from '{pl_title}': {title} — {artist}")
    else:
        print(f"Remove result: {result}")


def cmd_history(args):
    yt = _get_yt()
    history = yt.get_history()
    print(f"Recent listening history — {min(len(history), args.limit)} items\n")
    for i, t in enumerate(history[:args.limit], 1):
        print(_track_line(t, i))


def cmd_refresh(args):
    print("Refreshing Chrome cookie auth...")
    _refresh_auth()
    print(f"Auth saved to {AUTH_CACHE}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(prog="ytmusic", description="YouTube Music library CLI")
    sub = parser.add_subparsers(dest="command")

    p_liked = sub.add_parser("liked", help="Recently liked songs (newest first)")
    p_liked.add_argument("--limit", type=int, default=50)

    sub.add_parser("playlists", help="List all library playlists")

    p_pl = sub.add_parser("playlist", help="Show playlist contents")
    p_pl.add_argument("playlist", help="Playlist name or ID")
    p_pl.add_argument("--limit", type=int, default=100)

    p_search = sub.add_parser("search", help="Search for songs")
    p_search.add_argument("query", nargs="+")
    p_search.add_argument("--limit", type=int, default=10)

    p_add = sub.add_parser("add", help="Search and add a song to a playlist")
    p_add.add_argument("playlist", help="Playlist name or ID")
    p_add.add_argument("query", nargs="+", help="Song search query")
    p_add.add_argument("--explicit", action="store_true", help="Prefer explicit version")

    p_remove = sub.add_parser("remove", help="Remove a song from a playlist")
    p_remove.add_argument("playlist", help="Playlist name or ID")
    p_remove.add_argument("title", nargs="+", help="Song title (partial match)")

    p_hist = sub.add_parser("history", help="Recent listening history")
    p_hist.add_argument("--limit", type=int, default=30)

    sub.add_parser("refresh", help="Force re-export Chrome cookies and rebuild auth")

    args = parser.parse_args()
    commands = {
        "liked": cmd_liked, "playlists": cmd_playlists, "playlist": cmd_playlist,
        "search": cmd_search, "add": cmd_add, "remove": cmd_remove,
        "history": cmd_history, "refresh": cmd_refresh,
    }

    if args.command not in commands:
        parser.print_help()
        sys.exit(1)

    try:
        commands[args.command](args)
    except SystemExit:
        raise
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
