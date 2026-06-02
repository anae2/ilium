"""
Model Manager for Helos - Smart model routing with free-tier first priority
Based on research from:
- How to Use NVIDIA NIM Free Models in Your AI Workflows.md
- mnfstmanifest Smart Model Routing for Agents. Cut Costs up to 70% 🦚.md
"""

import os
import time
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass, field
import logging
from datetime import datetime, timezone
import threading

logger = logging.getLogger(__name__)

class TaskComplexity(Enum):
    """Task complexity levels for model routing"""
    LOW = "low"          # Simple classification, summarization, formatting
    MEDIUM = "medium"    # Data extraction, translation, first-pass drafting
    HIGH = "high"        # Planning, synthesis, complex reasoning
    CRITICAL = "critical" # High-stakes decisions, final synthesis

class ModelProvider(Enum):
    """Supported model providers"""
    NIM = "nim"          # NVIDIA NIM (free tier first)
    OLLAMA = "ollama"    # Local Ollama
    OPENROUTER = "openrouter" # OpenRouter (free models)
    ANTHROPIC = "anthropic" # Anthropic (paid fallback)
    OPENAI = "openai"    # OpenAI (paid fallback)

@dataclass
class ModelEndpoint:
    """Model endpoint configuration"""
    provider: ModelProvider
    model_id: str
    base_url: Optional[str] = None
    api_key_env: Optional[str] = None
    is_free: bool = False
    context_window: int = 4096
    cost_per_1k_tokens: float = 0.0

    # Efficacy tracking fields
    success_rate: float = 1.0          # Request success rate (0-1)
    avg_latency_ms: float = 0.0        # Average response time
    last_used: Optional[str] = None    # ISO timestamp
    total_requests: int = 0            # Total requests made
    total_tokens: int = 0              # Total tokens processed
    error_count: int = 0               # Count of errors
    health_score: float = 1.0          # Composite health score (0-1)

    # NVIDIA NIM specific
    nim_region: Optional[str] = None   # For regional fallback chains
    nim_model_version: Optional[str] = None

