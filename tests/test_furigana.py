import pytest

from furigana.furigana import split_furigana, split_okurigana, create_furigana_html, Text


@pytest.mark.parametrize(["text", "expected_split"], [
    ("1ヶ月", [
        Text(text='1', furigana=None),
        Text(text='ヶ', furigana=None),
        Text(text='月', furigana='げつ'),
    ]),
    ("雁ヶ音", [
        Text(text='雁', furigana='かり'),
        Text(text='ヶ', furigana=None),
        Text(text='音', furigana='おん'),
    ]),
    ("Spaces won't be forgotten", [
        Text(text='Spaces', furigana=None),
        Text(text=' ', furigana=None),
        Text(text='won', furigana=None),
        Text(text="'", furigana=None),
        Text(text='t', furigana=None),
        Text(text=' ', furigana=None),
        Text(text='be', furigana=None),
        Text(text=' ', furigana=None),
        Text(text='forgotten', furigana=None),
    ]),
    ("２０００年", [
        Text(text='２０００年', furigana='にせんねん')
    ]),
    ("1986年", [
        Text(text='1986年', furigana='せんきゅうひゃくはちじゅうろくねん')
    ]),
    ("元ハーバード大学", [
        Text(text='元', furigana='もと'),
        Text(text='ハーバード', furigana=None),
        Text(text='大学', furigana='だいがく'),
    ]),
    ("１週間して、そのニュースは本当になった", [
        Text(text='１週間', furigana='いっしゅうかん'),
        Text(text='し', furigana=None),
        Text(text='て', furigana=None),
        Text(text='、', furigana=None),
        Text(text='その', furigana=None),
        Text(text='ニュース', furigana=None),
        Text(text='は', furigana=None),
        Text(text='本当', furigana='ほんとう'),
        Text(text='に', furigana=None),
        Text(text='なっ', furigana=None),
        Text(text='た', furigana=None),
    ]),
])
def test_split_furigana(text, expected_split):
    assert split_furigana(text) == expected_split


@pytest.mark.parametrize(["text", "hiragana", "expected_split"], [
    (
        # Reverse parsing example #1
        "人となり", "ひととなり", [
            Text(text='人', furigana='ひと'),
            Text(text='となり', furigana=None)
        ]
    ),
    (
        # Reverse parsing example #2
        "短かっ", "みじかかっ", [
            Text(text='短', furigana='みじか'),
            Text(text='かっ', furigana=None)
        ]
    ),
    (
        # ヶ used for が in location name
        "青木ヶ原", "あおきがはら", [
            Text(text='青木', furigana='あおき'),
            Text(text='ヶ', furigana=None),
            Text(text='原', furigana='はら'),
        ]
    ),
    (
        # Fallback in case of kana mismatch between text and hiragana
        "あ。あ", "あのあ", [Text(text='あ。あ', furigana='あのあ')]
    ),
    (
        # Dealing with non kanji non kana characters such as "・"
        "トム・ソーヤーの冒険", "とむそーやーのぼうけん", [
            Text(text='トム・ソーヤーの', furigana=None),
            Text(text='冒険', furigana='ぼうけん')
        ]
    ),
    (
        # Dealing with non kanji non kana characters such as "・"
        "銃・病原菌・鉄", "じゅうびょうげんきんてつ", [
            Text(text='銃・病原菌・鉄', furigana='じゅうびょうげんきんてつ')
        ]
    ),
    ("出会う", "であう", [
        Text(text='出会', furigana='であ'),
        Text(text='う', furigana=None),
    ]),
    ("明るい", "あかるい", [
        Text(text='明', furigana='あか'),
        Text(text='るい', furigana=None),
    ]),
    ("駆け抜け", "かけねけ", [
        Text(text='駆', furigana='か'),
        Text(text='け', furigana=None),
        Text(text='抜', furigana='ね'),
        Text(text='け', furigana=None),
    ]),
    ("お話し", "おはなし", [
        Text(text='お', furigana=None),
        Text(text='話', furigana="はな"),
        Text(text='し', furigana=None),
    ]),
    ("本当に", "ほんとーに", [
        Text(text='本当', furigana='ほんとー'),
        Text(text='に', furigana=None),
    ]),
    ("２０", "にじゅう", [
        Text(text='２０', furigana="にじゅう"),
    ]),
    (
        # Some entries may have an incorrect reading
        # that does not match in terms of length.
        # In this case we just ignore the reading
        "爆売れ", "うれ", [
            Text(text='爆売れ', furigana=None),
        ]
    ),
])
def test_split_okurigana(text, hiragana, expected_split):
    assert split_okurigana(text, hiragana) == expected_split


