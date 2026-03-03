# Image Prompter - Multi-module/Multi-interface image generator helper
Image Prompter is a python program that allows users to generate a series of images of characters of their choosing
using rented gpus from multiple providers (e.g. VastAI, runpod, ...).
GPU Renting services have a great drawback: they cost money. Image Prompter's objective is to allow users to generate their images
with as little money as possible.

Users of Image Prompter are expert users/programmers: they know how to read status codes, errors, have a discrete understanding of how
image generation and ai works, and are not afraid to see errors about things going wrong.

# Structure
Image Prompter is structured to be as modular as possible.
Features are organized in two subdirectories:
- modules/: keeps all modules for the backend, to be used to interact with image generators or specific services (sd forge, comfyui, vastai, ...)
- interfaces/: keeps all interfaced for the frontend, interfacing with the end user in a multitude of ways (telegram bot, website, ...)

Being so modular in both backend and frontend, good interfaces AND contracts MUST be established between backend and frontend, and frontend and user.
The project also uses important programming principles, such as (but not limited to): DRY, KISS, YAGNI and SOLID (where applicable).

At the root of the project we should find info about the project itself, and the bridge between frontend and backend: an user will start the script like:
```bash
    .venv/bin/python main.py --interface telegram
````

OR

```bash
    .venv/bin/python main.py --interface website
````

and the script will use that interface.

# Config
Some configuration CANNOT be handled interface-side; such configuration is part of the interface configuration itself:
- telegram, for example, needs a telegram bot id to function; one cannot set this id from the interface itself, and instead has to set it by hand code-side
...

Such configuration will be put in `settings.json`.

Other parts of the project that CAN be configured after having connected to an interface will instead live in `config.json`.
This is generally configuration regarding the modules we have developed for the project:
- sd forge rest bearer auth token
- sd forge endpoint ip
- vastai api key
...

Characters and Carousels are defined in
- characters/ which contains a JSON files with a dictionary, where a key is a series name, and the value is a list of strings of characters we want to generate
- configs/ which defines `scenes`, made up of optional locations, outfits, emotions and poses.

Configs define assets that can be used inside scenes. This is to avoid repeating the same list of image generation tags across different scenes.
Generally, a scene could have different valid outfits (e.g. a beach could have a character in bikini, or a swimsuit...).
Because of this reason, scenes take a list of different assets; if more than one element is defined for a specific aspect (e.g. location), a random one will be chosen.
However! If we are generating a carousel of more than one image, we want to keep outfits AND locations consistent, while still randomizing emotions and poses.
This is to ensure consistency among the carousel image generation

# Current Priorities
The project doesnt have any code yet.
We need to get a backend and a frontend started:
- telegram will be our first frontend interface
- sdforge_generator will be out first backend module
- vastai_instancer will be our second backend module

# Detailed Implementation TODOs

## Phase 1: Foundation & Setup
- [ ] Create `main.py` to handle interface selection and execution.
- [ ] Define `BaseInstancer`, `BaseGenerator`, and `BaseInterface` ABCs in `modules/base.py` and `interfaces/base.py`.
- [ ] Implement `DatabaseManager` using SQLite to track `instances`, `jobs`, and `generations`.
- [ ] Create `settings.json` (bot tokens, etc.) and `config.json` (price limits, SD Forge defaults).
- [ ] Create `.env.example` with placeholders for `VAST_AI_API_KEY` and GDrive credentials.

## Phase 2: VastAI Instancer
- [ ] Implement `VastAIInstancer` using `vastai-sdk`.
- [ ] Add GPU filtering logic: find cheapest GPU within `max_hourly_rate` and `max_rate_per_tb`.
- [ ] Implement the `cloud_copy` method to pull the SD Forge environment from Google Drive.
- [ ] Implement the `destroy` method to ensure instances are terminated immediately after use.

## Phase 3: SD Forge Generator
- [ ] Implement `SDForgeGenerator` to interact with the SD Forge REST API (`/sdapi/v1/txt2img`).
- [ ] Develop the Prompt Builder:
    - [ ] Randomly select 1 Location and 1 Outfit per character for the carousel.
    - [ ] Randomize Poses and Emotions for each image in the carousel.
    - [ ] Format prompts using `positive_prompt_prefix`, `modifiers`, and `positive_prompt_postfix`.
- [ ] Implement NSFW check and retry logic based on `config.json`.

## Phase 4: Telegram Interface
- [ ] Initialize the Telegram bot using `python-telegram-bot`.
- [ ] Build the interactive menu:
    - [ ] Category selection (from `characters/`).
    - [ ] Arbitrary character selection (multi-select/dynamic list).
    - [ ] Scene/Config selection (from `configs/`).
- [ ] Implement the Job Orchestrator:
    - [ ] Provision GPU -> Wait for IP -> Start Generation -> Send Images -> Destroy GPU.

## Phase 5: Reliability & Validation
- [ ] Implement a "Cleanup Fail-safe": a background task or startup check to destroy any "hanging" instances from failed runs.
- [ ] Add comprehensive logging for status codes and error tracking.
- [ ] Conduct end-to-end testing of the "Money Saver" loop.

# HINTs
- sd forge has a rest API that should be used to implement programmatic interaction.
- telegram has a python library that allows an user to interact with it.
- vastai has a python library called `vastai-sdk` that allows interaction with their system through a simple python library.
- to track active gpus, jobs, ... use SQLite
- design formal Abstract Base Classes (like BaseGenerator, BaseInterface, BaseInstancer...)
- instancers have a cloud copy feature that allows cloud copying from a specific connection id + a path for the cloud to backup from
- secrets must go into the .env file. provide a .env.example
