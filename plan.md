# Implementation Plan - Image Prompter

## 1. Overview
Image Prompter is a modular system designed to generate AI images of characters at minimum cost by dynamically renting GPUs (VastAI) and running Stable Diffusion Forge. It supports multiple frontends (starting with Telegram) and is built on SOLID principles.

## 2. Architecture

### Core Components
- **`main.py`**: Entry point. Parses `--interface` and launches the corresponding module.
- **`database.db` (SQLite)**: Persists state for instances, jobs, and generation history.
- **`settings.json`**: Static, hardware/interface-level config (e.g., Bot Token).
- **`config.json`**: Runtime/module-level config (e.g., current SD Forge IP).
- **`.env`**: Secrets (VastAI API Key, GDrive credentials).

### Abstract Base Classes (Contracts)
To ensure modularity, we will define ABCs in `modules/base.py` and `interfaces/base.py`:
- `BaseInstancer`: `provision()`, `destroy()`, `cloud_copy()`, `get_status()`.
- `BaseGenerator`: `generate(prompt_job)`, `is_ready()`.
- `BaseInterface`: `start()`, `send_notification()`, `handle_user_input()`.

## 3. Module Logic

### `vastai_instancer`
- **Provisioning**: Uses `vastai-sdk` to find the cheapest GPU meeting requirements (VRAM, DL speed).
- **Cloud Copy**: Executes the "cloud copy" command to pull the pre-configured SD Forge environment (Checkpoints, LoRAs) from Google Drive.
- **Lifecycle**: Monitors instance health and provides the IP/Port to the Generator.

### `sdforge_generator`
- **Prompt Engineering**: 
    - Loads `characters/` and `configs/`.
    - Implements "Carousel Consistency": For a single character, pick 1 Location and 1 Outfit (randomly from the scene), then generate $N$ images (between `carousel_min` and `carousel_max`) with randomized Poses and Emotions.
- **REST API**: Communicates with SD Forge's `/sdapi/v1/txt2img` endpoint.
- **Validation**: Handles NSFW filtering and retries based on `configs/*.json`.

### `telegram_bot` (Interface)
- **Menu System**: Allows users to pick:
    1. Category (from `characters/*.json`).
    2. Characters (arbitrary selection).
    3. Scene Configuration (from `configs/*.json`).
- **Job Orchestration**:
    1. Collects all requests.
    2. Triggers `VastAIInstancer`.
    3. Once the instance is ready, passes control to `SDForgeGenerator`.
    4. Notifies the user with images/zip upon completion.
    5. Triggers instance destruction.

## 4. Database Schema (SQLite)
- `instances`: `id`, `external_id`, `provider`, `ip`, `status`, `cost_per_hour`, `created_at`.
- `jobs`: `id`, `instance_id`, `interface_source`, `status`, `payload` (JSON of chars/configs), `created_at`.
- `generations`: `id`, `job_id`, `character`, `series`, `prompt`, `image_path`, `timestamp`.

## 5. Workflow (The "Money Saver" Loop)
1. **User Input**: User selects an arbitrary number of characters via Telegram.
2. **Queueing**: System creates a Job.
3. **Provisioning**: `VastAIInstancer` rents a GPU within the specified price limits (`max_hourly_rate`, `max_rate_per_tb`).
4. **Environment Setup**: `cloud_copy` pulls ~20GB of SD Forge data.
5. **Generation**: `SDForgeGenerator` sends all prompts in a batch.
6. **Delivery**: Images are sent to the user.
7. **Cleanup**: Instance is deleted immediately to stop the billing clock.

## 6. Development Phases
1. **Phase 1: Foundation**: ABCs, SQLite schema, and basic `main.py` scaffolding.
2. **Phase 2: Instancer**: Implement `vastai_instancer` with basic rent/destroy logic.
3. **Phase 3: Generator**: Implement `sdforge_generator` with prompt building and REST calls.
4. **Phase 4: Interface**: Build the Telegram bot menu and state machine.
5. **Phase 5: Integration**: Connect the pieces and implement the cleanup fail-safes.
