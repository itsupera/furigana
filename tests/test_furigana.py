import pytest

from furigana.furigana import (
    Text,
    create_furigana_html,
    print_plaintext,
    return_html,
    split_furigana,
    split_okurigana,
)


@pytest.fixture(params=["mecab", "sudachi"])
def backend(request):
    if request.param == "sudachi":
        pytest.importorskip("sudachipy")
        pytest.importorskip("sudachidict_core")
    return request.param


@pytest.mark.parametrize(
    ["text", "expected_split"],
    [
        (
            "1ヶ月",
            [
                Text(text="1", furigana=None),
                Text(text="ヶ", furigana=None),
                Text(text="月", furigana="げつ"),
            ],
        ),
        (
            "一ヶ月",
            [
                Text(text="一", furigana="いち"),
                Text(text="ヶ", furigana=None),
                Text(text="月", furigana="げつ"),
            ],
        ),
        (
            "一個",
            [
                Text(text="一", furigana="いち"),
                Text(text="個", furigana="こ"),
            ],
        ),
        (
            "Spaces won't be forgotten",
            [
                Text(text="Spaces", furigana=None),
                Text(text=" ", furigana=None),
                Text(text="won", furigana=None),
                Text(text="'", furigana=None),
                Text(text="t", furigana=None),
                Text(text=" ", furigana=None),
                Text(text="be", furigana=None),
                Text(text=" ", furigana=None),
                Text(text="forgotten", furigana=None),
            ],
        ),
        (
            "元ハーバード大学",
            [
                Text(text="元", furigana="もと"),
                Text(text="ハーバード", furigana=None),
                Text(text="大学", furigana="だいがく"),
            ],
        ),
        ("", []),
    ],
)
def test_split_furigana(backend, text, expected_split):
    assert split_furigana(text, backend=backend) == expected_split


def test_preserve_spaces_false(backend):
    assert split_furigana("Spaces won't be forgotten", preserve_spaces=False, backend=backend) == [
        Text(text="Spaces", furigana=None),
        Text(text="won", furigana=None),
        Text(text="'", furigana=None),
        Text(text="t", furigana=None),
        Text(text="be", furigana=None),
        Text(text="forgotten", furigana=None),
    ]


def test_html_xml_escaping_and_helpers(backend, capsys):
    html = return_html('東京 & "大阪" <京都>', backend=backend)
    assert html == (
        "<ruby>東京<rt>とうきょう</rt></ruby> &amp; "
        "&quot;<ruby>大阪<rt>おおさか</rt></ruby>&quot; "
        "&lt;<ruby>京都<rt>きょうと</rt></ruby>&gt;"
    )

    print_plaintext("食べる", backend=backend)
    captured = capsys.readouterr()
    assert captured.out == "食(た)べる\n"


@pytest.mark.parametrize(
    ["text", "hiragana", "expected_split"],
    [
        (
            # Reverse parsing example #1
            "人となり",
            "ひととなり",
            [Text(text="人", furigana="ひと"), Text(text="となり", furigana=None)],
        ),
        (
            # Reverse parsing example #2
            "短かっ",
            "みじかかっ",
            [Text(text="短", furigana="みじか"), Text(text="かっ", furigana=None)],
        ),
        (
            # ヶ used for が in location name
            "青木ヶ原",
            "あおきがはら",
            [
                Text(text="青木", furigana="あおき"),
                Text(text="ヶ", furigana=None),
                Text(text="原", furigana="はら"),
            ],
        ),
        (
            # Fallback in case of kana mismatch between text and hiragana
            "あ。あ",
            "あのあ",
            [Text(text="あ。あ", furigana="あのあ")],
        ),
        (
            # Dealing with non kanji non kana characters such as "・"
            "トム・ソーヤーの冒険",
            "とむそーやーのぼうけん",
            [Text(text="トム・ソーヤーの", furigana=None), Text(text="冒険", furigana="ぼうけん")],
        ),
        (
            # Dealing with non kanji non kana characters such as "・"
            "銃・病原菌・鉄",
            "じゅうびょうげんきんてつ",
            [Text(text="銃・病原菌・鉄", furigana="じゅうびょうげんきんてつ")],
        ),
        (
            "出会う",
            "であう",
            [
                Text(text="出会", furigana="であ"),
                Text(text="う", furigana=None),
            ],
        ),
        (
            "明るい",
            "あかるい",
            [
                Text(text="明", furigana="あか"),
                Text(text="るい", furigana=None),
            ],
        ),
        (
            "駆け抜け",
            "かけねけ",
            [
                Text(text="駆", furigana="か"),
                Text(text="け", furigana=None),
                Text(text="抜", furigana="ね"),
                Text(text="け", furigana=None),
            ],
        ),
        (
            "お話し",
            "おはなし",
            [
                Text(text="お", furigana=None),
                Text(text="話", furigana="はな"),
                Text(text="し", furigana=None),
            ],
        ),
        (
            "本当に",
            "ほんとーに",
            [
                Text(text="本当", furigana="ほんとー"),
                Text(text="に", furigana=None),
            ],
        ),
        (
            "２０",
            "にじゅう",
            [
                Text(text="２０", furigana="にじゅう"),
            ],
        ),
        (
            # Some entries may have an incorrect reading
            # that does not match in terms of length.
            # In this case we just ignore the reading
            "爆売れ",
            "うれ",
            [
                Text(text="爆売れ", furigana=None),
            ],
        ),
    ],
)
def test_split_okurigana(text, hiragana, expected_split):
    assert split_okurigana(text, hiragana) == expected_split


