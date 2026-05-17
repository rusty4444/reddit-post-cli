# reddit-post

A command-line tool for submitting posts to Reddit. Lightweight wrapper around PRAW for text and link submissions.

## Prerequisites

- Python 3.9+
- A Reddit account
- A Reddit "script" app (created via https://www.reddit.com/prefs/apps)

## Installation

```bash
pip install -r requirements.txt
```

Make the script available on your PATH:

```bash
# Option A: symlink into ~/.local/bin
ln -sf "$(pwd)/reddit-post" ~/.local/bin/reddit-post

# Option B: add the directory to PATH
export PATH="$PWD:$PATH"
```

## Setup

Run the interactive setup to configure your Reddit API credentials:

```bash
reddit-post setup
```

This will walk you through creating a Reddit app and test the connection before saving credentials to `~/.reddit/config.json`.

### Manual config

Alternatively, copy and fill in the example config:

```bash
cp config.example.json ~/.reddit/config.json
$EDITOR ~/.reddit/config.json
```

**Required Reddit app type:** "script" (personal use script)
**Redirect URI:** `http://localhost:8080` (required by Reddit but unused)

## Usage

### Text post

```bash
reddit-post text python "My title" "Body text here"
```

### Link post

```bash
reddit-post link programming "Check this out" "https://example.com"
```

### Optional flags

```bash
reddit-post text my_subreddit "Title" "Body" --flair "Discussion" --nsfw
```

### Check status

```bash
reddit-post status
```

Shows your authenticated username, karma, and rate limit info.

## Reddit API rate limits

Free script apps get 100 requests per minute via OAuth. More than enough for
sporadic posting. See https://old.reddit.com/dev/api for details.

## License

MIT
