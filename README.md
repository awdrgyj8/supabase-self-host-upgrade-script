# Supabase Self-Hosted Docker Auto-Updater

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A Python utility script designed to automate the maintenance of [Supabase Self-Hosted](https://github.com/supabase/supabase/tree/master/docker) Docker instances.

It looks at the official Supabase repository for updates, compares it to the local configuration, and performs a secure update process, including backups and service restarts.

## Features

* **Smart Synchronization**: Fetches the latest configuration files from the official `supabase/supabase` GitHub repository.
* **Safe Backups**: Before overwriting any file, the script creates a full backup of the modified files in a `backup_YYYYMMDD_HHMMSS` directory.
* **Conditional Updates**: Docker services are only stopped and restarted if actual file changes are detected.
* **Automatic Restarts**: Automatically executes `docker compose down` and `docker compose up -d` to apply changes.
* **Environment Protection**: Automatically ignores `.env` and `.env.example` files to prevent overwriting your secrets and keys.

## Prerequisites

### System Requirements
* Python 3.10+
* Docker & Docker Compose (V2 recommended)

### Python Dependencies
Install the required libraries:

```bash
pip install aiohttp aiofiles requests pygithub
```

### Quick Start
Ensure you are inside your Supabase `docker` directory (where `docker-compose.yml` is located), then run:

```bash
pip install aiohttp aiofiles requests pygithub && \
curl -o supabase_upgrader.py https://raw.githubusercontent.com/awdrgyj8/supabase-self-host-upgrade-script/refs/heads/main/supabase_upgrader.py
python3 supabase_upgrader.py
```

## Installation & Usage

1. **Download the script**: Save `supabase_upgrader.py` into your Supabase `docker` directory (this must be the same directory where your `docker-compose.yml` resides).
2. **Run the script**:
```bash
python3 supabase_upgrader.py

```

### Example Output

```text
Starting update process for supabase/supabase/docker...
Downloading latest files...
Checking for updates...

Changes detected! Stopping Supabase services...
   [Update] docker-compose.yml (Backup saved)
   [New]    volumes/api/kong.yml
------------------------------
Restarting Supabase services (up -d)...
Services started successfully.

Update complete!
   - Updated: 1 files
   - New:     1 files
   - Backup location: /opt/supabase/backup_20251229_213000

```

## Post-Update: Check your .env

Official Supabase updates often introduce new environment variables to `docker-compose.yml`.

After an update, check the output logs. If you see warnings like:
`WARN[0000] The "VARIABLE_NAME" variable is not set. Defaulting to a blank string.`

It means your local `.env` file is missing new configurations required by the latest version.
**Action Required**: Please manually add the missing variables to your `.env` file to ensure all services function correctly.

## License

This project is licensed under the [MIT License](https://www.google.com/search?q=LICENSE).