class TestExcludeWords:
    """Tests for the exclude_words parameter in create_furigana_html() across backends."""

    def test_exclude_single_word(self, backend):
        """Excluded word should not have furigana"""
        result = create_furigana_html("私は学生です", exclude_words={"私"}, backend=backend)
        assert "私" in result
        assert "<ruby>私" not in result
        assert "<ruby>学生<rt>がくせい</rt></ruby>" in result

    def test_exclude_multiple_words(self, backend):
        """Multiple excluded words should not have furigana"""
        result = create_furigana_html(
            "私は日本の学生です", exclude_words={"私", "日本"}, backend=backend
        )
        assert "<ruby>私" not in result
        assert "<ruby>日本" not in result
        assert "<ruby>学生<rt>がくせい</rt></ruby>" in result

    def test_exclude_empty_set(self, backend):
        """Empty exclusion set should not affect output"""
        result_with_empty = create_furigana_html(
            "私は学生です", exclude_words=set(), backend=backend
        )
        result_without = create_furigana_html("私は学生です", backend=backend)
        assert result_with_empty == result_without

    def test_exclude_none(self, backend):
        """None exclusion set should not affect output"""
        result = create_furigana_html("私は学生です", exclude_words=None, backend=backend)
        assert "<ruby>私<rt>" in result
        assert "<ruby>学生<rt>がくせい</rt></ruby>" in result

    def test_exclude_word_not_in_text(self, backend):
        """Excluding a word not in text should not cause issues"""
        result = create_furigana_html("私は学生です", exclude_words={"先生"}, backend=backend)
        assert "<ruby>私<rt>" in result
        assert "<ruby>学生<rt>がくせい</rt></ruby>" in result

    def test_exclude_compound_word(self, backend):
        """Compound words should be excluded as a unit"""
        result = create_furigana_html(
            "東京は日本の首都です", exclude_words={"東京", "日本"}, backend=backend
        )
        assert "<ruby>東京" not in result
        assert "<ruby>日本" not in result
        assert "<ruby>首都<rt>しゅと</rt></ruby>" in result

    def test_exclude_preserves_text(self, backend):
        """Excluded words should still appear in output, just without ruby tags"""
        result = create_furigana_html("私は学生です", exclude_words={"私", "学生"}, backend=backend)
        assert "私" in result
        assert "学生" in result
        assert "<ruby>" not in result

    def test_exclude_word_with_okurigana(self, backend):
        """Words with okurigana (hiragana endings) should be excluded using the full token"""
        result = create_furigana_html("少し休む", exclude_words={"少し"}, backend=backend)
        assert "少し" in result
        assert "<ruby>少" not in result
        assert "<ruby>休<rt>やす</rt></ruby>" in result

    def test_exclude_verb_with_okurigana(self, backend):
        """Verbs with okurigana should be excluded using the full token"""
        result = create_furigana_html("食べる", exclude_words={"食べる"}, backend=backend)
        assert result == "食べる"

    def test_exclude_adjective_with_okurigana(self, backend):
        """Adjectives with okurigana should be excluded using the full token"""
        result = create_furigana_html("明るい部屋", exclude_words={"明るい"}, backend=backend)
        assert "明るい" in result
        assert "<ruby>明" not in result
        assert "<ruby>部屋<rt>へや</rt></ruby>" in result
