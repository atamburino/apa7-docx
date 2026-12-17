"""APA 7 title case for Level 1 and Level 2 headings and figure titles."""

from __future__ import annotations

import re

# Short articles, coordinating conjunctions, and prepositions stay lowercase
# unless they are the first or last word or follow a colon. Words of four or
# more letters are capitalized, which is why "with" and "from" are not listed.
_MINOR = {
    "a",
    "an",
    "the",
    "and",
    "as",
    "but",
    "for",
    "if",
    "nor",
    "or",
    "so",
    "yet",
    "at",
    "by",
    "in",
    "of",
    "off",
    "on",
    "per",
    "to",
    "up",
    "via",
    "vs",
    "vs.",
}

_TOKEN = re.compile(r"\s+|:+|[^\s:]+")
_EDGE = "\"'“”‘’()[]{}.,;:!?"


def to_title_case(text: str) -> str:
    """Return ``text`` in APA 7 title case.

    Tokens that already contain two or more capitals (``USDA``, ``ERDs``,
    ``PhD``) are left unchanged. Hyphenated compounds capitalize each major
    part and leave short minor words lowercase (``State-of-the-Art``).
    """
    stripped = text.strip()
    if not stripped:
        return stripped

    tokens = _TOKEN.findall(stripped)
    word_indexes = [
        index
        for index, token in enumerate(tokens)
        if not token.isspace() and not token.startswith(":")
    ]
    if not word_indexes:
        return stripped
    first_word = word_indexes[0]
    last_word = word_indexes[-1]

    def follows_colon(index: int) -> bool:
        for previous in range(index - 1, -1, -1):
            if tokens[previous].isspace():
                continue
            return tokens[previous].startswith(":")
        return False

    rendered: list[str] = []
    for index, token in enumerate(tokens):
        if token.isspace() or token.startswith(":"):
            rendered.append(token)
            continue
        force = index in (first_word, last_word) or follows_colon(index)
        rendered.append(_capitalize_token(token, force=force))
    return "".join(rendered)


def _capitalize_token(token: str, *, force: bool) -> str:
    pieces = token.split("-")
    cased: list[str] = []
    for piece_index, piece in enumerate(pieces):
        piece_force = force if piece_index == 0 else False
        if piece_index > 0 and _core(piece).lower() not in _MINOR:
            piece_force = True
        cased.append(_capitalize_piece(piece, force=piece_force))
    return "-".join(cased)


def _core(piece: str) -> str:
    return piece.strip(_EDGE)


def _capitalize_piece(piece: str, *, force: bool) -> str:
    if not piece:
        return piece
    core = _core(piece)
    if not core:
        return piece
    letters = [character for character in core if character.isalpha()]
    if letters and letters[0].isupper() and sum(character.isupper() for character in letters) >= 2:
        return piece
    lowered = core.lower()
    if not force and lowered in _MINOR:
        replacement = lowered
    else:
        replacement = core[0].upper() + core[1:].lower()
    return piece.replace(core, replacement, 1)
