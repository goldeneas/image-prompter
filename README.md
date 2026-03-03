# Image Prompter

**Image Prompter** is a modular Python-based tool designed for expert users to generate high-quality AI images of characters at the lowest possible cost. By dynamically renting GPUs from providers like VastAI, automating environment setup via cloud copies, and managing batch generation through Stable Diffusion Forge, it minimizes idle time and maximizes hardware efficiency.

## 🚀 Features

- **Cost-Optimized Provisioning**: Automatically searches and rents the cheapest verified GPUs based on your maximum hourly rate and data transfer limits.
- **Carousel Consistency**: Generates a series of images for each character while maintaining consistency in outfit and location, randomizing only poses and emotions.
- **Modular Architecture**: Built on SOLID principles with clear Abstract Base Classes (ABCs), allowing for easy addition of new GPU providers (Instancers), Image Generators, or User Interfaces.
- **Telegram Bot Interface**: A fully interactive bot for character selection (with pagination), configuration picking, and real-time job status updates.
- **Automated Lifecycle**: Handles the entire workflow from "Rent" to "Destroy," ensuring you never pay for an idle instance.
- **Reliability & Cleanup**: SQLite-backed job tracking and a startup fail-safe to automatically destroy any "hanging" instances from interrupted runs.

## 🛠️ Installation

1. **Clone the repository** and navigate to the project root.
2. **Setup Virtual Environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Environment Variables**:
   Copy `.env.example` to `.env` and fill in your keys:
   ```bash
   VAST_AI_API_KEY="your_vast_key"
   TELEGRAM_BOT_TOKEN="your_bot_token"
   ```

## ⚙️ Configuration

### `config.json`
Define your global budget and instance settings:
- `max_hourly_rate`: Max price in USD/hr.
- `gpu_name`: Preferred GPU model (e.g., "RTX 3090"). Leave empty for cheapest available.
- `vastai_image`: The Docker image to use for the instance.
- `cloud_connection_name`: The name of the linked cloud storage in VastAI (e.g., "gdrive").

### `characters/` & `configs/`
- Add JSON files to `characters/` to define your categories and series.
- Add JSON files to `configs/` to define scene assets (locations, outfits, poses, emotions) and generation parameters (CFG, Sampler, etc.).

## 📖 Usage

Start the Telegram interface:
```bash
.venv/bin/python main.py --interface telegram
```

1. **Start the bot**: Send `/start` to your bot.
2. **Select Characters**: Navigate through categories and series. Use the paginated menu to select an arbitrary number of characters.
3. **Choose Config**: Select the visual style and parameters.
4. **Generate**: Confirm the job. The system will rent the GPU, setup SD Forge, generate your images, send them to you, and destroy the instance.

## 🤖 AI Usage in this Project

This project was developed through a collaborative partnership between a human engineer and an AI assistant. The AI was responsible for translating high-level architectural requirements into a functional codebase. The AI acted as the primary developer under the strategic guidance of the user.
