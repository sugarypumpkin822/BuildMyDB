"""
Model loading utilities for AI SQL generation.

This module handles loading and managing AI models for SQL generation,
including model initialization, caching, and configuration management.
"""

import os
import json
import logging
import pickle
import hashlib
from typing import Optional, Dict, Any, Union
from pathlib import Path
import threading
from datetime import datetime

logger = logging.getLogger(__name__)


class ModelLoadError(Exception):
    """Raised when model loading fails."""
    pass


class ModelLoader:
    """
    Handles loading and caching of AI models for SQL generation.
    
    Supports various model formats and provides thread-safe model management.
    """
    
    def __init__(self, model_dir: str = "ai_models", cache_size: int = 2):
        """
        Initialize ModelLoader.
        
        Args:
            model_dir: Directory containing model files
            cache_size: Maximum number of models to keep in memory
        """
        self.model_dir = Path(model_dir)
        self.cache_size = cache_size
        self.model_cache = {}
        self.model_metadata = {}
        self.lock = threading.RLock()
        
        # Ensure model directory exists
        self.model_dir.mkdir(exist_ok=True)
        
    def get_model_path(self, model_name: str) -> Path:
        """Get the full path to a model file."""
        return self.model_dir / model_name
    
    def get_config_path(self, model_name: str) -> Path:
        """Get the path to model configuration file."""
        base_name = Path(model_name).stem
        return self.model_dir / f"{base_name}_config.json"
    
    def load_model_config(self, model_name: str) -> Dict[str, Any]:
        """
        Load model configuration from JSON file.
        
        Args:
            model_name: Name of the model file
            
        Returns:
            Dictionary containing model configuration
        """
        config_path = self.get_config_path(model_name)
        
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Failed to load config for {model_name}: {e}")
        
        # Return default config if no file exists
        return {
            "model_type": "binary",
            "version": "1.0",
            "description": "SQL generation model",
            "max_tokens": 512,
            "temperature": 0.1,
            "created_at": datetime.now().isoformat()
        }
    
    def save_model_config(self, model_name: str, config: Dict[str, Any]) -> None:
        """Save model configuration to JSON file."""
        config_path = self.get_config_path(model_name)
        
        try:
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)
        except IOError as e:
            logger.error(f"Failed to save config for {model_name}: {e}")
    
    def get_model_hash(self, model_path: Path) -> str:
        """Calculate hash of model file for cache invalidation."""
        try:
            with open(model_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except IOError:
            return ""
    
    def load_binary_model(self, model_path: Path) -> Any:
        """
        Load a binary model file (pickle, custom binary format).
        
        Args:
            model_path: Path to the model file
            
        Returns:
            Loaded model object
        """
        try:
            # Try loading as pickle first
            with open(model_path, 'rb') as f:
                return pickle.load(f)
        except (pickle.UnpicklingError, EOFError):
            # If pickle fails, try loading as raw binary
            logger.info(f"Loading {model_path} as raw binary data")
            with open(model_path, 'rb') as f:
                return f.read()
    
    def load_model(self, model_name: str, force_reload: bool = False) -> tuple[Any, Dict[str, Any]]:
        """
        Load an AI model with caching support.
        
        Args:
            model_name: Name of the model file
            force_reload: Whether to force reload even if cached
            
        Returns:
            Tuple of (model_object, config_dict)
            
        Raises:
            ModelLoadError: If model loading fails
        """
        with self.lock:
            model_path = self.get_model_path(model_name)
            
            if not model_path.exists():
                raise ModelLoadError(f"Model file not found: {model_path}")
            
            # Check cache first
            model_hash = self.get_model_hash(model_path)
            cache_key = f"{model_name}:{model_hash}"
            
            if not force_reload and cache_key in self.model_cache:
                logger.info(f"Loading {model_name} from cache")
                return self.model_cache[cache_key], self.model_metadata[cache_key]
            
            # Load model configuration
            config = self.load_model_config(model_name)
            
            try:
                logger.info(f"Loading model from {model_path}")
                
                # Determine model type and load accordingly
                model_type = config.get("model_type", "binary")
                
                if model_type == "binary" or model_path.suffix == ".bin":
                    model = self.load_binary_model(model_path)
                else:
                    # Add support for other model types here
                    raise ModelLoadError(f"Unsupported model type: {model_type}")
                
                # Cache management - remove oldest if cache is full
                if len(self.model_cache) >= self.cache_size:
                    oldest_key = next(iter(self.model_cache))
                    del self.model_cache[oldest_key]
                    del self.model_metadata[oldest_key]
                
                # Cache the loaded model
                self.model_cache[cache_key] = model
                self.model_metadata[cache_key] = config
                
                logger.info(f"Successfully loaded model {model_name}")
                return model, config
                
            except Exception as e:
                logger.error(f"Failed to load model {model_name}: {e}")
                raise ModelLoadError(f"Failed to load model {model_name}: {str(e)}")
    
    def unload_model(self, model_name: str) -> bool:
        """
        Unload a model from cache.
        
        Args:
            model_name: Name of the model to unload
            
        Returns:
            True if model was unloaded, False if not found in cache
        """
        with self.lock:
            # Find and remove model from cache
            keys_to_remove = [k for k in self.model_cache.keys() if k.startswith(f"{model_name}:")]
            
            for key in keys_to_remove:
                del self.model_cache[key]
                del self.model_metadata[key]
                logger.info(f"Unloaded model {model_name}")
                return True
            
            return False
    
    def list_available_models(self) -> list[str]:
        """List all available model files in the model directory."""
        model_files = []
        for file_path in self.model_dir.glob("*.bin"):
            model_files.append(file_path.name)
        return sorted(model_files)
    
    def get_loaded_models(self) -> list[str]:
        """Get list of currently loaded model names."""
        return [key.split(':')[0] for key in self.model_cache.keys()]
    
    def clear_cache(self) -> None:
        """Clear all models from cache."""
        with self.lock:
            self.model_cache.clear()
            self.model_metadata.clear()
            logger.info("Cleared model cache")


# Global model loader instance
_model_loader = None
_loader_lock = threading.Lock()


def get_model_loader() -> ModelLoader:
    """Get or create global ModelLoader instance."""
    global _model_loader
    
    if _model_loader is None:
        with _loader_lock:
            if _model_loader is None:
                _model_loader = ModelLoader()
    
    return _model_loader


def load_ai_model(model_name: str = "sqlgen.bin", force_reload: bool = False) -> tuple[Any, Dict[str, Any]]:
    """
    Convenience function to load an AI model.
    
    Args:
        model_name: Name of the model file to load
        force_reload: Whether to force reload even if cached
        
    Returns:
        Tuple of (model_object, config_dict)
    """
    loader = get_model_loader()
    return loader.load_model(model_name, force_reload)


def get_model_info(model_name: str = "sqlgen.bin") -> Dict[str, Any]:
    """
    Get information about a model without loading it.
    
    Args:
        model_name: Name of the model file
        
    Returns:
        Dictionary containing model information
    """
    loader = get_model_loader()
    model_path = loader.get_model_path(model_name)
    
    info = {
        "name": model_name,
        "exists": model_path.exists(),
        "path": str(model_path),
        "loaded": model_name in loader.get_loaded_models()
    }
    
    if model_path.exists():
        stat = model_path.stat()
        info.update({
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
        })
        
        # Load configuration if available
        config = loader.load_model_config(model_name)
        info["config"] = config
    
    return info


def validate_model_file(model_path: Union[str, Path]) -> bool:
    """
    Validate that a model file exists and is readable.
    
    Args:
        model_path: Path to the model file
        
    Returns:
        True if model file is valid, False otherwise
    """
    try:
        path = Path(model_path)
        if not path.exists():
            return False
        
        if not path.is_file():
            return False
        
        # Try to open and read first few bytes
        with open(path, 'rb') as f:
            f.read(10)
        
        return True
        
    except Exception as e:
        logger.error(f"Model validation failed for {model_path}: {e}")
        return False


def create_model_config(
    model_name: str,
    model_type: str = "binary",
    description: str = "SQL generation model",
    max_tokens: int = 512,
    temperature: float = 0.1,
    **kwargs
) -> Dict[str, Any]:
    """
    Create a model configuration dictionary.
    
    Args:
        model_name: Name of the model
        model_type: Type of model (binary, pytorch, etc.)
        description: Model description
        max_tokens: Maximum tokens for generation
        temperature: Sampling temperature
        **kwargs: Additional configuration parameters
        
    Returns:
        Configuration dictionary
    """
    config = {
        "name": model_name,
        "model_type": model_type,
        "description": description,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "version": "1.0",
        "created_at": datetime.now().isoformat(),
        **kwargs
    }
    
    return config
