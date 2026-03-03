import os
import json
import random
import logging
import requests
import time
from typing import Dict, Any, List
from modules.base import BaseGenerator

logger = logging.getLogger(__name__)

class SDForgeGenerator(BaseGenerator):
    def __init__(self, endpoint_ip: str = None, endpoint_port: str = None):
        self.endpoint_ip = endpoint_ip
        self.endpoint_port = endpoint_port
        self.base_url = f"http://{endpoint_ip}:{endpoint_port}" if endpoint_ip and endpoint_port else None
        
        self.characters_data = self._load_json_dir("characters")
        self.configs_data = self._load_json_dir("configs")

    def _load_json_dir(self, directory: str) -> Dict[str, Any]:
        data = {}
        if not os.path.exists(directory):
            return data
        for filename in os.listdir(directory):
            if filename.endswith(".json"):
                with open(os.path.join(directory, filename), 'r') as f:
                    data[filename.replace(".json", "")] = json.load(f)
        return data

    def set_endpoint(self, ip: str, port: str):
        self.endpoint_ip = ip
        self.endpoint_port = port
        self.base_url = f"http://{ip}:{port}"

    def is_ready(self) -> bool:
        if not self.base_url:
            return False
        try:
            response = requests.get(f"{self.base_url}/sdapi/v1/options", timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def generate(self, job_payload: Dict[str, Any]) -> List[str]:
        """
        job_payload structure:
        {
            "characters": [{"name": "Asuna Yuuki", "series": "Sword Art Online"}, ...],
            "config_name": "anime-colorful",
            "job_id": 123
        }
        """
        config = self.configs_data.get(job_payload["config_name"])
        if not config:
            raise ValueError(f"Config {job_payload['config_name']} not found.")

        generated_images = []
        
        for char_info in job_payload["characters"]:
            character = char_info["name"]
            series = char_info["series"]
            
            # Carousel Consistency Logic
            num_images = random.randint(config.get("carousel_min", 2), config.get("carousel_max", 3))
            
            # Choose 1 random scene from the config
            scene = random.choice(config["carousels"]["scenes"])
            
            # Choose 1 random location and 1 random outfit for the entire carousel
            location_key = random.choice(scene["locations"])
            outfit_key = random.choice(scene["outfits"])
            
            location_prompt = config["carousels"]["assets"]["locations"].get(location_key, "").format(series=series)
            outfit_prompt = config["carousels"]["assets"]["outfits"].get(outfit_key, "")

            for i in range(num_images):
                # Randomize Pose and Emotion per image
                pose_key = random.choice(list(config["carousels"]["assets"]["poses"].keys()))
                emotion_key = random.choice(list(config["carousels"]["assets"]["emotions"].keys()))
                
                pose_prompt = config["carousels"]["assets"]["poses"][pose_key]
                emotion_prompt = config["carousels"]["assets"]["emotions"][emotion_key]
                
                # Combine prompts
                positive_prompt = config["positive_prompt_prefix"].format(character=character, series=series)
                positive_prompt += f", {location_prompt}, {outfit_prompt}, {pose_prompt}, {emotion_prompt}"
                positive_prompt += f", {config['positive_prompt_postfix']}"

                payload = {
                    "prompt": positive_prompt,
                    "negative_prompt": config["negative_prompt"],
                    "steps": config["steps"],
                    "sampler_name": config["sampler_name"],
                    "cfg_scale": config["cfg_scale"],
                    "width": config["width"],
                    "height": config["height"],
                    "batch_size": 1,
                    "n_iter": 1,
                    "seed": -1 if config["seed"]["randomize"] else config["seed"]["value"],
                    "override_settings": {
                        "sd_model_checkpoint": config["sd_model_checkpoint"]
                    }
                }

                # Handle Adetailer if present
                if config.get("adetailer"):
                    payload["alwayson_scripts"] = {
                        "ADetailer": {
                            "args": [
                                {
                                    "ad_model": ad["ad_model"],
                                    "ad_prompt": ad["ad_prompt"],
                                    "ad_denoising_strength": ad["ad_denoising_strength"]
                                } for ad in config["adetailer"] if ad["enabled"]
                            ]
                        }
                    }

                logger.info(f"Generating image {i+1}/{num_images} for {character}...")
                img_path = self._send_txt2img(payload, job_payload["job_id"], character)
                if img_path:
                    generated_images.append(img_path)

        return generated_images

    def _send_txt2img(self, payload: Dict[str, Any], job_id: int, character: str) -> str:
        try:
            response = requests.post(f"{self.base_url}/sdapi/v1/txt2img", json=payload, timeout=300)
            if response.status_code == 200:
                r = response.json()
                # Save image
                import base64
                from io import BytesIO
                from PIL import Image

                os.makedirs(f"output/job_{job_id}", exist_ok=True)
                
                for i, b64_img in enumerate(r['images']):
                    image = Image.open(BytesIO(base64.b64decode(b64_img.split(",",1)[-1])))
                    
                    filename = f"output/job_{job_id}/{character.replace(' ', '_')}_{int(time.time())}_{i}.png"
                    image.save(filename)
                    logger.info(f"Saved image to {filename}")
                    return filename
            else:
                logger.error(f"SD Forge error: {response.text}")
        except Exception as e:
            logger.error(f"Request failed: {e}")
        return None
