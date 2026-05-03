import hashlib
from typing import Union

def generate_video_hash(data: Union[str, bytes]) -> str:
    """
    Generates a futuristic-looking SHA-256 hash for verification.
    """
    if isinstance(data, str):
        data = data.encode()
    
    sha_hash = hashlib.sha256(data).hexdigest()
    # Format as a Web3 signature (0x...)
    return f"0x{sha_hash[:16]}...{sha_hash[-8:]}"

def get_short_id(url: str) -> str:
    """
    Generates a unique short ID for a URL.
    """
    return hashlib.md5(url.encode()).hexdigest()[:8].upper()
