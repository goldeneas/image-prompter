import argparse
import sys
import logging
import json
import os
from dotenv import load_dotenv
from database import DatabaseManager
from interfaces.telegram_bot import TelegramBotInterface
from modules.vastai_instancer import VastAIInstancer

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def cleanup_hanging_instances(db: DatabaseManager):
    logger.info("Checking for hanging instances...")
    hanging = db.get_hanging_instances()
    if not hanging:
        logger.info("No hanging instances found.")
        return

    instancer = VastAIInstancer()
    for inst in hanging:
        logger.warning(f"Found hanging instance {inst['external_id']} (status: {inst['status']}). Destroying...")
        if instancer.destroy(inst['external_id']):
            db.update_instance(inst['id'], "DESTROYED")
            logger.info(f"Hanging instance {inst['external_id']} destroyed.")

def main():
    parser = argparse.ArgumentParser(description="Image Prompter")
    parser.add_argument("--interface", type=str, required=True, help="Interface to use (e.g., telegram)")
    args = parser.parse_args()

    db = DatabaseManager()
    
    # Cleanup on startup
    cleanup_hanging_instances(db)

    if args.interface == "telegram":
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not token:
            logger.error("TELEGRAM_BOT_TOKEN not found in environment (.env file)")
            sys.exit(1)
            
        logger.info("Starting Telegram Interface...")
        bot = TelegramBotInterface(token, db)
        bot.start()
    else:
        logger.error(f"Unknown interface: {args.interface}")
        sys.exit(1)

if __name__ == "__main__":
    main()
