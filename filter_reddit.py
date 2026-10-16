import json
import csv
import re
import random
from pathlib import Path
from collections import Counter

# ==========================================
# 1. SETTINGS
# ==========================================

DATA_FOLDER = Path("reddit_data")
SAMPLE_SIZE = 100
RANDOM_SEED = 57

KEYWORDS = [
    "AI",
    "Artificial Intelligence",
    "LLM",
    "Large Language Model",
    "GenAI",
    "Generative AI",
    "ChatGPT",
    "GPT",
    "Gemini",
    "Claude",
    "deepfake",
    "deep fake",
    "AI bot",
    "bot generated",
    "AI agent",
    "chatbot",
    "automated scam",
    "AI-generated image",
    "AI images",
    "AI phishing",
    "AI impersonation",
    "voice cloning",
    "AI-generated",
    "synthetic voice",
    "voice changer",
    "AI voice cloning",
    "AI text",
    "AI calls"
]

# ==========================================
# 2. KEYWORD MATCHING
# ==========================================

def create_pattern(keyword):
    """
    Case-insensitive whole-word matching.
    Spaces and hyphens are interchangeable.
    """

    parts = re.split(r"[\s-]+", keyword)

    expression = r"[\s-]+".join(
        re.escape(part) for part in parts
    )

    return re.compile(
        r"(?<!\w)" + expression + r"(?!\w)",
        re.IGNORECASE
    )


PATTERNS = {
    keyword: create_pattern(keyword)
    for keyword in KEYWORDS
}



def find_matches(text):
    return [
        keyword
        for keyword, pattern in PATTERNS.items()
        if pattern.search(text)
    ]


# ==========================================
# 3. LOAD ARCTIC SHIFT JSONL FILES
# ==========================================

def load_posts(filepath):
    """
    Reads one Reddit post per line.

    Works with Arctic Shift JSONL exports,
    including files ending in .json.
    """

    with filepath.open(
        "r",
        encoding="utf-8"
    ) as file:

        for line_number, line in enumerate(
            file, start=1
        ):

            if not line.strip():
                continue

            try:
                post = json.loads(line)

                if isinstance(post, dict):
                    yield post

            except json.JSONDecodeError:
                print(
                    f"Invalid JSON: {filepath.name}, "
                    f"line {line_number}"
                )


# ==========================================
# 4. READ BOTH FILES AND FILTER POSTS
# ==========================================

if not DATA_FOLDER.exists():
    raise FileNotFoundError(
        "Folder 'reddit_data' does not exist."
    )

files = sorted(
    filepath
    for filepath in DATA_FOLDER.iterdir()
    if filepath.suffix.lower() in (".json", ".jsonl")
)

if not files:
    raise FileNotFoundError(
        "No JSON or JSONL files found."
    )

candidates = []
seen_posts = set()

total_scanned = 0
removed_count = 0
duplicate_count = 0

removed_markers = {
    "[removed]",
    "[deleted]",
    "[removed by moderator]",
    "[deleted by user]"
}

