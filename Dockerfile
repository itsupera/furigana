FROM python:3.12-bookworm AS base
LABEL org.opencontainers.image.authors="itsupera@gmail.com"

WORKDIR /workdir

# ----------------------------------------------------------------------------
# Lightweight SudachiPy backend image (no system MeCab/NEologd required)
FROM base AS sudachi

COPY README.rst setup.cfg setup.py ./
# Optimization to install dependencies before copying the source
RUN mkdir furigana && touch furigana/__init__.py && \
  pip3 install --no-cache-dir -e ".[sudachi]"

COPY furigana furigana

ENTRYPOINT ["python3", "furigana/furigana.py", "--backend", "sudachi"]

# ----------------------------------------------------------------------------
# MeCab + mecab-ipadic-neologd backend image (default target)
FROM base AS mecab

# switch to root user to use apt-get
USER root

# Install mecab and mecab-ipadic from Debian packages
RUN apt-get update && apt-get install -y \
  git curl file python3-poetry \
  mecab=0.996-14+b14 mecab-ipadic=2.7.0-20070801+main-3 mecab-ipadic-utf8=2.7.0-20070801+main-3 libmecab-dev=0.996-14+b14 \
  sudo \
  pandoc calibre \
  && rm -rf /var/lib/apt/lists/*

# NEologd
RUN git clone --depth 1 https://github.com/neologd/mecab-ipadic-neologd.git && \
  cd mecab-ipadic-neologd && ./bin/install-mecab-ipadic-neologd -n -a -y && \
  cd /workdir && rm -rf /workdir/mecab-ipadic-neologd

# Move config file from /etc/mecabrc (default install path on Debian) to what the program expects
# Setup MeCab to use mecab-ipadic-neologd dict by default
RUN cp /etc/mecabrc /usr/local/etc/mecabrc && \
  sed -i "s'^dicdir.*'dicdir = /usr/lib/x86_64-linux-gnu/mecab/dic/mecab-ipadic-neologd'g" /usr/local/etc/mecabrc

COPY README.rst setup.cfg setup.py ./
# Little optimization in order to install our dependencies before copying the source
RUN mkdir furigana && touch furigana/__init__.py && \
  pip3 install --no-cache-dir -e .

# Add the sources
COPY furigana furigana

ENTRYPOINT ["python3", "furigana/furigana.py"]
