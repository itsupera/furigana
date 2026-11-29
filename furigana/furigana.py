#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse
import logging
import unicodedata
from collections import namedtuple
from typing import Optional, Set
from xml.sax.saxutils import escape

import jaconv

try:
    from furigana.backends import (
        BackendLike,
        get_backend,
    )
    from furigana.backends import (
        MeCabBackend as MeCabBackend,
    )
    from furigana.backends import (
        SudachiBackend as SudachiBackend,
    )
    from furigana.backends import (
        TokenizerBackend as TokenizerBackend,
    )
except ImportError:
    from backends import (
        BackendLike,
        get_backend,
    )
    from backends import (
        MeCabBackend as MeCabBackend,
    )
    from backends import (
        SudachiBackend as SudachiBackend,
    )
    from backends import (
        TokenizerBackend as TokenizerBackend,
    )

Text = namedtuple("Text", ["text", "furigana"])


def is_kanji(ch):
    # also include 々 as Kanji
    return "CJK UNIFIED IDEOGRAPH" in unicodedata.name(ch)


def is_hiragana(ch):
    return "HIRAGANA" in unicodedata.name(ch) and ch != "・"


def is_katakana(ch):
    return "KATAKANA" in unicodedata.name(ch) and ch != "・"


def is_kana_character(ch):
    return is_hiragana(ch) or is_katakana(ch)


def is_kanji_or_number(ch):
    return is_kanji(ch) or ch in "0123456789０１２３４５６７８９"


def split_okurigana(text, hiragana, reversed=False):
    logging.debug('Split okurigana for "%s" / "%s"', text, hiragana)

    split = []
    i = 0  # cursor on the text
    j = 0  # cursor on the hiragana

    # Some entries may contain mistakes,
    # such as 爆売れ with ウレ as the reading　(with mecab-ipadic-neologd)
    if len(hiragana) < len(text):
        # Discard the furigana for that word
        split = [Text(text, None)]
    else:
        while i < len(text):
            start_i = i
            start_j = j

            logging.debug(
                'Taking care non kanji parts. i=%s, j=%s ("%s" / "%s")',
                i,
                j,
                text[i],
                hiragana[j],
            )
            if not is_kanji_or_number(text[i]):
                while i < len(text) and j < len(hiragana) and not is_kanji_or_number(text[i]):
                    # Increment the hiragana cursor, except for punctuation (not kana nor kanji),
                    # which is absent from the hiragana str !
                    if is_kana_character(text[i]):
                        if not hiragana_matches_text_char(hiragana[j], text[i]):
                            # Try parsing in reverse order
                            if not reversed:
                                return split_okurigana(text[::-1], hiragana[::-1], reversed=True)

                            logging.error(
                                "Kana %s did not match character %s ! %s %s",
                                hiragana[j],
                                text[i],
                                text,
                                hiragana,
                            )

                            # Fallback: return remaining text with remaining hiragana as furigana
                            split.append(Text(text[start_i:], hiragana[start_j:]))
                            return split
                        j += 1

                    i += 1

                logging.debug(
                    'Reached end of non kanji part. i=%s, j=%s ("%s" / "%s")',
                    i,
                    j,
                    text[start_i:i],
                    hiragana[start_j:j],
                )
                split.append(Text(text[start_i:i], None))

                if i >= len(text):
                    break

                start_i = i
                start_j = j

            # find next kana
            logging.debug('Find next kana in text "%s". i=%s', text[i:], i)
            while i < len(text) and not is_kana_character(text[i]):
                i += 1

            if i >= len(text):
                logging.debug(
                    'Only kanji left. i=%s, j=%s ("%s" / "%s")',
                    i,
                    j,
                    text[start_i:i],
                    hiragana[start_j : len(hiragana)],
                )
                split.append(Text(text[start_i:i], hiragana[start_j : len(hiragana)]))
                break

            logging.debug('Get reading for "%s". j=%s', text[start_i:i], j)
            while j < len(hiragana) and (
                not hiragana_matches_text_char(hiragana[j], text[i])
                # every kanji has at least one sound associated with it
                or j - start_j < i - start_i
            ):
                j += 1

            logging.debug('Got reading "%s" for "%s"', hiragana[start_j:j], text[start_i:i])

            split.append(Text(text[start_i:i], hiragana[start_j:j]))

    # If we did a reverse parsing, reverse the results
    if reversed:
        reversed_split = [
            Text(elem.text[::-1], elem.furigana[::-1] if elem.furigana else None)
            for elem in split[::-1]
        ]
        split = reversed_split

    return split


def hiragana_matches_text_char(hiragana, text_char):
    return (
        hiragana == text_char
        or jaconv.hira2kata(hiragana) == text_char
        # e.g., to handle ヶ月、ケ月、ヵ月、関ヶ原 ...
        or (hiragana in {"か", "が"} and text_char in {"ヶ", "ヵ", "ケ"})
    )


