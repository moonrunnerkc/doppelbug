"""Indexed byte grammar. Each feature stream has a separate SHA-256 domain."""

import hashlib

VERSION = 1


def word(index: int, stream: int) -> int:
    key = (
        VERSION.to_bytes(4, "big")
        + index.to_bytes(8, "big")
        + stream.to_bytes(4, "big")
    )
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def entry(index: int) -> bytes:
    if not 0 <= index < 65536:
        raise ValueError
    feature = index % 32
    cycle = index // 32
    number = str(1 + word(index, 0) % 999).encode()
    tail = str(1 + word(index, 1) % 99).encode()
    letter = bytes([97 + word(index, 2) % 26])
    mark = b",.;/'_ :k"[cycle % 9 : cycle % 9 + 1]
    group = cycle % 4
    separator = (b";", b",", b"|", b"\t")[group]
    eol = (b"\n", b"\r\n", b"\r")[(cycle // 4) % 3]
    header = b"x"
    if feature == 0:
        field = number
    elif feature == 1:
        field = (b"+", b"-")[cycle % 2] + b"00" + number
    elif feature == 2:
        field = number + mark + tail
    elif feature == 3:
        field = number + b" " + mark
    elif feature == 4:
        field = number + b"\x00" + letter
    elif feature == 5:
        field = number + b"\x00" + tail
    elif feature == 6:
        field = number + b"," + tail + (b"E+", b"e-", b"e")[cycle % 3] + tail
    elif feature == 7:
        field = number + b"e" + str(word(index, 3)).encode()[: 8 + cycle % 9]
    elif feature == 8:
        field = number + letter + tail
    elif feature == 9:
        field = number + b"/" + tail
    elif feature == 10:
        field = str((1 << (63 + cycle % 2)) + word(index, 4) % 5 - 2).encode()
    elif feature == 11:
        field = b"0x" + number
    elif feature == 12:
        field = b"20" + tail + b"-" + number + b"-" + tail
    elif feature == 13:
        field = (b"true", b"False", b"NA", b"NaN")[group]
    elif feature == 14:
        field = b" " + number + b" "
    elif feature == 15:
        field = (b"", b'""')[cycle % 2]
    elif feature == 16:
        field = number + b"\xff" + tail
    elif feature == 17:
        field = number + bytes([1 + cycle % 31]) + tail
    elif feature == 18:
        field = b'"' + number + separator + tail + b'"'
    elif feature == 19:
        field = b'"' + letter + eol + number + b'"'
    elif feature == 20:
        field = b'"' + letter + b'""' + tail + b'"'
    elif feature == 21:
        field = b'"' + letter + tail
    elif feature == 22:
        field = number + eol + number + separator + tail
    elif feature == 23:
        header += separator + header
        field = letter + separator + tail
    elif feature == 24:
        header = number
        field = letter
    elif feature == 25:
        width = 32 + word(index, 3) % 128
        header = separator.join(str(i).encode() for i in range(width))
        field = separator.join([number] * width)
    elif feature == 26:
        field = number + eol + letter + eol + tail
    elif feature == 27:
        header = b"\xef\xbb\xbf" + header
        field = number + mark + tail
    elif feature == 28:
        size = (31, 127, 1023, 2049)[group]
        position = (0, size // 2, size - 1)[cycle % 3]
        rows = [tail] * size
        rows[position] = number + letter
        field = eol.join(rows)
    elif feature == 29:
        field = number + (b"\xe2\x80\xaf", b"\xd9\xab")[cycle % 2] + tail
    elif feature == 30:
        field = b"-" + str((1 << 63) + word(index, 4) % 4).encode()
    else:
        field = number + b"." + tail + b"e+" + tail
    return header + eol + field + (eol if cycle % 5 != 4 else b"")