class ModelManager:
    """
    Smart model router that prioritizes free models and routes based on task complexity
    Implements the FREE TIERS FIRST policy: Local → NIM/OpenRouter free → Paid only if needed
    """
    
    def __init__(self):
        self.config = self._load_config()
        self.available_models = self._initialize_model_endpoints()
        self.usage_stats = {}
        
    def _load_config(self) -> Dict[str, Any]:
        """Load model configuration from environment and config files"""
        config = {
            # Free tier models (prioritized)
            "nim_free_models": [
                {
                    "provider": ModelProvider.NIM,
                    "model_id": "zhipuai/glm-4",
                    "base_url": "https://integrate.api.nvidia.com/v1",
                    "api_key_env": "NVIDIA_NIM_API_KEY",
                    "is_free": True,
                    "context_window": 8192,
                    "cost_per_1k_tokens": 0.0
                },
                {
                    "provider": ModelProvider.NIM,
                    "model_id": "google/gemma-7b",
                    "base_url": "https://integrate.api.nvidia.com/v1",
                    "api_key_env": "NVIDIA_NIM_API_KEY",
                    "is_free": True,
                    "context_window": 8192,
                    "cost_per_1k_tokens": 0.0
                }
            ],
            # Local Ollama models
            "ollama_models": [
                {
                    "provider": ModelProvider.OLLAMA,
                    "model_id": "llama3.1:8b",
                    "base_url": "http://localhost:11434",
                    "is_free": True,
                    "context_window": 8192,
                    "cost_per_1k_tokens": 0.0
                },
                {
                    "provider": ModelProvider.OLLAMA,
                    "model_id": "nemotron-3-super:120b",
                    "base_url": "http://localhost:11434",
                    "is_free": True,
                    "context_window": 32768,
                    "cost_per_1k_tokens": 0.0
                }
            ],
            # OpenRouter free models
            "openrouter_free_models": [
                {
                    "provider": ModelProvider.OPENROUTER,
                    "model_id": "nvidia/nemotron-nano-9b-v2:free",
                    "is_free": True,
                    "context_window": 8192,
                    "cost_per_1k_tokens": 0.0
                },
                {
                    "provider": ModelProvider.OPENROUTER,
                    "model_id": "z-ai/glm-5.1:free",
                    "is_free": True,
                    "context_window": 8192,
                    "cost_per_1k_tokens": 0.0
                }
            ],
            # Paid fallback models (only used when free options exhausted)
            "paid_models": [
                {
                    "provider": ModelProvider.ANTHROPIC,
                    "model_id": "claude-3-5-sonnet-20241022",
                    "is_free": False,
                    "context_window": 200000,
                    "cost_per_1k_tokens": 0.003
                },
                {
                    "provider": ModelProvider.OPENAI,
                    "model_id": "gpt-4o",
                    "is_free": False,
                    "context_window": 128000,
                    "cost_per_1k_tokens": 0.005
                }
            ]
        }
        return config
    
    def _initialize_model_endpoints(self) -> List[ModelEndpoint]:
        """Initialize all available model endpoints"""
        endpoints = []
        
        # Add NIM free models
        for model_config in self.config.get("nim_free_models", []):
            endpoints.append(ModelEndpoint(**model_config))
            
        # Add Ollama models
        for model_config in self.config.get("ollama_models", []):
            endpoints.append(ModelEndpoint(**model_config))
            
        # Add OpenRouter free models
        for model_config in self.config.get("openrouter_free_models", []):
            endpoints.append(ModelEndpoint(**model_config))
            
        # Add paid models
        for model_config in self.config.get("paid_models", []):
            endpoints.append(ModelEndpoint(**model_config))
            
        return endpoints

    def select_model_for_task(self, 
                            task_description: str,
                            complexity: TaskComplexity = TaskComplexity.MEDIUM,
                            required_context: int = 4096,
                            allow_paid: bool = False) -> ModelEndpoint:
        """Select the best model for a task based on complexity and FREE TIERS FIRST policy"""
        # Convert string complexity to enum if needed
        if isinstance(complexity, str):
            try:
                complexity = TaskComplexity(complexity.lower())
            except ValueError:
                # If invalid string, default to MEDIUM
                complexity = TaskComplexity.MEDIUM
        
        # Filter models that meet context requirements
        viable_models = [
            model for model in self.available_models 
            if model.context_window >= required_context
        ]
        
        if not viable_models:
            logger.warning(f"No models found with context window >= {required_context}")
            # Fallback to largest context model
            viable_models = [max(self.available_models, key=lambda m: m.context_window)]
        
        # If paid models are not allowed, filter to free models only
        if not allow_paid:
            free_models = [model for model in viable_models if model.is_free]
            if free_models:
                viable_models = free_models
            else:
                # No free models available - permission required for paid models
                logger.warning("No free models available that meet requirements. Explicit permission required for paid model usage.")
                raise PermissionError(
                    "No free models available for this task. Explicit permission from Helen required to use paid models."
                )
        
        # Enhanced selection algorithm considering efficacy
        def model_score(model: ModelEndpoint) -> float:
            # Primary factors: efficacy, cost, latency
            efficacy_score = model.health_score * model.success_rate
            cost_penalty = model.cost_per_1k_tokens * 0.1  # Lower cost is better
            latency_penalty = min(model.avg_latency_ms / 10000, 1.0)  # Normalize latency
            
            # Provider preference (NIM > OpenRouter > Ollama > paid)
            provider_weights = {
                ModelProvider.NIM: 1.0,
                ModelProvider.OPENROUTER: 0.8,
                ModelProvider.OLLAMA: 0.6,
                ModelProvider.ANTHROPIC: 0.3,
                ModelProvider.OPENAI: 0.3
            }
            provider_weight = provider_weights.get(model.provider, 0.5)
            
            # Context window bonus (larger is better, but diminishing returns)
            context_bonus = min(model.context_window / 32768, 1.0) * 0.2
            
            # Combined score
            return (efficacy_score * 0.4 + 
                   provider_weight * 0.3 + 
                   context_bonus * 0.2 - 
                   cost_penalty * 0.05 - 
                   latency_penalty * 0.05)
        
        # Sort by score descending
        viable_models.sort(key=model_score, reverse=True)
        
        # Log selection decision
        selected = viable_models[0]
        logger.info(f"Selected model for {complexity.value} complexity task: "
                   f"{selected.provider.value}/{selected.model_id} "
                   f"(free: {selected.is_free}, context: {selected.context_window}, "
                   f"health: {selected.health_score:.2f}, success: {selected.success_rate:.2f})")
        
        return selected

    def get_model_client_config(self, model_endpoint: ModelEndpoint) -> Dict[str, Any]:
        """
        Get configuration for initializing a model client
        
        Args:
            model_endpoint: Selected model endpoint
            
        Returns:
            Dict: Configuration for model client initialization
        """
        config = {
            "model": model_endpoint.model_id,
            "provider": model_endpoint.provider.value
        }
        
        if model_endpoint.base_url:
            config["base_url"] = model_endpoint.base_url
            
        if model_endpoint.api_key_env:
            api_key = os.getenv(model_endpoint.api_key_env)
            if api_key:
                config["api_key"] = api_key
            else:
                logger.warning(f"API key not found in environment: {model_endpoint.api_key_env}")
                
        return config

    def route_task(self, 
                  task_description: str,
                  complexity: TaskComplexity = TaskComplexity.MEDIUM,
                  required_context: int = 4096) -> Dict[str, Any]:
        """
        Route a task to the appropriate model and return client configuration
        Only uses free models unless explicit permission is granted elsewhere
        
        Args:
            task_description: Description of the task
            complexity: Task complexity level
            required_context: Minimum context window required
            
        Returns:
            Dict: Model client configuration ready for use
            
        Raises:
            PermissionError: If no free models are available and paid model usage requires explicit permission
        """
        # Convert string complexity to enum if needed
        if isinstance(complexity, str):
            try:
                complexity = TaskComplexity(complexity.lower())
            except ValueError:
                # If invalid string, default to MEDIUM
                complexity = TaskComplexity.MEDIUM
        
        # Select model based on FREE TIERS FIRST policy (paid models require explicit permission)
        selected_model = self.select_model_for_task(
            task_description, 
            complexity, 
            required_context,
            allow_paid=False  # Only allow free models by default
        )
        
        # Get client configuration
        client_config = self.get_model_client_config(selected_model)
        
        # Track usage
        model_key = f"{selected_model.provider.value}:{selected_model.model_id}"
        self.usage_stats[model_key] = self.usage_stats.get(model_key, 0) + 1
        
        return {
            "model_endpoint": selected_model,
            "client_config": client_config,
            "routing_reason": f"Selected {selected_model.provider.value} model for {complexity.value} complexity task"
        }

