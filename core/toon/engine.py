# core/toon/engine.py

# TOON Engine — Token Oriented Object Notation
# JSON ko compress karta hai Claude ko bhejne se pehle
# 30-60% token savings
# Sirf tabular data ke liye — nested data JSON as is

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


class ToonEngine:
    """
    Converts between JSON and TOON format for LLM token efficiency.
    
    TOON format example:
        JSON  : [{"id":1,"name":"Alice"},{"id":2,"name":"Bob"}]
        TOON  : [2]{id,name}:\n1,Alice\n2,Bob
    
    Rules:
    - Only flat/tabular list of dicts → TOON
    - Nested objects → JSON as is
    - Single object  → JSON as is
    - Empty data     → empty string
    """

    # TOON format mein yeh characters special hain
    # Inhe values mein quote karna padega
    SPECIAL_CHARS = [",", "\n", ":", "{", "}"]

    @staticmethod
    def is_tabular(data: Any) -> bool:
        """
        Check if data is suitable for TOON compression.
        
        Returns True only for non-empty list of flat dicts
        where all dicts have the same keys.
        
        Args:
            data: Any Python object
            
        Returns:
            True if tabular, False otherwise
        """
        # List hona chahiye
        if not isinstance(data, list):
            return False

        # Empty list nahi hona chahiye
        if len(data) == 0:
            return False

        # Sab items dict hone chahiye
        if not all(isinstance(item, dict) for item in data):
            return False

        # Sab items ke same keys hone chahiye
        first_keys = set(data[0].keys())
        if not all(set(item.keys()) == first_keys for item in data):
            return False

        # Koi bhi value nested nahi honi chahiye
        for item in data:
            for value in item.values():
                if isinstance(value, (dict, list)):
                    return False

        return True

    @staticmethod
    def _escape_value(value: Any) -> str:
        """
        Escape special characters in a TOON value.
        
        Values containing commas or newlines are wrapped in quotes.
        
        Args:
            value: Any scalar value
            
        Returns:
            Escaped string representation
        """
        # None → empty string
        if value is None:
            return ""

        str_value = str(value)

        # Comma ya newline hai toh quotes mein wrap karo
        if any(char in str_value for char in [",", "\n"]):
            # Andar ke quotes escape karo
            str_value = str_value.replace('"', '\\"')
            return f'"{str_value}"'

        return str_value

    @classmethod
    def compress(cls, data: Any) -> str:
        """
        Convert JSON-compatible data to TOON format.
        
        If data is not tabular, falls back to compact JSON.
        
        Args:
            data: Python object (list of dicts for TOON)
            
        Returns:
            TOON string if tabular, compact JSON otherwise
            
        Example:
            data = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
            result = "[2]{id,name}:\n1,Alice\n2,Bob"
        """
        # Validation
        if data is None:
            return ""

        # Tabular nahi hai toh JSON as is
        if not cls.is_tabular(data):
            logger.debug("[TOON] Not tabular — using compact JSON")
            return json.dumps(data, ensure_ascii=False, separators=(",", ":"))

        # ── TOON compression ────────────────────────────

        rows = len(data)
        fields = list(data[0].keys())
        fields_str = ",".join(fields)

        # Header line
        # [2]{id,name,status}:
        header = f"[{rows}]{{{fields_str}}}:"

        # Data lines
        data_lines = []
        for item in data:
            row_values = [
                cls._escape_value(item.get(field))
                for field in fields
            ]
            data_lines.append(",".join(row_values))

        toon_str = header + "\n" + "\n".join(data_lines)

        # Log savings
        original = json.dumps(data, ensure_ascii=False)
        savings = round((1 - len(toon_str) / len(original)) * 100, 1)
        logger.debug(
            f"[TOON] Compressed {rows} rows | "
            f"original: {len(original)} chars | "
            f"toon: {len(toon_str)} chars | "
            f"savings: {savings}%"
        )

        return toon_str

    @classmethod
    def decompress(cls, toon_str: str) -> Any:
        """
        Convert TOON format back to Python list of dicts.
        
        Falls back to JSON parsing if input is not TOON format.
        
        Args:
            toon_str: TOON formatted string or JSON string
            
        Returns:
            Python object (list of dicts for TOON, parsed JSON otherwise)
            
        Raises:
            ValueError: If string cannot be parsed as TOON or JSON
        """
        if not toon_str or not toon_str.strip():
            return []

        toon_str = toon_str.strip()

        # TOON format check — [ se shuru hota hai aur { hota hai
        if not (toon_str.startswith("[") and "{" in toon_str):
            # JSON hai — seedha parse karo
            try:
                return json.loads(toon_str)
            except json.JSONDecodeError as e:
                raise ValueError(f"Cannot parse as TOON or JSON: {e}")

        try:
            # Header parse karo
            # [2]{id,name,status}:
            header_end = toon_str.index(":")
            header = toon_str[:header_end]

            # Row count nikalo — [2] se
            row_count = int(header[1:header.index("]")])

            # Fields nikalo — {id,name,status} se
            fields_start = header.index("{") + 1
            fields_end = header.index("}")
            fields = header[fields_start:fields_end].split(",")

            # Data lines nikalo
            data_section = toon_str[header_end + 1:].strip()
            lines = data_section.split("\n")

            # Validation — rows count match karna chahiye
            if len(lines) != row_count:
                logger.warning(
                    f"[TOON] Row count mismatch — "
                    f"expected {row_count}, got {len(lines)}"
                )

            # Har line ko dict mein convert karo
            result = []
            for line in lines:
                if not line.strip():
                    continue

                values = cls._parse_toon_line(line)

                # Fields aur values count match karna chahiye
                if len(values) != len(fields):
                    logger.warning(
                        f"[TOON] Field count mismatch in line: {line}"
                    )
                    continue

                row_dict = dict(zip(fields, values))
                result.append(row_dict)

            logger.debug(
                f"[TOON] Decompressed {len(result)} rows"
            )
            return result

        except Exception as e:
            raise ValueError(f"TOON decompress failed: {e}")

    @staticmethod
    def _parse_toon_line(line: str) -> list[str]:
        """
        Parse a single TOON data line into list of values.
        
        Handles quoted values containing commas.
        
        Args:
            line: Single TOON data line e.g. 'C001,"ABC, Ltd",active'
            
        Returns:
            List of string values
        """
        values = []
        current = ""
        in_quotes = False

        for char in line:
            if char == '"' and not in_quotes:
                in_quotes = True
            elif char == '"' and in_quotes:
                in_quotes = False
            elif char == "," and not in_quotes:
                values.append(current)
                current = ""
            else:
                current += char

        # Last value
        values.append(current)

        return values

    @classmethod
    def smart_encode(cls, data: Any) -> str:
        """
        Intelligently choose between TOON and JSON encoding.
        
        Use this method everywhere in the system instead of
        calling compress() directly. It handles all edge cases.
        
        Args:
            data: Any Python object
            
        Returns:
            TOON string if tabular, compact JSON otherwise
        """
        if data is None:
            return ""

        if cls.is_tabular(data):
            return cls.compress(data)

        # JSON compact format — extra spaces nahi
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def smart_decode(cls, encoded: str) -> Any:
        """
        Intelligently decode TOON or JSON string.
        
        Use this method everywhere when receiving data
        that might be TOON or JSON format.
        
        Args:
            encoded: TOON or JSON string
            
        Returns:
            Decoded Python object
        """
        if not encoded or not encoded.strip():
            return None

        return cls.decompress(encoded)


# ── Module level convenience functions ─────────────────
# Directly import karke use kar sako

def compress(data: Any) -> str:
    """Compress data to TOON or compact JSON."""
    return ToonEngine.smart_encode(data)


def decompress(encoded: str) -> Any:
    """Decompress TOON or JSON string to Python object."""
    return ToonEngine.smart_decode(encoded)


def is_tabular(data: Any) -> bool:
    """Check if data is suitable for TOON compression."""
    return ToonEngine.is_tabular(data)