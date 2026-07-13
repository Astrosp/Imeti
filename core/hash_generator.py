"""
Hash Generator — Generate cryptographic hashes for image files.
Useful for forensic chain-of-custody and verifying image integrity.
Supports SHA-256, SHA-1, and MD5 algorithms.
"""

import hashlib
from dataclasses import dataclass
from typing import Optional


@dataclass
class HashResult:
    """Holds hash results for a file."""
    file_path: str
    sha256: str
    sha1: str
    md5: str
    file_size: int


class HashGenerator:
    """Generate cryptographic hashes for files."""

    ALGORITHMS = {
        'sha256': hashlib.sha256,
        'sha1': hashlib.sha1,
        'md5': hashlib.md5,
    }

    CHUNK_SIZE = 8192  # Read in 8KB chunks for memory efficiency

    @staticmethod
    def compute(file_path: str, algorithm: str = 'sha256') -> str:
        """
        Compute a single hash of a file.

        Args:
            file_path: Path to the file.
            algorithm: Hash algorithm ('sha256', 'sha1', 'md5').

        Returns:
            Hex digest string.
        """
        if algorithm not in HashGenerator.ALGORITHMS:
            raise ValueError(
                f"Unsupported algorithm: '{algorithm}'. "
                f"Supported: {', '.join(HashGenerator.ALGORITHMS.keys())}"
            )

        hasher = HashGenerator.ALGORITHMS[algorithm]()

        with open(file_path, 'rb') as f:
            while chunk := f.read(HashGenerator.CHUNK_SIZE):
                hasher.update(chunk)

        return hasher.hexdigest()

    @staticmethod
    def compute_all(file_path: str) -> HashResult:
        """
        Compute all supported hashes for a file in a single pass.

        Args:
            file_path: Path to the file.

        Returns:
            HashResult with SHA-256, SHA-1, and MD5 hashes.
        """
        hashers = {
            'sha256': hashlib.sha256(),
            'sha1': hashlib.sha1(),
            'md5': hashlib.md5(),
        }

        file_size = 0
        with open(file_path, 'rb') as f:
            while chunk := f.read(HashGenerator.CHUNK_SIZE):
                file_size += len(chunk)
                for hasher in hashers.values():
                    hasher.update(chunk)

        return HashResult(
            file_path=file_path,
            sha256=hashers['sha256'].hexdigest(),
            sha1=hashers['sha1'].hexdigest(),
            md5=hashers['md5'].hexdigest(),
            file_size=file_size,
        )

    @staticmethod
    def compute_from_bytes(data: bytes, algorithm: str = 'sha256') -> str:
        """
        Compute hash from raw bytes (e.g., for in-memory image data).

        Args:
            data: Raw bytes to hash.
            algorithm: Hash algorithm.

        Returns:
            Hex digest string.
        """
        if algorithm not in HashGenerator.ALGORITHMS:
            raise ValueError(f"Unsupported algorithm: '{algorithm}'")

        hasher = HashGenerator.ALGORITHMS[algorithm]()
        hasher.update(data)
        return hasher.hexdigest()

    @staticmethod
    def verify(file_path: str, expected_hash: str, algorithm: str = 'sha256') -> bool:
        """
        Verify a file's hash against an expected value.

        Args:
            file_path: Path to the file.
            expected_hash: Expected hex digest.
            algorithm: Hash algorithm used.

        Returns:
            True if the hash matches.
        """
        actual = HashGenerator.compute(file_path, algorithm)
        return actual.lower() == expected_hash.lower()

    @staticmethod
    def format_report(result: HashResult) -> str:
        """
        Format a hash result as a human-readable report.

        Args:
            result: HashResult to format.

        Returns:
            Formatted string report.
        """
        return (
            f"File: {result.file_path}\n"
            f"Size: {result.file_size:,} bytes\n"
            f"SHA-256: {result.sha256}\n"
            f"SHA-1:   {result.sha1}\n"
            f"MD5:     {result.md5}"
        )