# Global model manager instance
model_manager = ModelManager()

def get_model_for_task(task_description: str, 
                      complexity: TaskComplexity = TaskComplexity.MEDIUM,
                      required_context: int = 4096) -> Dict[str, Any]:
    """
    Convenience function to get model configuration for a task
    
    Args:
        task_description: Description of the task
        complexity: Task complexity level
        required_context: Minimum context window required
        
    Returns:
        Dict: Model client configuration
    """
    return model_manager.route_task(task_description, complexity, required_context)

if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.INFO)
    
    # Test different task complexities
    test_tasks = [
        ("Classify this support ticket as billing or technical", TaskComplexity.LOW, 2048),
        ("Extract key entities from this medical report", TaskComplexity.MEDIUM, 4096),
        ("Plan a multi-step agent workflow for research automation", TaskComplexity.HIGH, 8192),
        ("Synthesize findings from 10 research papers into a coherent report", TaskComplexity.CRITICAL, 32768)
    ]
    
    for task_desc, complexity, context in test_tasks:
        print(f"\nTask: {task_desc}")
        result = get_model_for_task(task_desc, complexity, context)
        endpoint = result["model_endpoint"]
        config = result["client_config"]
        print(f"Selected: {endpoint.provider.value}/{endpoint.model_id}")
        print(f"Free: {endpoint.is_free}, Context: {endpoint.context_window}")
        print(f"Config: {config}")