for filepath in files:

    print(f"\nReading: {filepath.name}", flush=True)

    for post in load_posts(filepath):

        total_scanned += 1

        if total_scanned % 10000 == 0:
            print(
                f"Processed {total_scanned:,} posts; "
                f"found {len(candidates):,} candidates",
                flush=True
            )

        # ----------------------------------
        # Get original post information
        # ----------------------------------

        title = str(
            post.get("title") or ""
        ).strip()

        body = str(
            post.get("selftext") or ""
        ).strip()

        post_id = str(
            post.get("id") or ""
        )

        subreddit = str(
            post.get("subreddit")
            or filepath.stem
        )

        # ----------------------------------
        # Check updated Arctic Shift metadata
        # ----------------------------------

        metadata = post.get("_meta") or {}

        if not isinstance(metadata, dict):
            metadata = {}

        edited_title = str(
            metadata.get("edited_title") or ""
        ).strip()

        # ----------------------------------
        # Exclude removed/deleted posts
        # ----------------------------------

        if (
            title.lower() in removed_markers
            or edited_title.lower() in removed_markers
        ):
            removed_count += 1
            continue

        if post.get("removed_by_category"):
            removed_count += 1
            continue

        # Treat removed body as empty,
        # but preserve legitimate title-only posts.
        if body.lower() in removed_markers:
            body = ""

        # Skip posts with no usable content
        if not title and not body:
            continue

        # ----------------------------------
        # Find keywords in title and body
        # ----------------------------------

        title_matches = find_matches(title)
        body_matches = find_matches(body)

        matched_keywords = [
            keyword
            for keyword in KEYWORDS
            if (
                keyword in title_matches
                or keyword in body_matches
            )
        ]

        if not matched_keywords:
            continue

        # ----------------------------------
        # Remove duplicate posts
        # ----------------------------------

        if post_id:
            unique_id = post_id
        else:
            unique_id = (
                subreddit.lower(),
                title,
                body
            )

        if unique_id in seen_posts:
            duplicate_count += 1
            continue

        seen_posts.add(unique_id)

        # ----------------------------------
        # Create original Reddit link
        # ----------------------------------

        permalink = str(
            post.get("permalink") or ""
        )

        if permalink.startswith("/"):
            permalink = (
                "https://www.reddit.com"
                + permalink
            )

        elif not permalink and post_id:
            permalink = (
                "https://www.reddit.com/comments/"
                + post_id
                + "/"
            )

        # ----------------------------------
        # Save matching candidate
        # ----------------------------------

        candidates.append({
            "post_id": post_id,
            "subreddit": subreddit,
            "created_utc": post.get(
                "created_utc", ""
            ),
            "title": title,
            "selftext": body,
            "permalink": permalink,
            "matched_keywords": ", ".join(
                matched_keywords
            ),
            "title_keywords": ", ".join(
                title_matches
            ),
            "body_keywords": ", ".join(
                body_matches
            )
        })


# ==========================================
# 5. EXPORT ALL CANDIDATES TO CSV
# ==========================================

COLUMNS = [
    "post_id",
    "subreddit",
    "created_utc",
    "title",
    "selftext",
    "permalink",
    "matched_keywords",
    "title_keywords",
    "body_keywords"
]


def export_csv(filename, posts):

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(posts)


export_csv(
    "candidate_posts.csv",
    candidates
)


# ==========================================
# 6. RANDOMLY SELECT 100 POSTS
# ==========================================

rng = random.Random(RANDOM_SEED)

sample = rng.sample(
    candidates,
    min(SAMPLE_SIZE, len(candidates))
)

export_csv(
    "sample_100.csv",
    sample
)


# ==========================================
# 7. CREATE READABLE TXT FILE
# ==========================================

with open(
    "sample_100_readable.txt",
    "w",
    encoding="utf-8"
) as file:

    for number, post in enumerate(
        sample, start=1
    ):

        file.write("=" * 65 + "\n")
        file.write(f"POST #{number}\n")
        file.write("=" * 65 + "\n\n")

        file.write(
            f"Subreddit: r/{post['subreddit']}\n\n"
        )

        file.write(
            f"Link: {post['permalink']}\n\n"
        )

        file.write(
            f"Title: {post['title']}\n\n"
        )

        file.write("Body:\n")

        file.write(
            post["selftext"]
            or "[No body text]"
        )

        file.write("\n\n")

        file.write(
            "Matched keywords: "
            + post["matched_keywords"]
            + "\n\n"
        )


# ==========================================
# 8. PRINT RESULTS
# ==========================================

print("\n" + "=" * 45)
print("FILTERING RESULTS")
print("=" * 45)

print(f"Total posts scanned: {total_scanned}")
print(f"Removed posts excluded: {removed_count}")
print(f"Duplicate posts excluded: {duplicate_count}")
print(f"Unique candidate posts: {len(candidates)}")
print(f"Random sample size: {len(sample)}")

# Count candidates by subreddit
print("\nCandidates by subreddit:")

subreddit_counts = Counter(
    post["subreddit"]
    for post in candidates
)

for subreddit, count in subreddit_counts.most_common():
    print(f"r/{subreddit}: {count}")

# Count keyword matches
print("\nKeyword frequencies:")

keyword_counts = Counter()

for post in candidates:

    matches = post[
        "matched_keywords"
    ].split(", ")

    for keyword in matches:
        if keyword:
            keyword_counts[keyword] += 1

for keyword, count in keyword_counts.most_common():
    print(f"{keyword}: {count}")

# Output files
print("\nFiles created:")
print("1. candidate_posts.csv")
print("2. sample_100.csv")
print("3. sample_100_readable.txt")

print("\nDone!")
