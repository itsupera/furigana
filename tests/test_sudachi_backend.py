import pytest

from furigana.backends import SudachiBackend
from furigana.furigana import Text, create_furigana_html, split_furigana


class TestSudachiBackend:
    """SudachiPy-specific tests (requires sudachipy + sudachidict_core)."""

    @pytest.fixture(autouse=True)
    def _require_sudachi(self):
        pytest.importorskip("sudachipy")
        pytest.importorskip("sudachidict_core")

    @pytest.mark.parametrize(
        ["text", "expected_split"],
        [
            (
                "２０００年",
                [
                    Text(text="２０００", furigana=None),
                    Text(text="年", furigana="ねん"),
                ],
            ),
            (
                "1986年",
                [
                    Text(text="1986", furigana=None),
                    Text(text="年", furigana="ねん"),
                ],
            ),
            (
                "１週間して、そのニュースは本当になった",
                [
                    Text(text="１", furigana=None),
                    Text(text="週間", furigana="しゅうかん"),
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
            (
                "澱んだ街角で僕らは出会った",
                [
                    Text(text="澱", furigana="よど"),
                    Text(text="ん", furigana=None),
                    Text(text="だ", furigana=None),
                    Text(text="街角", furigana="まちかど"),
                    Text(text="で", furigana=None),
                    Text(text="僕", furigana="ぼく"),
                    Text(text="ら", furigana=None),
                    Text(text="は", furigana=None),
                    Text(text="出会", furigana="であ"),
                    Text(text="っ", furigana=None),
                    Text(text="た", furigana=None),
                ],
            ),
            (
                "三百二十五",
                [
                    Text(text="三百二十五", furigana="さんひゃくにじゅうご"),
                ],
            ),
            (
                "二千二十六年",
                [
                    Text(text="二千二十六", furigana="にせんにじゅうろく"),
                    Text(text="年", furigana="ねん"),
                ],
            ),
        ],
    )
    def test_split_furigana_sudachi_specific(self, text, expected_split):
        assert split_furigana(text, backend="sudachi") == expected_split

    def test_oov_kanji_has_no_furigana(self):
        assert split_furigana("𪚲𪚲テスト", backend="sudachi") == [
            Text(text="𪚲𪚲", furigana=None),
            Text(text="テスト", furigana=None),
        ]

    def test_split_modes_a_vs_c(self):
        mode_a = SudachiBackend(dict_type="core", split_mode="A")
        mode_c = SudachiBackend(dict_type="core", split_mode="C")

        assert split_furigana("選挙管理委員会", backend=mode_a) == [
            Text(text="選挙", furigana="せんきょ"),
            Text(text="管理", furigana="かんり"),
            Text(text="委員", furigana="いいん"),
            Text(text="会", furigana="かい"),
        ]
        assert split_furigana("選挙管理委員会", backend=mode_c) == [
            Text(text="選挙管理委員会", furigana="せんきょかんりいいんかい"),
        ]

    def test_sudachi_watakushi_reading(self):
        assert "<ruby>私<rt>わたくし</rt></ruby>" in create_furigana_html(
            "私は学生です", backend="sudachi"
        )
