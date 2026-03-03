import os
import time
import logging
from typing import Dict, Any
from vastai import VastAI
from modules.base import BaseInstancer

logger = logging.getLogger(__name__)

class VastAIInstancer(BaseInstancer):
    def __init__(self):
        api_key = os.getenv("VAST_AI_API_KEY")
        if not api_key:
            logger.warning("VAST_AI_API_KEY is not set in environment.")
        self.api = VastAI(api_key=api_key)

    def provision(self, max_hourly_rate: float, max_rate_per_tb: float, gpu_name: str, image: str = None) -> Dict[str, Any]:
        """Provisions a new instance based on pricing and GPU constraints."""

        max_rate_per_gb = max_rate_per_tb / 1000
        query = f"gpu_name={gpu_name} dph < {max_hourly_rate} inet_down_cost < {max_rate_per_gb} inet_up_cost < {max_rate_per_gb} verified=True"
        
        logger.info(f"Searching for VastAI offers with query: {query}")
        offers = self.api.search_offers(query=query, limit=5, order="dph_total")
        
        if not offers:
            raise RuntimeError("No offers found matching the specified constraints.")

        # Pick the cheapest one (first one since it's ordered by dph_total)
        best_offer = offers[0]
        offer_id = best_offer['id']
        
        logger.info(f"Found best offer {offer_id} ({gpu_name}) for ${best_offer['dph_total']}/hr. Provisioning...")
        
        # Create instance
        res = self.api.create_instance(
            id=offer_id, 
            image=image,
            disk=32.0, # Allocate some disk space
            env="-p 7860:7860", # Expose SD Forge default port
            onstart_cmd="env | grep _ >> /etc/environment; sleep infinity" # Keep the container alive
        )

        logger.info(f"Create instance response: {res}")
        
        if not res or 'success' not in str(res).lower() and not isinstance(res, dict) or (isinstance(res, dict) and not res.get('success')):
            # The API returns a dict with 'success': True, 'new_contract': <id>
             if isinstance(res, dict) and res.get('success'):
                 pass
             else:
                 # Check if it returns a string like "Started. {"success": True, ...}"
                 pass
        
        # Since API return format might vary slightly, let's fetch my instances and find the newest one
        time.sleep(5)
        instances = self.api.show_instances()
        if not instances:
            raise RuntimeError("Failed to list instances after creation.")
            
        # Assuming the newest one or the one matching the offer
        # We find the instance that is still starting/running
        instance = sorted(instances, key=lambda x: x.get('start_date', 0), reverse=True)[0]
        
        return {
            "instance_id": str(instance['id']),
            "external_id": str(instance['id']),
            "provider": "vastai",
            "ip": instance.get('public_ipaddr'),
            "port": instance.get('direct_port_start'), # Might be direct port mapping
            "ssh_port": instance.get('ssh_port'),
            "cost_per_hour": best_offer['dph_total']
        }

    def destroy(self, instance_id: str) -> bool:
        logger.info(f"Destroying VastAI instance: {instance_id}")
        try:
            self.api.destroy_instance(id=int(instance_id))
            return True
        except Exception as e:
            logger.error(f"Failed to destroy instance {instance_id}: {e}")
            return False

    def cloud_copy(self, instance_id: str, source_path: str, dest_path: str, connection: str = None) -> bool:
        logger.info(f"Starting cloud copy for instance {instance_id} from {source_path} to {dest_path} using connection {connection}")
        try:
            # Updated to match VastAI SDK signature
            res = self.api.cloud_copy(
                instance=str(instance_id),
                connection=connection,
                src=source_path,
                dst=dest_path,
                transfer='Cloud to Instance'
            )
            logger.info(f"Cloud copy response: {res}")
            return True
        except Exception as e:
            logger.error(f"Cloud copy failed: {e}")
            return False

    def get_status(self, instance_id: str) -> Dict[str, Any]:
        try:
            instances = self.api.show_instances()
            for inst in instances:
                if str(inst['id']) == str(instance_id):
                    return inst
            return {}
        except Exception as e:
            logger.error(f"Failed to get status for instance {instance_id}: {e}")
            return {}
