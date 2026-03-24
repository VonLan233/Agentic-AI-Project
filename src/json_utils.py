"""Robust JSON extraction from LLM responses."""

import json
import math
import re
import logging

logger = logging.getLogger(__name__)


def _quote_key(match: re.Match) -> str:
    """Quote an unquoted JSON key."""
    return f' "{match.group(1)}":'


def _repair_truncated_json(text: str) -> dict | None:
    """Attempt to repair JSON truncated by context-window overflow.

    Finds the outermost `{`, then walks the string tracking bracket depth.
    If brackets are unbalanced (truncation), it trims back to the last complete
    array element or object value and closes all open brackets.
    """
    start = text.find("{")
    if start == -1:
        return None

    candidate = text[start:]

    # Count open/close brackets
    open_braces = candidate.count("{") - candidate.count("}")
    open_brackets = candidate.count("[") - candidate.count("]")

    if open_braces == 0 and open_brackets == 0:
        return None  # balanced — not a truncation issue

    logger.debug("Truncation detected: %d unclosed {, %d unclosed [", open_braces, open_brackets)

    # Trim back to the last complete element
    trimmed = candidate

    # Repeatedly trim the trailing incomplete element
    for _ in range(open_braces + open_brackets + 5):
        trimmed = trimmed.rstrip()
        # Remove trailing comma
        if trimmed.endswith(","):
            trimmed = trimmed[:-1].rstrip()
            continue
        # If the last char is a complete closer already, stop trimming
        if trimmed.endswith("}") or trimmed.endswith("]"):
            break
        # Otherwise, cut back to the last `}` or `]`
        last_close_brace = trimmed.rfind("}")
        last_close_bracket = trimmed.rfind("]")
        cut_pos = max(last_close_brace, last_close_bracket)
        if cut_pos > 0:
            trimmed = trimmed[: cut_pos + 1]
        else:
            # No closing bracket found — truncation inside a string value.
            # Try to salvage by cutting back to the last complete key-value pair.
            trimmed = _repair_string_truncation(candidate, open_braces, open_brackets)
            if trimmed is None:
                return None
            break

    # Now close any remaining open brackets
    remaining_braces = trimmed.count("{") - trimmed.count("}")
    remaining_brackets = trimmed.count("[") - trimmed.count("]")

    # Close inner brackets first, then braces
    trimmed += "]" * remaining_brackets + "}" * remaining_braces

    try:
        return json.loads(trimmed)
    except json.JSONDecodeError:
        logger.debug("Truncation repair failed after closing brackets")
        return None


def _repair_string_truncation(candidate: str, open_braces: int, open_brackets: int) -> str | None:
    """Handle truncation that occurred inside a string value.

    Tries to cut back to the last complete key-value pair boundary and
    close any open quotes/brackets.
    """
    # Strategy 1: cut back to last comma (end of a complete key-value pair)
    last_comma = candidate.rfind(",")
    if last_comma > 0:
        trimmed = candidate[:last_comma]
    else:
        # Strategy 2: cut back to before the current key's colon
        last_colon = candidate.rfind(":")
        if last_colon > 0:
            # Find the opening quote of this key
            key_quote = candidate.rfind('"', 0, last_colon)
            if key_quote > 0:
                trimmed = candidate[:key_quote].rstrip().rstrip(",").rstrip()
            else:
                return None
        else:
            return None

    # Close any open quotes
    if trimmed.count('"') % 2 == 1:
        trimmed += '"'

    # Close remaining brackets
    remaining_braces = trimmed.count("{") - trimmed.count("}")
    remaining_brackets = trimmed.count("[") - trimmed.count("]")
    trimmed += "]" * remaining_brackets + "}" * remaining_braces

    try:
        json.loads(trimmed)
        return trimmed
    except json.JSONDecodeError:
        logger.debug("String truncation repair failed")
        return None


def _fix_interior_quotes(json_str: str) -> str:
    """Fix unescaped double quotes inside JSON string values.

    Uses a state machine to detect quotes that appear inside a string value
    (i.e. not followed by JSON structural characters like :,}]) and escapes them.
    """
    result = []
    i = 0
    in_string = False
    n = len(json_str)
    while i < n:
        ch = json_str[i]
        if ch == '\\' and in_string and i + 1 < n:
            result.append(ch)
            result.append(json_str[i + 1])
            i += 2
            continue
        if ch == '"':
            if not in_string:
                in_string = True
                result.append(ch)
            else:
                # Look ahead past whitespace for JSON structure chars
                j = i + 1
                while j < n and json_str[j] in ' \t\r\n':
                    j += 1
                if j >= n or json_str[j] in ':,}]':
                    # End of string
                    in_string = False
                    result.append(ch)
                else:
                    # Interior quote → escape
                    result.append('\\"')
        else:
            result.append(ch)
        i += 1
    return ''.join(result)


