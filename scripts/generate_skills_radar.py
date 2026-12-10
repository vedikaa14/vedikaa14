import json
import os
import urllib.request
import urllib.error
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

USERNAME = os.environ.get("GITHUB_USERNAME", "vedikaa14")
TOKEN = os.environ.get("GITHUB_TOKEN")
ROOT = Path(__file__).resolve().parents[1]
SKILLS_FILE = ROOT / "skills.json"
OUTPUT_FILE = ROOT / "assets" / "skills-radar.svg"

def github_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-profile-skills-radar"
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def fetch_language_totals():
    totals = defaultdict(int)
    page = 1

    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&per_page=100&page={page}&sort=updated"
        )
        repos = github_get(url)
        if not repos:
            break

        for repo in repos:
            if repo.get("fork"):
                continue
            if repo.get("archived"):
                continue
            if repo.get("name") == USERNAME:
                continue

            try:
                languages = github_get(repo["languages_url"])
                for language, byte_count in languages.items():
                    totals[language] += int(byte_count)
            except (urllib.error.URLError, urllib.error.HTTPError, KeyError, ValueError) as exc:
                print(f"Skipping language data for {repo.get('name')}: {exc}")

        if len(repos) < 100:
            break
        page += 1

    return totals

def load_manual_skills():
    raw = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))
    return {
        name: max(0, min(100, float(value)))
        for name, value in raw.items()
        if not name.startswith("_") and isinstance(value, (int, float))
    }

def main():
    manual = load_manual_skills()
    language_totals = fetch_language_totals()
    total_bytes = sum(language_totals.values())

    # Language values represent the percentage of code bytes across public,
    # non-fork, non-archived repositories. Manual values are self-ratings.
    # If a language is also listed in skills.json, the repository share wins.
    combined = {}
    if total_bytes:
        for language, byte_count in language_totals.items():
            combined[f"{language} (repo %)"] = 100 * byte_count / total_bytes

    for skill, rating in manual.items():
        if skill not in language_totals:
            combined[f"{skill} (self-rating)"] = rating

    if not combined:
        raise RuntimeError("No repository languages or manual skills found.")

    # Keep the chart readable by showing the strongest 12 dimensions.
    items = sorted(combined.items(), key=lambda item: item[1], reverse=True)[:12]
    labels = [item[0] for item in items]
    values = [item[1] for item in items]

    count = len(labels)
    angles = np.linspace(0, 2 * np.pi, count, endpoint=False).tolist()
    values_closed = values + values[:1]
    angles_closed = angles + angles[:1]

    plt.rcParams["font.family"] = "DejaVu Sans"
    fig = plt.figure(figsize=(9, 7), facecolor="#ffffff")
    ax = fig.add_subplot(111, polar=True)
    ax.set_facecolor("#fbf8ff")
    ax.plot(angles_closed, values_closed, color="#6F42C1", linewidth=2.5)
    ax.fill(angles_closed, values_closed, color="#B57EDC", alpha=0.28)
    ax.scatter(angles, values, color="#9B59B6", s=38, zorder=3)

    ax.set_xticks(angles)
    ax.set_xticklabels(labels, fontsize=9, color="#4B286D")
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=7, color="#9B80B5")
    ax.grid(color="#E5D8F5", linewidth=0.8)
    ax.spines["polar"].set_color("#D8C3EF")
    ax.set_title(
        "TECHNOLOGY FOOTPRINT",
        fontsize=16,
        fontweight="bold",
        color="#6F42C1",
        pad=25
    )
    fig.text(
        0.5, 0.035,
        "Repository languages = share of code bytes  |  Other skills = self-rated familiarity",
        ha="center", fontsize=8, color="#765B91"
    )
    fig.tight_layout(rect=[0.04, 0.07, 0.96, 0.96])

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_FILE, format="svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Updated {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
