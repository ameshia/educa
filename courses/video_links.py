"""Convert supported video URLs to canonical links without contacting providers."""
import re
from urllib.parse import parse_qs, urlsplit


def canonical_video_url(value):
    try:
        url = urlsplit(value)
        if url.scheme != "https" or url.username or url.password or url.port is not None:
            return None
        host = url.hostname
        if host in {"youtube.com", "www.youtube.com", "m.youtube.com"} and url.path == "/watch":
            values = parse_qs(url.query).get("v", [])
            video_id = values[0] if len(values) == 1 else ""
        elif host == "youtu.be":
            video_id = url.path.removeprefix("/")
        else:
            video_id = ""
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return "https://www.youtube.com/watch?v=" + video_id
        if host in {"vimeo.com", "www.vimeo.com"}:
            video_id = url.path.removeprefix("/")
            if re.fullmatch(r"[0-9]{1,15}", video_id):
                return "https://vimeo.com/" + video_id
    except (ValueError, TypeError):
        return None
    return None
