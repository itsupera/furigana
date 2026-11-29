# furigana
Generate furigana(振り仮名) from Japanese

It uses [MeCab](http://taku910.github.io/mecab/) (a Natural Language Toolkit) to split Japanese into words, and superscript it with furigana (振り仮名).

## Example:
### input
```
from furigana.furigana import print_html
print_html('澱んだ街角で僕らは出会った')
```
### output
<ruby><rb>澱</rb><rt>よど</rt></ruby>
ん
だ
<ruby><rb>街角</rb><rt>まちかど</rt></ruby>
で
<ruby><rb>僕</rb><rt>ぼく</rt></ruby>
ら
は
<ruby><rb>出</rb><rt>で</rt></ruby>
<ruby><rb>会</rb><rt>あ</rt></ruby>
っ
た

### input
```
from furigana.furigana import print_html
print_html('お茶にお煎餅、よく合いますね')
```

### output
お
<ruby><rb>茶</rb><rt>ちゃ</rt></ruby>
に
お
<ruby><rb>煎餅</rb><rt>せんべい</rt></ruby>
、
よく
<ruby><rb>合</rb><rt>あ</rt></ruby>
い
ます
ね

## Usage
```
$ python3 furigana/furigana.py '活版印刷の流れを汲む出版作業では'
```

### Backends

By default, `furigana` uses **MeCab**. You can also use **SudachiPy** (pure-pip install, no system `libmecab` setup required):

```bash
pip install '.[sudachi]'
# Or choose another SudachiDict size:
# pip install '.[sudachi-small]'
# pip install '.[sudachi-full]'
```

Pass `backend="sudachi"` to any helper function, or pass a configured `SudachiBackend` instance:

```python
from furigana.furigana import (
    SudachiBackend,
    create_furigana_html,
    split_furigana,
)

split_furigana('澱んだ街角で僕らは出会った', backend='sudachi')
create_furigana_html('私は学生です', exclude_words={'私'}, backend='sudachi')

# Customize Sudachi dictionary type ("small", "core", "full") and split mode ("A", "B", "C")
backend = SudachiBackend(dict_type='core', split_mode='A')
create_furigana_html('選挙管理委員会', backend=backend)
```

From the command line:

```bash
$ python3 furigana/furigana.py --backend sudachi '澱んだ街角で僕らは出会った'
$ python3 furigana/furigana.py --backend sudachi --split-mode A '選挙管理委員会'
```

## Docker

The `Dockerfile` provides a build target for each backend (`sudachi` and `mecab`, with `mecab` as the default target):

```bash
# SudachiPy image (lightweight, no system MeCab/NEologd build)
docker build --target sudachi -t furigana:sudachi .
docker run --rm furigana:sudachi '澱んだ街角で僕らは出会った'
docker run --rm furigana:sudachi --split-mode A '選挙管理委員会'

# MeCab + mecab-ipadic-neologd image (default target)
docker build --target mecab -t furigana:mecab .
docker run --rm furigana:mecab '澱んだ街角で僕らは出会った'
```

# Dependency
See https://pypi.python.org/pypi/mecab-python3/0.7 <br/>
run below commands on ubuntu 
```
sudo apt-get install libmecab-dev mecab mecab-ipadic-utf8
sudo -H pip3 install .
```

# Conflict with Anaconda Python
Please use Ubuntu's original python3, not to use with Anaconda Python3

# Testing
Some unit tests are provided:
```
sudo -H pip3 install pytest
python3 -m pytest -s tests/
```

## Credits
Originally forked from [MikimotoH/furigana](https://github.com/MikimotoH/furigana), with earlier contributions from [SteveClement/furigana](https://github.com/SteveClement/furigana), Constantin (`mymro`), and Ahmad 'AYA' Sanusi (`yuriko-aya`).