def extract_json(text: str) -> dict:
    """Extract a JSON object from LLM response text."""
    content = text.strip()

    # Strategy 1: direct parse
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        logger.debug("Strategy 1 failed: %s (pos %s)", e.msg, e.pos)

    # Strategy 2: strip markdown code blocks
    if "```" in content:
        # Try all code blocks, not just the first
        for match in re.finditer(r"```(?:json)?\s*\n(.*?)\n```", content, re.DOTALL):
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError as e:
                logger.debug("Strategy 2 failed: %s (pos %s)", e.msg, e.pos)
                continue

    # Strategy 3: find JSON substring between first { and last }
    first_brace = content.find("{")
    last_brace = content.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        substr = content[first_brace : last_brace + 1]
        try:
            return json.loads(substr)
        except json.JSONDecodeError as e:
            logger.debug("Strategy 3 failed: %s (pos %s, around: %r)", e.msg, e.pos,
                        substr[max(0,e.pos-30):e.pos+30] if e.pos else "")

        # Strategy 4: fix unquoted keys (common LLM mistake in long outputs)
        # Only quote keys that aren't already quoted: matches `  key:` but not `"key":`
        fixed = re.sub(r'(?<=[{\[,\n])\s*([a-zA-Z_]\w*)\s*:', _quote_key, substr)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError as e:
            logger.debug("Strategy 4 (fix unquoted keys) failed: %s (pos %s)", e.msg, e.pos)

    # Strategy 5: aggressive cleanup (trailing commas, comments, control chars)
    if first_brace != -1 and last_brace > first_brace:
        cleaned = content[first_brace : last_brace + 1]
        # Remove single-line comments
        cleaned = re.sub(r'//[^\n]*', '', cleaned)
        # Remove trailing commas before ] or }
        cleaned = re.sub(r',\s*([\]}])', r'\1', cleaned)
        # Remove control characters (except newline/tab)
        cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', cleaned)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.debug("Strategy 5 (cleanup) failed: %s (pos %s)", e.msg, e.pos)

    # Strategy 6: fix unescaped interior quotes (e.g. Chinese text with embedded ")
    if first_brace != -1 and last_brace > first_brace:
        fixed_quotes = _fix_interior_quotes(content[first_brace : last_brace + 1])
        try:
            return json.loads(fixed_quotes)
        except json.JSONDecodeError as e:
            logger.debug("Strategy 6 (interior quotes) failed: %s", e.msg)

    # Strategy 7: repair truncated JSON (incomplete output from context-window overflow)
    repaired = _repair_truncated_json(content)
    if repaired is not None:
        logger.warning("Strategy 6 succeeded: repaired truncated JSON")
        return repaired

    # Log full content for debugging
    logger.error("JSON extraction failed. Full content (%d chars): %s", len(content), content[:2000])
    raise ValueError(f"Could not extract valid JSON from LLM response: {content[:200]}...")


def get_thinking(response) -> str:
    """Extract thinking chain from an LLM response, if present."""
    return response.additional_kwargs.get("thinking", "")


async def invoke_json(llm, messages, max_retries=2):
    """Invoke LLM and extract JSON with automatic retry on parse failure.

    Returns (parsed_dict, thinking_str) tuple.
    """
    last_error = None
    all_thinking = []

    for attempt in range(max_retries + 1):
        response = await llm.ainvoke(messages)
        thinking = get_thinking(response)
        if thinking:
            all_thinking.append(thinking)

        try:
            result = extract_json(response.content)
            return result, "\n---\n".join(all_thinking)
        except ValueError as e:
            last_error = e
            logger.warning("JSON parse failed (attempt %d/%d): %s",
                           attempt + 1, max_retries + 1, str(e)[:100])

    raise last_error  # type: ignore[misc]


async def invoke_json_batched(
    llm,
    system_prompt: str,
    items: list[dict],
    batch_size: int,
    result_key: str,
    format_fn=None,
) -> tuple[list, str]:
    """Invoke LLM in batches to avoid context-window overflow.

    Args:
        llm: LangChain LLM instance.
        system_prompt: System prompt for the LLM.
        items: List of items to process.
        batch_size: Max items per batch.
        result_key: Key in the LLM JSON response that contains the result list.
        format_fn: Optional function to format items into the human message string.
                   Defaults to json.dumps(batch, indent=2).

    Returns:
        (merged_results, combined_thinking) tuple.
    """
    from langchain_core.messages import SystemMessage, HumanMessage

    if not items:
        return [], ""

    total_batches = math.ceil(len(items) / batch_size)
    all_results = []
    all_thinking = []

    for batch_idx in range(total_batches):
        start = batch_idx * batch_size
        end = start + batch_size
        batch = items[start:end]

        logger.info("Processing batch %d/%d (%d items)", batch_idx + 1, total_batches, len(batch))

        if format_fn:
            human_content = format_fn(batch, batch_idx)
        else:
            human_content = json.dumps(batch, indent=2)

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_content),
        ]
        result, thinking = await invoke_json(llm, messages)

        batch_items = result.get(result_key, [])
        all_results.extend(batch_items)
        if thinking:
            all_thinking.append(thinking)

    combined_thinking = "\n---\n".join(all_thinking)
    return all_results, combined_thinking
