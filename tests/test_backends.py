import sys

import pytest

from furigana.backends import (
    MeCabBackend,
    SudachiBackend,
    Token,
    TokenizerBackend,
    clear_backend_cache,
    get_backend,
)
from furigana.furigana import Text, split_furigana


class _DummyBackend(TokenizerBackend):
    def __init__(self, tokens):
        self._tokens = tokens

    def tokenize(self, text: str, preserve_spaces: bool = True):
        if preserve_spaces:
            return list(self._tokens)
        return [t for t in self._tokens if not t.surface.isspace()]


class TestBackends:
    """Tests for backend resolution, caching, and validation."""

    def test_unknown_backend_name_raises(self):
        with pytest.raises(ValueError, match="Unknown backend"):
            get_backend("unknown")

    def test_invalid_backend_type_raises(self):
        with pytest.raises(TypeError, match="TokenizerBackend"):
            get_backend(123)  # type: ignore[arg-type]

    def test_invalid_sudachi_split_mode_raises(self):
        with pytest.raises(ValueError, match="Invalid Sudachi split_mode"):
            SudachiBackend(split_mode="Z")  # type: ignore[arg-type]

    def test_default_backends_are_cached(self):
        clear_backend_cache()
        mecab_a = get_backend("mecab")
        mecab_b = get_backend("MECAB")
        assert isinstance(mecab_a, MeCabBackend)
        assert mecab_a is mecab_b

        sudachi_a = get_backend("sudachi")
        sudachi_b = get_backend("SUDACHI")
        assert isinstance(sudachi_a, SudachiBackend)
        assert sudachi_a is sudachi_b

    def test_custom_backend_instance(self):
        dummy = _DummyBackend(
            [Token("食べる", "タベル"), Token(" ", None), Token("東京", "トウキョウ")]
        )
        assert split_furigana("食べる 東京", backend=dummy) == [
            Text(text="食", furigana="た"),
            Text(text="べる", furigana=None),
            Text(text=" ", furigana=None),
            Text(text="東京", furigana="とうきょう"),
        ]
        assert split_furigana("食べる 東京", preserve_spaces=False, backend=dummy) == [
            Text(text="食", furigana="た"),
            Text(text="べる", furigana=None),
            Text(text="東京", furigana="とうきょう"),
        ]

    def test_missing_sudachipy_raises_helpful_import_error(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "sudachipy", None)
        backend = SudachiBackend()
        with pytest.raises(ImportError, match="furigana\\[sudachi\\]"):
            backend.tokenize("東京")
