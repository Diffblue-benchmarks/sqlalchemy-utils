import pytest
from sqlalchemy_utils.types.encrypted.padding import (
    InvalidPaddingError,
    NaivePadding,
    OneAndZeroesPadding,
    Padding,
    PKCS5Padding,
    ZeroesPadding,
)


def test_padding_init():
    p = Padding(16)
    assert p.block_size == 16


def test_padding_pad_raises():
    p = Padding(16)
    with pytest.raises(NotImplementedError):
        p.pad(b'hello')


def test_padding_unpad_raises():
    p = Padding(16)
    with pytest.raises(NotImplementedError):
        p.unpad(b'hello')


# PKCS5Padding tests

def test_pkcs5_pad_bytes():
    p = PKCS5Padding(8)
    result = p.pad(b'hello')
    assert isinstance(result, bytes)
    assert len(result) % 8 == 0
    assert result == b'hello\x03\x03\x03'


def test_pkcs5_pad_string():
    p = PKCS5Padding(8)
    result = p.pad('hello')
    assert isinstance(result, bytes)
    assert len(result) % 8 == 0


def test_pkcs5_pad_exact_block_size():
    p = PKCS5Padding(8)
    result = p.pad(b'12345678')
    assert len(result) == 16
    assert result[-1] == 8


def test_pkcs5_unpad_bytes():
    p = PKCS5Padding(8)
    padded = p.pad(b'hello')
    result = p.unpad(padded)
    assert result == b'hello'


def test_pkcs5_unpad_str():
    p = PKCS5Padding(8)
    # Manually create a padded string with PKCS5 padding
    padded = 'hello\x03\x03\x03'
    result = p.unpad(padded)
    assert result == 'hello'


def test_pkcs5_unpad_empty_raises():
    p = PKCS5Padding(8)
    with pytest.raises(InvalidPaddingError):
        p.unpad(b'')


def test_pkcs5_unpad_too_short_raises():
    p = PKCS5Padding(8)
    with pytest.raises(InvalidPaddingError):
        p.unpad(b'hi')


def test_pkcs5_unpad_not_multiple_raises():
    p = PKCS5Padding(8)
    with pytest.raises(InvalidPaddingError):
        p.unpad(b'hello123x')


def test_pkcs5_unpad_padding_length_zero_raises():
    p = PKCS5Padding(8)
    # Last byte 0 means invalid padding
    with pytest.raises(InvalidPaddingError):
        p.unpad(b'hello12\x00')


def test_pkcs5_unpad_padding_too_large_raises():
    p = PKCS5Padding(8)
    # Last byte > block_size means invalid padding
    with pytest.raises(InvalidPaddingError):
        p.unpad(b'hello1\x0a\x0a')


def test_pkcs5_unpad_inconsistent_padding_raises():
    p = PKCS5Padding(8)
    # Last byte says 3 but not all last 3 are \x03
    with pytest.raises(InvalidPaddingError):
        p.unpad(b'hello\x03\x03\x02')


# OneAndZeroesPadding tests

def test_oneandzeroes_pad_bytes():
    p = OneAndZeroesPadding(8)
    result = p.pad(b'hello')
    assert isinstance(result, bytes)
    assert len(result) % 8 == 0
    assert result[5] == 0x80
    assert all(b == 0x00 for b in result[6:])


def test_oneandzeroes_pad_string():
    p = OneAndZeroesPadding(8)
    result = p.pad('hello')
    assert isinstance(result, bytes)
    assert len(result) % 8 == 0


def test_oneandzeroes_pad_exact_block():
    p = OneAndZeroesPadding(8)
    result = p.pad(b'12345678')
    assert len(result) == 16
    assert result[8] == 0x80


def test_oneandzeroes_unpad():
    p = OneAndZeroesPadding(8)
    padded = p.pad(b'hello')
    result = p.unpad(padded)
    assert result == b'hello'


def test_oneandzeroes_unpad_no_trailing_zeroes():
    p = OneAndZeroesPadding(8)
    # Padding starts immediately with 0x80 (padding_length == 1)
    value = b'hello12' + bytes([0x80])
    result = p.unpad(value)
    assert result == b'hello12'


# ZeroesPadding tests

def test_zeroes_pad_bytes():
    p = ZeroesPadding(8)
    result = p.pad(b'hello')
    assert isinstance(result, bytes)
    assert len(result) % 8 == 0
    assert result[-1] == 3  # padding_length
    assert result[5] == 0x00
    assert result[6] == 0x00


def test_zeroes_pad_string():
    p = ZeroesPadding(8)
    result = p.pad('hello')
    assert isinstance(result, bytes)
    assert len(result) % 8 == 0


def test_zeroes_pad_exact_block():
    p = ZeroesPadding(8)
    result = p.pad(b'12345678')
    assert len(result) == 16
    assert result[-1] == 8


def test_zeroes_unpad_bytes():
    p = ZeroesPadding(8)
    padded = p.pad(b'hello')
    result = p.unpad(padded)
    assert result == b'hello'


def test_zeroes_unpad_str():
    p = ZeroesPadding(8)
    # Manually construct a str-padded value
    padded = 'hello\x00\x00\x03'
    result = p.unpad(padded)
    assert result == 'hello'


# NaivePadding tests

def test_naive_pad():
    p = NaivePadding(8)
    result = p.pad(b'hello')
    assert result == b'hello***'
    assert len(result) % 8 == 0


def test_naive_pad_exact_block():
    p = NaivePadding(8)
    result = p.pad(b'12345678')
    assert result == b'12345678' + b'*' * 8
    assert len(result) == 16


def test_naive_unpad():
    p = NaivePadding(8)
    padded = p.pad(b'hello')
    result = p.unpad(padded)
    assert result == b'hello'


def test_naive_unpad_no_padding():
    p = NaivePadding(8)
    result = p.unpad(b'hello')
    assert result == b'hello'
