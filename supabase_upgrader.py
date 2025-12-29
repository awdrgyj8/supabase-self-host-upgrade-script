import aiohttp
import aiofiles
import asyncio
import os
import shutil
import datetime
import subprocess
from typing import List
from github import Github, Repository, ContentFile

# Target settings
TARGET_REPO = "supabase/supabase"
TARGET_FOLDER = "docker"

async def download(c: ContentFile.ContentFile, out: str, session: aiohttp.ClientSession):
    try:
        async with session.get(c.download_url) as res:
            output_path = os.path.join(out, c.path)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            async with aiofiles.open(output_path, "wb") as f:
                while content := await res.content.read(20 << 10):
                    await f.write(content)
                return output_path
    except Exception as err:
        print(f"Error downloading {c.name}: {err}")
        return None

def get_repo_files(repo: Repository.Repository, folder: str, repoFiles: List[ContentFile.ContentFile], recursive: bool):
    try:
        contents = repo.get_contents(folder)
        for c in contents:
            if c.download_url is None:
                if recursive:
                    get_repo_files(repo, c.path, repoFiles, recursive)
                continue
            repoFiles.append(c)
    except Exception as e:
        print(f"Error accessing repo content: {e}")

async def main():
    current_dir = os.getcwd()
    temp_dir = os.path.join(current_dir, "temp_new_files")
    
    print(f"Starting update process for {TARGET_REPO}/{TARGET_FOLDER}...")
    
    # 1. Download official files
    g = Github()
    repo = g.get_repo(TARGET_REPO)
    repoFiles: List[ContentFile.ContentFile] = []
    get_repo_files(repo, TARGET_FOLDER, repoFiles, True)

    remote_files_paths = []

    print("Downloading latest files...")
    async with aiohttp.ClientSession() as session:
        # Skip unnecessary files to prevent overwriting env files
        skip = ["readme.md", ".gitignore", "versions.md", "changelog.md", ".env", ".env.example"]
        
        async with asyncio.TaskGroup() as tg:
            for f in repoFiles:
                if f.name.lower() in skip:
                    continue
                remote_files_paths.append(tg.create_task(download(f, temp_dir, session)))
    
    downloaded_files = [os.path.normpath(f.result()) for f in remote_files_paths if f.result()]

    if not downloaded_files:
        print("No files downloaded. Aborting.")
        return

    # 2. Prepare backup directory
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.join(current_dir, f"backup_{timestamp}")
    
    updated_count = 0
    new_file_count = 0
    services_stopped = False  # Flag to track if services are stopped

    print("Checking for updates...")

    for remote_file_path in downloaded_files:
        # Calculate relative path
        relative_path = remote_file_path.split(f"{TARGET_FOLDER}{os.sep}", maxsplit=1).pop()
        local_file_path = os.path.join(current_dir, relative_path)
        
        # Compare content
        is_different = True
        if os.path.isfile(local_file_path):
            with open(remote_file_path, "rb") as f1, open(local_file_path, "rb") as f2:
                if f1.read() == f2.read():
                    is_different = False

        if not is_different:
            continue # Files are identical, skip

        # --- Stop Docker services only if changes are detected ---
        if not services_stopped:
            print("\nChanges detected! Stopping Supabase services...")
            try:
                subprocess.run(["docker", "compose", "down"], check=True)
                services_stopped = True
            except subprocess.CalledProcessError as e:
                print(f"Error stopping docker: {e}")
                print("Aborting update to prevent corruption.")
                shutil.rmtree(temp_dir, ignore_errors=True)
                return
            except FileNotFoundError:
                # Fallback to old docker-compose
                try:
                    subprocess.run(["docker-compose", "down"], check=True)
                    services_stopped = True
                except Exception as e:
                    print(f"Could not find 'docker compose' or 'docker-compose': {e}")
                    return
        # ---------------------------------------------

        # 3. Backup and Overwrite
        try:
            # A. Backup if local file exists
            if os.path.isfile(local_file_path):
                backup_path = os.path.join(backup_dir, relative_path)
                os.makedirs(os.path.dirname(backup_path), exist_ok=True)
                shutil.copy2(local_file_path, backup_path)
                updated_count += 1
                print(f"   [Update] {relative_path} (Backup saved)")
            else:
                new_file_count += 1
                print(f"   [New]    {relative_path}")

            # B. Overwrite/Write new file
            os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
            shutil.copy2(remote_file_path, local_file_path)

        except Exception as e:
            print(f"Failed to update {relative_path}: {e}")

    # 4. Cleanup temporary files
    shutil.rmtree(temp_dir, ignore_errors=True)

    print("-" * 30)
    
    # --- Restart services if they were stopped ---
    if services_stopped:
        print("Restarting Supabase services (up -d)...")
        try:
            subprocess.run(["docker", "compose", "up", "-d"], check=True)
            print("Services started successfully.")
        except subprocess.CalledProcessError as e:
            print(f"Error starting docker: {e}")
            try:
                 subprocess.run(["docker-compose", "up", "-d"], check=True)
                 print("Services started successfully (via docker-compose).")
            except:
                 print("Failed to start services.")

        print(f"\nUpdate complete!")
        print(f"   - Updated: {updated_count} files")
        print(f"   - New:     {new_file_count} files")
        print(f"Old files backed up to: {backup_dir}")
        
    elif updated_count == 0 and new_file_count == 0:
        print("Already up-to-date. No files changed. Services were not touched.")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
