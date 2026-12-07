"""Run from the SDK root after applying the image-format compatibility patch."""
import io
import os
from unittest.mock import patch

from PIL import Image
from work_agent_sdk.browser.driver.images import image_format, png_size, screenshot_options

with patch.dict(os.environ, {"WORK_AGENT_BROWSER_IMAGE_FORMAT": "jpeg"}):
    assert screenshot_options(75) == {"type": "jpeg", "quality": 75}
with patch.dict(os.environ, {"WORK_AGENT_BROWSER_IMAGE_FORMAT": "png"}):
    assert screenshot_options(75) == {"type": "png"}
    image = io.BytesIO()
    Image.new("RGB", (780, 437), "white").save(image, format="PNG")
    assert png_size(image.getvalue()) == (780, 437)
with patch.dict(os.environ, {"WORK_AGENT_BROWSER_IMAGE_FORMAT": "invalid"}):
    try:
        image_format()
    except ValueError:
        pass
    else:
        raise AssertionError("Unsupported image format was silently accepted")
print("image_format_options_and_png_dimensions", True)
