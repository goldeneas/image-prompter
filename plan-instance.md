# Implementation Plan - Dynamic Instance Environments

## 1. Goal
Decouple the GPU instance environment (Docker image and startup scripts) from the static `config.json`. This allows users to choose between different pre-configured environments (e.g., "RinAnime", "GeneralSD", "ComfyUI") via JSON files in a new `images/` directory.

## 2. Structural Changes

### New Directory: `images/`
- Create a directory `images/` to hold environment configurations.
- Example file: `images/rin_anime.json`
  ```json
  {
      "name": "RinAnime",
      "image": "vastai/sd-forge:latest",
      "on_start": [
          "env | grep _ >> /etc/environment",
          "wget -O /workspace/setup.sh https://example.com/setup.sh",
          "bash /workspace/setup.sh",
          "sleep infinity"
      ]
  }
  ```

### Update `modules/base.py`
- Modify `InstancerConfig` to include a list of startup commands.
  ```python
  @dataclass
  class InstancerConfig:
      max_hourly_rate: float
      max_rate_per_tb: float
      gpu_name: str
      disk_size: float
      image: str = ""
      on_start: List[str] = field(default_factory=list)
  ```

### Update `modules/vastai_instancer/instancer.py`
- Update the `provision` method to concatenate the `on_start` commands into a single string for the VastAI `onstart_cmd` parameter, using `; ` as a separator.

### Update `interfaces/telegram_bot/bot.py`
- **State Machine**: Add an `image` field to the user selection state.
- **Menu System**: Add a new selection step between "Config Selection" and "Job Confirmation" where the user chooses the Environment (from `images/`).
- **Orchestration**: Load the selected JSON from `images/` and pass the `image` and `on_start` commands to the `InstancerConfig`.

## 3. Workflow Implementation

1. **Discovery**: Implement a method in `VastAIInstancer` or a shared utility to scan the `images/` directory and return available environments.
2. **User Choice**:
   - User picks Category -> Series -> Characters -> Config.
   - **(New)** User picks Environment (e.g., "RinAnime").
3. **Provisioning**:
   - The bot reads `images/rin_anime.json`.
   - `VastAIInstancer` receives the Docker image name and the list of commands.
   - The GPU is rented, and the `on_start` commands are executed immediately upon container launch.

## 4. Migration Steps
1. Create the `images/` directory.
2. Create a default `default.json` based on the current hardcoded values in `config.json`.
3. Update `BaseInstancer` and `InstancerConfig`.
4. Update `VastAIInstancer.provision`.
5. Update Telegram Bot menus and state handling.
6. Remove `vastai_image` and `disk_size` (if moved to image config) from `config.json`.

## 5. Detailed Implementation TODOs

### Phase 1: Data & Directory Setup
- [ ] Create `images/` directory at the project root.
- [ ] Create `images/sd_forge_default.json` with the current settings:
    - `name`: "SD Forge Default"
    - `image`: "vastai/sd-forge:neo-4b338a1-2026-03-02-cuda-12.9"
    - `on_start`: `["env | grep _ >> /etc/environment", "sleep infinity"]`
- [ ] Update `.gitignore` to ensure any temporary image configs aren't tracked (if applicable).

### Phase 2: Core Module Updates
- [ ] **`modules/base.py`**:
    - [ ] Import `field` from `dataclasses`.
    - [ ] Add `on_start: List[str] = field(default_factory=list)` to `InstancerConfig`.
- [ ] **`modules/vastai_instancer/instancer.py`**:
    - [ ] Modify `provision()`: Join `config.on_start` with `"; "` and assign to `onstart_cmd`.
    - [ ] Add a helper method `list_available_images()` to scan the `images/` directory.

### Phase 3: Telegram Bot Logic
- [ ] **State Management**: Update `_start_command` to initialize `state["selected_image"] = None`.
- [ ] **Menu Flow**:
    - [ ] Update `_handle_callback`:
        - [ ] Catch `conf_` and redirect to `_show_images_menu` instead of `_confirm_job`.
        - [ ] Add handler for `img_` prefix to save the selected image and show `_confirm_job`.
    - [ ] Implement `_show_images_menu(query)`: List all `.json` files in `images/` as buttons.
- [ ] **Orchestration**: 
    - [ ] In `_orchestrate_job`, add logic to load the JSON file from `images/{state['selected_image']}.json`.
    - [ ] Extract `image` and `on_start` from the JSON to build `InstancerConfig`.

### Phase 4: Configuration Cleanup
- [ ] **`config.json`**:
    - [ ] Remove `vastai_image`.
    - [ ] Remove `disk_size` (if it varies per image; otherwise keep as a global budget constraint).
- [ ] **Verification**:
    - [ ] Test the menu flow in Telegram.
    - [ ] Verify `onstart_cmd` is correctly formatted in VastAI logs.