class TestExcludeWords:
    """Tests for the exclude_words parameter in create_furigana_html()"""

    def test_exclude_single_word(self):
        """Excluded word should not have furigana"""
        result = create_furigana_html("私は学生です", exclude_words={"私"})
        assert "私" in result
        assert "<ruby>私" not in result
        assert "<ruby>学生<rt>がくせい</rt></ruby>" in result

    def test_exclude_multiple_words(self):
        """Multiple excluded words should not have furigana"""
        result = create_furigana_html("私は日本の学生です", exclude_words={"私", "日本"})
        assert "<ruby>私" not in result
        assert "<ruby>日本" not in result
        assert "<ruby>学生<rt>がくせい</rt></ruby>" in result

    def test_exclude_empty_set(self):
        """Empty exclusion set should not affect output"""
        result_with_empty = create_furigana_html("私は学生です", exclude_words=set())
        result_without = create_furigana_html("私は学生です")
        assert result_with_empty == result_without

    def test_exclude_none(self):
        """None exclusion set should not affect output"""
        result = create_furigana_html("私は学生です", exclude_words=None)
        assert "<ruby>私<rt>わたし</rt></ruby>" in result

    def test_exclude_word_not_in_text(self):
        """Excluding a word not in text should not cause issues"""
        result = create_furigana_html("私は学生です", exclude_words={"先生"})
        assert "<ruby>私<rt>わたし</rt></ruby>" in result
        assert "<ruby>学生<rt>がくせい</rt></ruby>" in result

    def test_exclude_compound_word(self):
        """Compound words should be excluded as a unit"""
        result = create_furigana_html("東京は日本の首都です", exclude_words={"東京", "日本"})
        assert "<ruby>東京" not in result
        assert "<ruby>日本" not in result
        assert "<ruby>首都<rt>しゅと</rt></ruby>" in result

    def test_exclude_preserves_text(self):
        """Excluded words should still appear in output, just without ruby tags"""
        result = create_furigana_html("私は学生です", exclude_words={"私", "学生"})
        assert "私" in result
        assert "学生" in result
        assert "<ruby>" not in result

    def test_exclude_word_with_okurigana(self):
        """Words with okurigana (hiragana endings) should be excluded using the full MeCab token"""
        # 少し splits into 少 (kanji) + し (okurigana), but MeCab token is 少し
        result = create_furigana_html("少し休む", exclude_words={"少し"})
        assert "少し" in result
        assert "<ruby>少" not in result
        # 休む should still have furigana
        assert "<ruby>休<rt>やす</rt></ruby>" in result

    def test_exclude_verb_with_okurigana(self):
        """Verbs with okurigana should be excluded using the full MeCab token"""
        # 食べる has MeCab token 食べる
        result = create_furigana_html("食べる", exclude_words={"食べる"})
        assert result == "食べる"

    def test_exclude_adjective_with_okurigana(self):
        """Adjectives with okurigana should be excluded using the full MeCab token"""
        # 明るい has MeCab token 明るい
        result = create_furigana_html("明るい部屋", exclude_words={"明るい"})
        assert "明るい" in result
        assert "<ruby>明" not in result
        # 部屋 should still have furigana
        assert "<ruby>部屋<rt>へや</rt></ruby>" in result
