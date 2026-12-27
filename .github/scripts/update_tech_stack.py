#!/usr/bin/env python3
"""Update the TECH_STACK section in README.md from GitHub repository languages."""

import json
import os
import re
import sys
import urllib.request
from collections import Counter

USERNAME = os.environ.get("GITHUB_USER", "noctican")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = os.environ.get("README_PATH", "README.md")

START_MARKER = "<!-- TECH_STACK:START -->"
END_MARKER = "<!-- TECH_STACK:END -->"

# Map GitHub Linguist language names to skillicons.dev icon IDs.
LANG_TO_ICON = {
    "JavaScript": "js",
    "TypeScript": "ts",
    "Python": "py",
    "Java": "java",
    "Kotlin": "kotlin",
    "Swift": "swift",
    "Go": "go",
    "Rust": "rust",
    "C": "c",
    "C++": "cpp",
    "C#": "cs",
    "PHP": "php",
    "Blade": "laravel",
    "Ruby": "ruby",
    "Dart": "dart",
    "HTML": "html",
    "CSS": "css",
    "SCSS": "sass",
    "Sass": "sass",
    "Vue": "vue",
    "Svelte": "svelte",
    "Shell": "bash",
    "PowerShell": "powershell",
    "Dockerfile": "docker",
    "R": "r",
    "Lua": "lua",
    "Scala": "scala",
    "Elixir": "elixir",
    "Clojure": "clojure",
    "Haskell": "haskell",
    "Julia": "julia",
    "MATLAB": "matlab",
    "Zig": "zig",
    "Solidity": "solidity",
    "Prisma": "prisma",
    "GraphQL": "graphql",
    "Nix": "nix",
    "Astro": "astro",
    "CMake": "cmake",
    "Makefile": "cmake",
}


def github_get(url: str):
    headers = {
        "User-Agent": "update-tech-stack-script",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_languages(username: str) -> Counter:
    totals: Counter = Counter()
    page = 1
    while True:
        repos = github_get(
            f"https://api.github.com/users/{username}/repos?per_page=100&page={page}"
        )
        if not repos:
            break
        for repo in repos:
            if repo.get("fork"):
                continue
            langs_url = repo.get("languages_url")
            if langs_url:
                try:
                    repo_langs = github_get(langs_url)
                    for lang, count in repo_langs.items():
                        totals[lang] += count
                    continue
                except Exception as exc:
                    print(f"Warning: failed to fetch {langs_url}: {exc}", file=sys.stderr)
            primary = repo.get("language")
            if primary:
                totals[primary] += 1
        page += 1
    return totals


def build_block(lang_totals: Counter) -> str:
    icons = []
    seen = set()
    for lang, _ in lang_totals.most_common():
        icon = LANG_TO_ICON.get(lang)
        if icon and icon not in seen:
            seen.add(icon)
            icons.append(icon)

    if not icons:
        raise RuntimeError("No mapped skillicons found for user repositories.")

    icon_query = ",".join(icons)
    url = f"https://skillicons.dev/icons?i={icon_query}&theme=dark"
    return (
        f"{START_MARKER}\n"
        f'<div align="center">\n'
        f'  <img src="{url}" alt="Tech Stack" />\n'
        f"</div>\n"
        f"{END_MARKER}"
    )


def main() -> int:
    lang_totals = fetch_all_languages(USERNAME)
    print(f"Found {len(lang_totals)} languages: {lang_totals.most_common()}")

    new_block = build_block(lang_totals)
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        flags=re.DOTALL,
    )
    if not pattern.search(content):
        print(
            f"Error: markers {START_MARKER} ... {END_MARKER} not found in {README_PATH}",
            file=sys.stderr,
        )
        return 1

    updated = pattern.sub(new_block, content, count=1)
    if updated == content:
        print("No changes needed.")
        return 0

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"Updated {README_PATH}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