def split_furigana(
    text,
    preserve_spaces=True,
    exclude_words: Optional[Set[str]] = None,
    backend: BackendLike = "mecab",
):
    """Split Japanese text into Text(text, furigana) pairs.

    MeCab has a problem if used inside a generator (use return instead of yield).
    The error message is:
    ```
    SystemError: <built-in function delete_Tagger> returned a result with an error set
    ```

    Args:
        text: Japanese text to split into furigana pairs.
        preserve_spaces: Whether to preserve whitespace in the output.
        exclude_words: Optional set of words to exclude from furigana annotation.
                      Full tokens matching these words will not receive furigana.
        backend: Tokenizer backend name ("mecab" or "sudachi") or a
                 TokenizerBackend instance. Defaults to "mecab".
    """
    resolved_backend = get_backend(backend)
    ret = []

    for token in resolved_backend.tokenize(text, preserve_spaces=preserve_spaces):
        origin = token.surface
        if not origin:
            continue

        # Check if the full token is in the exclude list
        if exclude_words and origin in exclude_words:
            ret.append(Text(origin, None))
        else:
            texts = parse_token(origin, token.reading)
            if texts:
                ret.extend(texts)

    return ret


def detect_spaces(cursor, node, text):
    spaces = None
    origin = node.surface
    if origin:
        origin_start = text.index(origin, cursor)
        origin_end = origin_start + len(origin)
        if cursor < origin_start:
            spaces = text[cursor:origin_start]
        cursor = origin_end
    return cursor, spaces


def parse_token(origin, reading):
    # originが空のとき、漢字以外の時はふりがなを振る必要がないのでそのまま出力する
    if origin and reading and any(is_kanji(_) for _ in origin):
        hiragana = jaconv.kata2hira(reading)
        return split_okurigana(origin, hiragana)
    elif origin:
        return [Text(origin, None)]
    else:
        return []


def parse_node(node):
    # MeCab sometimes lacks a kanji reading and returns fewer than 8 comma-separated features.
    origin = node.surface
    features = node.feature.split(",")
    reading = features[7] if len(features) > 7 and features[7] and features[7] != "*" else None
    return parse_token(origin, reading)


def create_furigana_html(
    text,
    exclude_words: Optional[Set[str]] = None,
    backend: BackendLike = "mecab",
):
    """
    Generate furigana HTML for the given text.

    Args:
        text: Japanese text to annotate with furigana.
        exclude_words: Optional set of words to exclude from furigana annotation.
                      Words in this set will not receive ruby tags.
        backend: Tokenizer backend name ("mecab" or "sudachi") or a
                 TokenizerBackend instance. Defaults to "mecab".

    Returns:
        HTML string with ruby annotations for kanji words.
    """
    string = ""
    for pair in split_furigana(text, exclude_words=exclude_words, backend=backend):
        if pair.furigana:
            string += "<ruby>%s<rt>%s</rt></ruby>" % (
                xmlescape(pair.text),
                xmlescape(pair.furigana),
            )
        else:
            string += xmlescape(pair.text)
    return string


def xmlescape(data):
    return escape(data, entities={"'": "&apos;", '"': "&quot;"})


def return_html(text, backend: BackendLike = "mecab"):
    return create_furigana_html(text, backend=backend)


def print_html(text, backend: BackendLike = "mecab"):
    print(create_furigana_html(text, backend=backend))


def print_plaintext(text, backend: BackendLike = "mecab"):
    string = ""
    for pair in split_furigana(text, backend=backend):
        if pair.furigana:
            string += "%s(%s)" % (pair.text, pair.furigana)
        else:
            string += pair.text
    print(string)


def main():
    parser = argparse.ArgumentParser(description="Generate furigana HTML for Japanese text.")
    parser.add_argument("text", help="Japanese text to annotate with furigana")
    parser.add_argument(
        "--backend",
        choices=("mecab", "sudachi"),
        default="mecab",
        help="Morphological analyzer backend to use (default: mecab)",
    )
    parser.add_argument(
        "--dict-type",
        default="core",
        help="Sudachi dictionary type (small, core, full; default: core)",
    )
    parser.add_argument(
        "--split-mode",
        choices=("A", "B", "C"),
        default="C",
        help="Sudachi split mode (default: C)",
    )
    args = parser.parse_args()

    if args.backend == "sudachi":
        backend: BackendLike = SudachiBackend(
            dict_type=args.dict_type,
            split_mode=args.split_mode,
        )
    else:
        backend = "mecab"

    print_html(args.text, backend=backend)


if __name__ == "__main__":
    main()
