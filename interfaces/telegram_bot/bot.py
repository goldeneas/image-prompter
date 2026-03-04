import os
import json
import logging
import asyncio
from typing import Dict, Any, List
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from interfaces.base import BaseInterface
from database import DatabaseManager
from modules.vastai_instancer import VastAIInstancer
from modules.sdforge_generator import SDForgeGenerator
from modules.base import InstancerConfig

logger = logging.getLogger(__name__)

class TelegramBotInterface(BaseInterface):
    def __init__(self, token: str, db: DatabaseManager):
        self.token = token
        self.db = db
        self.instancer = VastAIInstancer()
        self.generator = SDForgeGenerator()
        # user_id -> selection_state
        self.user_states = {}

    def start(self):
        application = ApplicationBuilder().token(self.token).build()
        
        application.add_handler(CommandHandler("start", self._start_command))
        application.add_handler(CallbackQueryHandler(self._handle_callback))
        
        logger.info("Telegram Bot started.")
        
        # In Python 3.12+, get_event_loop() can fail if no loop is running.
        # run_polling expects a loop to be available in the main thread.
        try:
            asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        application.run_polling(close_loop=False)

    async def _start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        self.user_states[user_id] = {
            "category": None,
            "characters": [],
            "config": None,
            "image": None,
            "current_page": 0
        }
        await self._show_categories(update.message, is_new_message=True)

    async def _show_categories(self, target, is_new_message=False):
        categories = list(self.generator.characters_data.keys())
        keyboard = [[InlineKeyboardButton(cat, callback_data=f"cat_{cat}")] for cat in categories]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "Welcome! Please select a character category:"
        if is_new_message:
            await target.reply_text(text, reply_markup=reply_markup)
        else:
            await target.edit_message_text(text, reply_markup=reply_markup)

    async def _handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        user_id = update.effective_user.id
        data = query.data

        if user_id not in self.user_states:
             self.user_states[user_id] = {"category": None, "characters": [], "config": None, "image": None}

        state = self.user_states[user_id]

        if data == "back_cats":
            await self._show_categories(query)

        elif data.startswith("cat_"):
            category = data[4:]
            state["category"] = category
            await self._show_series(query, category)

        
        elif data.startswith("series_"):
            series = data[7:]
            state["current_page"] = 0
            await self._show_characters(query, state["category"], series)

        elif data.startswith("char_"):
            # Format: char_SeriesName|CharacterName
            char_full = data[5:]
            series, name = char_full.split("|", 1)
            char_obj = {"name": name, "series": series}
            
            if char_obj in state["characters"]:
                state["characters"].remove(char_obj)
            else:
                state["characters"].append(char_obj)
            
            # Refresh character selection
            await self._show_characters(query, state["category"], series)

        elif data.startswith("page_"):
            # Format: page_SeriesName|PageNum
            page_data = data[5:]
            series, page_num = page_data.split("|", 1)
            state["current_page"] = int(page_num)
            await self._show_characters(query, state["category"], series)

        elif data == "done_chars":
            if not state["characters"]:
                await query.edit_message_text("Please select at least one character.")
                return
            await self._show_configs(query)

        elif data.startswith("conf_"):
            state["config"] = data[5:]
            await self._show_images(query)

        elif data.startswith("img_"):
            state["image"] = data[4:]
            await self._confirm_job(query, state)

        elif data == "start_job":
            await query.edit_message_text("🚀 Job queued! Provisioning GPU and starting generation. This might take some time...")
            # Run the orchestration in background
            asyncio.create_task(self._orchestrate_job(user_id, state.copy()))
            # Clear state for next run
            del self.user_states[user_id]

    async def _show_series(self, query, category):
        series_list = list(self.generator.characters_data[category].keys())
        keyboard = [[InlineKeyboardButton(s, callback_data=f"series_{s}")] for s in series_list]
        keyboard.append([InlineKeyboardButton("🔙 Back to Categories", callback_data="back_cats")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"Category: {category}. Select a series:", reply_markup=reply_markup)

    async def _show_characters(self, query, category, series):
        all_chars = self.generator.characters_data[category][series]
        user_id = query.from_user.id
        state = self.user_states[user_id]
        selected_names = [c["name"] for c in state["characters"] if c["series"] == series]
        
        page = state.get("current_page", 0)
        per_page = 10
        start = page * per_page
        end = start + per_page
        page_chars = all_chars[start:end]
        
        keyboard = []
        for char in page_chars:
            prefix = "✅ " if char in selected_names else ""
            keyboard.append([InlineKeyboardButton(f"{prefix}{char}", callback_data=f"char_{series}|{char}")])
        
        # Pagination Buttons
        nav_row = []
        if page > 0:
            nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"page_{series}|{page-1}"))
        if end < len(all_chars):
            nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"page_{series}|{page+1}"))
        
        if nav_row:
            keyboard.append(nav_row)

        keyboard.append([InlineKeyboardButton("✨ DONE Selecting", callback_data="done_chars")])
        keyboard.append([InlineKeyboardButton("🔙 Back to Series", callback_data=f"cat_{category}")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = f"Series: {series} (Page {page+1})\nSelect characters (arbitrary amount):"
        await query.edit_message_text(text, reply_markup=reply_markup)

    async def _show_configs(self, query):
        configs = list(self.generator.configs_data.keys())
        keyboard = [[InlineKeyboardButton(c, callback_data=f"conf_{c}")] for c in configs]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Select an image generation config:", reply_markup=reply_markup)

    async def _show_images(self, query):
        image_files = [f for f in os.listdir("images") if f.endswith(".json")]
        keyboard = []
        for f in image_files:
            img_id = f[:-5] # remove .json
            # Load name from json if possible
            with open(os.path.join("images", f), "r") as jf:
                img_data = json.load(jf)
                img_name = img_data.get("name", img_id)
            keyboard.append([InlineKeyboardButton(img_name, callback_data=f"img_{img_id}")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Select an environment (Docker Image):", reply_markup=reply_markup)

    async def _confirm_job(self, query, state):
        summary = f"Characters: {', '.join([c['name'] for c in state['characters']])}\nConfig: {state['config']}\nEnvironment: {state['image']}"
        keyboard = [
            [InlineKeyboardButton("✅ Start Generation", callback_data="start_job")],
            [InlineKeyboardButton("❌ Cancel", callback_data="back_cats")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"Confirm Job:\n\n{summary}", reply_markup=reply_markup)

    async def _orchestrate_job(self, user_id, state):
        job_id = self.db.create_job("telegram", state)
        
        try:
            with open("config.json", "r") as f:
                app_config = json.load(f)
            
            # Load image config
            image_config_path = os.path.join("images", f"{state['image']}.json")
            with open(image_config_path, "r") as f:
                image_data = json.load(f)

            # 1. Provision
            inst_config = InstancerConfig(
                max_hourly_rate=app_config["max_hourly_rate"],
                max_rate_per_tb=app_config["max_rate_per_tb"],
                gpu_name=app_config.get("gpu_name"),
                image=image_data["image"],
                on_start=image_data.get("on_start", []),
                disk_size=app_config.get("disk_size", 30.0)
            )
            instance_info = self.instancer.provision(inst_config)

            
            db_inst_id = self.db.add_instance(
                instance_info["external_id"], 
                instance_info["provider"], 
                instance_info["cost_per_hour"]
            )
            self.db.update_job(job_id, "PROVISIONING", db_inst_id)
            
            # 2. Wait for instance and Copy
            # In a real scenario, we'd wait for IP to be ready
            # For simplicity, we assume IP is already there or we poll
            while True:
                status = self.instancer.get_status(instance_info["instance_id"])
                if status.get("actual_status") == "running" and status.get("public_ipaddr"):
                    instance_info["ip"] = status["public_ipaddr"]
                    # VastAI maps ports. 7860 should be mapped to one of the direct ports
                    # Finding the port mapping can be tricky, let's assume we use direct_port_start
                    # or it's simply exposed.
                    break
                await asyncio.sleep(10)

            self.db.update_instance(db_inst_id, "RUNNING", instance_info["ip"])
            
            # 3. Wait for SD Forge to be ready
            self.generator.set_endpoint(instance_info["ip"], app_config["sd_forge_port"])
            retry_count = 0
            while not self.generator.is_ready() and retry_count < 30:
                await asyncio.sleep(20)
                retry_count += 1
                
            if not self.generator.is_ready():
                 raise RuntimeError("SD Forge failed to start in time.")

            # 5. Generate
            self.db.update_job(job_id, "GENERATING")
            payload = {
                "characters": state["characters"],
                "config_name": state["config"],
                "job_id": job_id
            }
            image_paths = self.generator.generate(payload)
            
            # 6. Notify and Cleanup
            if image_paths:
                self.db.update_job(job_id, "COMPLETED")
                # Send images in chunks of 10 (Telegram limit)
                for i in range(0, len(image_paths), 10):
                    await self.send_notification(user_id, "Here are your generated images!", image_paths[i:i+10])
            else:
                self.db.update_job(job_id, "FAILED")
                await self.send_notification(user_id, "Generation failed. Please check logs.")
                
        except Exception as e:
            logger.error(f"Error in job {job_id}: {e}")
            self.db.update_job(job_id, "FAILED")
            await self.send_notification(user_id, f"An error occurred: {str(e)}")
        finally:
            # Always destroy to save money!
            if 'instance_info' in locals():
                self.instancer.destroy(instance_info["instance_id"])
                self.db.update_instance(db_inst_id, "DESTROYED")

    async def send_notification(self, user_id, message, files=None):
        from telegram import Bot
        bot = Bot(self.token)
        async with bot:
            await bot.send_message(chat_id=user_id, text=message)
            if files:
                from telegram import InputMediaPhoto
                media = []
                opened_files = []
                try:
                    for f in files:
                        file_obj = open(f, 'rb')
                        opened_files.append(file_obj)
                        media.append(InputMediaPhoto(file_obj))
                    await bot.send_media_group(chat_id=user_id, media=media)
                finally:
                    for f in opened_files:
                        f.close()

    def handle_user_input(self, user_id: Any, input_data: Any):
        pass
