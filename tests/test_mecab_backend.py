import pytest

from furigana.furigana import Text, create_furigana_html, split_furigana


@pytest.mark.parametrize(
    ["text", "expected_split"],
    [
        (
            "雁ヶ音",
            [
                Text(text="雁", furigana="かり"),
                Text(text="ヶ", furigana=None),
                Text(text="音", furigana="おん"),
            ],
        ),
        (
            "２０００年",
            [
                Text(text="２０００年", furigana="にせんねん"),
            ],
        ),
        (
            "1986年",
            [
                Text(text="1986年", furigana="せんきゅうひゃくはちじゅうろくねん"),
            ],
        ),
        (
            "１週間して、そのニュースは本当になった",
            [
                Text(text="１週間", furigana="いっしゅうかん"),
                Text(text="し", furigana=None),
                Text(text="て", furigana=None),
                Text(text="、", furigana=None),
                Text(text="その", furigana=None),
                Text(text="ニュース", furigana=None),
                Text(text="は", furigana=None),
                Text(text="本当", furigana="ほんとう"),
                Text(text="に", furigana=None),
                Text(text="なっ", furigana=None),
                Text(text="た", furigana=None),
            ],
        ),
    ],
)
def test_split_furigana_mecab_specific(text, expected_split):
    """MeCab / IPADIC-NEologd specific tokenization and readings."""
    assert split_furigana(text, backend="mecab") == expected_split


def test_mecab_watashi_reading():
    assert "<ruby>私<rt>わたし</rt></ruby>" in create_furigana_html("私は学生です", backend="mecab")
