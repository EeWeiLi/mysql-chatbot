import json
import os
from pathlib import Path


def get_config_path():

    current_file = Path(__file__)  
    parent_dir = current_file.parent.parent  
    config_path = parent_dir / "app_config.json"
    
    return str(config_path)

class ConfigManager:
    CONFIG_FILE = "app_config.json"

    config_path=get_config_path()
    
    @staticmethod
    def save_config(config):
        """Save configuration to a JSON file"""
        with open(ConfigManager.CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=4)
    
    @staticmethod
    def load_config():
        """Load configuration from JSON file""" 
        if os.path.exists(ConfigManager.config_path):
            with open(ConfigManager.config_path, 'r') as f:
                return json.load(f)
        return None
