"""Base adapter abstract class for model evaluation.

Defines the common interface for querying multimodal and text-only models
with unified input/output contracts.
"""

from abc import ABC, abstractmethod
from pathlib import Path

from PIL import Image

from sanket.config import resolve_data_path
from sanket.schema import RawResponse, Task


def resolve_task_image_path(image_path: str | Path) -> Path:
    """Resolve a synthetic or real task image path cleanly across OS path separators."""
    return resolve_data_path(
        image_path,
        extra_bases=(
            Path("data/real_photos"),
            Path("data/full_dataset"),
            Path("data/sample_tasks"),
            Path("data/smoke_test"),
        ),
        subdir="images",
    )


def detect_image_mime_type(path: Path) -> str:
    """Detect image MIME type from file header or suffix."""
    suffix = path.suffix.lower()
    suffix_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    try:
        with Image.open(path) as img:
            fmt = (img.format or "").upper()
            if fmt == "JPEG":
                return "image/jpeg"
            if fmt == "PNG":
                return "image/png"
            if fmt == "WEBP":
                return "image/webp"
    except OSError:
        pass
    return suffix_map.get(suffix, "image/png")


class BaseAdapter(ABC):
    """Abstract base class for all model evaluation adapters."""

    def __init__(self, model_id: str, rpm: float = 10, name: str = "") -> None:
        """Initialize adapter configuration.

        Args:
            model_id: Specific model provider identifier.
            rpm: Requests per minute throttle limit.
            name: Human-friendly adapter name.
        """
        self.model_id = model_id
        self.rpm = rpm
        self.name = name or model_id

    @abstractmethod
    def answer(self, task: Task, mode: str = "image", prompt_version: str = "v1") -> RawResponse:
        """Query model with task prompt and return raw response.

        Args:
            task: Benchmark task instance.
            mode: Evaluation mode ('image' or 'text').
            prompt_version: Prompt version string ('v1').

        Returns:
            RawResponse containing text, latency_s, and metadata.
        """
        raise NotImplementedError("Subclasses must implement answer().")


__all__ = ["BaseAdapter"]
