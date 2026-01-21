import streamlit as st
import requests
from datetime import datetime, timedelta

# -----------------------------
# CONFIG
# -----------------------------
API_KEY = "AIzaSyBfWFXy_pY_Lp8A4F5dXGnC_Tin3hQ-KTM"  # <-- paste your key here

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEO_URL = "https://www.googleapis.com/youtube/v3/videos"
YOUTUBE_CHANNEL_URL = "https://www.googleapis.com/youtube/v3/channels"

# -----------------------------
# STREAMLIT UI
# -----------------------------
st.title("TaxHackPro Viral Topic Finder")

days = st.number_input("Enter Days to Search (1-30):", min_value=1, max_value=30, value=7)

# Rigorous tax & finance keywords
keywords = [
    "tax update 2026", "IRS tax changes 2026", "federal tax 2026",
    "state tax update", "tax deductions 2026", "property tax news",
    "capital gains 2026", "tax refund tips", "tax saving strategies",
    "IRS filing deadline", "tax planning", "tax law changes US",
    "personal finance taxes", "small business tax tips"
]

# -----------------------------
# HELPERS
# -----------------------------
def safe_get_json(url, params):
    r = requests.get(url, params=params, timeout=30)
    data = r.json()
    if "error" in data:
        st.error(data["error"].get("message", "Unknown API error"))
        return None
    return data

# Check if content is tax-related
def is_tax_related(title, desc):
    text = (title + " " + desc).lower()
    tax_terms = ["tax", "irs", "refund", "deduction", "capital gain", "federal", "state", "property"]
    return any(t in text for t in tax_terms)

# Check video length > 3 minutes
def is_long(iso_duration):
    if not iso_duration:
        return False
    # basic parse
    time_str = iso_duration.replace("PT", "")
    hrs = 0
    mins = 0
    secs = 0
    if "H" in time_str:
        parts = time_str.split("H")
        hrs = int(parts[0])
        time_str = parts[1]
    if "M" in time_str:
        parts = time_str.split("M")
        mins = int(parts[0])
        time_str = parts[1] if len(parts)>1 else ""
    if "S" in time_str:
        secs = int(time_str.replace("S", ""))
    total_seconds = hrs*3600 + mins*60 + secs
    return total_seconds >= 180  # >= 3 minutes

if st.button("Fetch Topics"):
    start_date = (datetime.utcnow() - timedelta(days=days)).isoformat("T") + "Z"
    results = []

    for keyword in keywords:
        st.write(f"Searching: {keyword}")
        
        search_params = {
            "part": "snippet",
            "q": keyword,
            "type": "video",
            "order": "viewCount",
            "publishedAfter": start_date,
            "maxResults": 10,
            "key": API_KEY
        }
        data = safe_get_json(YOUTUBE_SEARCH_URL, search_params)
        if not data:
            continue

        video_ids = [item["id"]["videoId"] for item in data["items"] if "videoId" in item["id"]]
        if not video_ids:
            continue

        # stats + duration in one call
        stats_params = {
            "part": "snippet,statistics,contentDetails",
            "id": ",".join(video_ids),
            "key": API_KEY
        }
        video_data = safe_get_json(YOUTUBE_VIDEO_URL, stats_params)
        if not video_data:
            continue

        for vid_info in video_data["items"]:
            vid = vid_info["id"]
            title = vid_info["snippet"]["title"]
            desc = vid_info["snippet"]["description"][:200]
            dur = vid_info["contentDetails"]["duration"]
            views = int(vid_info["statistics"].get("viewCount", 0))

            # skip shorts / irrelevant
            if not is_long(dur):
                continue
            if not is_tax_related(title, desc):
                continue

            results.append({
                "keyword": keyword,
                "title": title,
                "desc": desc,
                "url": f"https://www.youtube.com/watch?v={vid}",
                "views": views,
                "duration": dur
            })

    if results:
        results.sort(key=lambda x: x["views"], reverse=True)
        for r in results:
            st.markdown(
                f"**{r['keyword']}** — [{r['title']}]({r['url']})  \n"
                f"Views: {r['views']}  | Duration: {r['duration']}  \n"
                f"{r['desc']}"
            )
            st.write("---")
    else:
        st.warning("No tax-focused long videos found.")
