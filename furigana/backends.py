#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import logging
from abc import ABC, abstractmethod
from collections import namedtuple
from typing import Dict, List, Literal, Optional, Union

logger = logging.getLogger(__name__)

Token = namedtuple("Token", ["surface", "reading"])
SudachiSplitMode = Literal["A", "B", "C"]


class TokenizerBackend(ABC):
    """Abstract base class for morphological analysis backends."""

    @abstractmethod
    def tokenize(self, text: str, preserve_spaces: bool = True) -> List[Token]:
        """Tokenize text into a list of Token(surface, reading) entries.

        Args:
            text: Input Japanese text.
            preserve_spaces: Whether to preserve whitespace tokens in the output.

        Returns:
            List of Token(surface, reading) where reading is katakana or None.
        """


class MeCabBackend(TokenizerBackend):
    """Morphological analyzer backend powered by MeCab (mecab-python3)."""

    def __init__(self, tagger_args: str = "-Ochasen"):
        self.tagger_args = tagger_args
        self._tagger = None

    def _get_tagger(self):
        if self._tagger is None:
            try:
                import MeCab
            except ImportError as exc:
                raise ImportError(
                    "mecab-python3 is required for the MeCab backend. "
                    "Install it with: pip install mecab-python3"
                ) from exc
            logger.debug("Initializing MeCab tagger with args: %s", self.tagger_args)
            self._tagger = MeCab.Tagger(self.tagger_args)
        return self._tagger

    def tokenize(self, text: str, preserve_spaces: bool = True) -> List[Token]:
        tagger = self._get_tagger()
        tagger.parse("")  # Workaround for MeCab Python binding GC bug
        node = tagger.parseToNode(text)
        tokens: List[Token] = []

        cursor = 0
        while node is not None:
            origin = node.surface
            if preserve_spaces and origin:
                origin_start = text.index(origin, cursor)
                origin_end = origin_start + len(origin)
                if cursor < origin_start:
                    tokens.append(Token(text[cursor:origin_start], None))
                cursor = origin_end

            if origin:
                features = node.feature.split(",")
                reading = (
                    features[7]
                    if len(features) > 7 and features[7] and features[7] != "*"
                    else None
                )
                tokens.append(Token(origin, reading))

            node = node.next

        return tokens


class SudachiBackend(TokenizerBackend):
    """Morphological analyzer backend powered by SudachiPy."""

    VALID_SPLIT_MODES = ("A", "B", "C")

    def __init__(
        self,
        dict_type: str = "core",
        split_mode: SudachiSplitMode = "C",
        config_path: Optional[str] = None,
    ):
        if not isinstance(split_mode, str) or split_mode.upper() not in self.VALID_SPLIT_MODES:
            raise ValueError(
                f"Invalid Sudachi split_mode: {split_mode!r}. "
                f"Expected one of {self.VALID_SPLIT_MODES}."
            )
        self.dict_type = dict_type
        self.split_mode = split_mode.upper()
        self.config_path = config_path
        self._tokenizer = None
        self._resolved_split_mode = None

    def _get_tokenizer(self):
        if self._tokenizer is None:
            try:
                from sudachipy import dictionary
                from sudachipy import tokenizer as sudachi_tokenizer
            except ImportError as exc:
                raise ImportError(
                    "sudachipy is required for the Sudachi backend. "
                    "Install it with: pip install 'furigana[sudachi]'"
                ) from exc

            self._resolved_split_mode = getattr(
                sudachi_tokenizer.Tokenizer.SplitMode, self.split_mode
            )

            logger.debug(
                "Initializing SudachiPy tokenizer (dict_type=%s, split_mode=%s)",
                self.dict_type,
                self.split_mode,
            )
            try:
                dict_kwargs: Dict[str, str] = {"dict": self.dict_type}
                if self.config_path is not None:
                    dict_kwargs["config_path"] = self.config_path
                self._tokenizer = dictionary.Dictionary(**dict_kwargs).tokenizer()
            except ModuleNotFoundError as exc:
                raise ImportError(
                    f"Sudachi dictionary '{self.dict_type}' is not installed. "
                    f"Install it with: pip install sudachidict_{self.dict_type}"
                ) from exc

        return self._tokenizer, self._resolved_split_mode

    def tokenize(self, text: str, preserve_spaces: bool = True) -> List[Token]:
        tokenizer, mode = self._get_tokenizer()
        tokens: List[Token] = []

        for morpheme in tokenizer.tokenize(text, mode):
            surface = morpheme.surface()
            if not surface:
                continue

            if surface.isspace():
                if preserve_spaces:
                    tokens.append(Token(surface, None))
                continue

            reading = morpheme.reading_form() or None
            if morpheme.is_oov() and reading == surface:
                reading = None
            tokens.append(Token(surface, reading))

        return tokens


BackendLike = Union[str, TokenizerBackend]

_DEFAULT_BACKENDS: Dict[str, TokenizerBackend] = {}


def get_backend(backend: BackendLike = "mecab") -> TokenizerBackend:
    """Resolve a backend name or instance into a TokenizerBackend.

    Default named backends ("mecab", "sudachi") are lazily created and cached.
    """
    if isinstance(backend, TokenizerBackend):
        return backend

    if isinstance(backend, str):
        name = backend.lower()
        if name not in _DEFAULT_BACKENDS:
            if name == "mecab":
                _DEFAULT_BACKENDS[name] = MeCabBackend()
            elif name == "sudachi":
                _DEFAULT_BACKENDS[name] = SudachiBackend()
            else:
                raise ValueError(
                    f"Unknown backend: {backend!r}. "
                    "Expected 'mecab', 'sudachi', or a TokenizerBackend instance."
                )
        return _DEFAULT_BACKENDS[name]

    raise TypeError(
        f"backend must be a string or TokenizerBackend instance, got {type(backend).__name__}"
    )


def clear_backend_cache() -> None:
    """Clear cached default backend instances."""
    _DEFAULT_BACKENDS.clear()
