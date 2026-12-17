from dataclasses import dataclass
from re import I
from typing import Self, Iterator, Sequence


type AcceptedBencoderTypes = (
    dict[str, AcceptedBencoderTypes]
    | Sequence[AcceptedBencoderTypes]
    | str
    | int
    | bytes
)


class Bencoder:
    def __init__(self):
        self.message = bytearray()

    def withString(self, item: bytes | str) -> Self:
        self.message.extend(f"{len(item)}:".encode())
        if isinstance(item, bytes):
            self.message.extend(item)
        else:
            self.message.extend(item.encode())
        return self

    def withInt(self, item: int) -> Self:
        base10 = str(item)
        self.message.extend(f"i{base10}e".encode())
        return self

    def withDict(self, items: dict[str, AcceptedBencoderTypes]) -> Self:
        self.message.extend("d".encode())
        for key in sorted(items.keys()):
            self.withString(key)
            val = items.get(key)
            if isinstance(val, bytes):
                self.withString(val)
            elif isinstance(val, str):
                self.withString(val)
            elif isinstance(val, int):
                self.withInt(val)
            elif isinstance(val, dict):
                self.withDict(val)
            elif isinstance(val, Sequence):
                self.withList(val)
            else:
                raise Exception(
                    "unable to encode value of dict due to unsupported type"
                )
        self.message.extend("e".encode())
        return self

    def withList(self, items: Sequence[AcceptedBencoderTypes]) -> Self:
        self.message.extend("l".encode())
        for item in items:
            if isinstance(item, bytes) or isinstance(item, str):
                self.withString(item)
            elif isinstance(item, int):
                self.withInt(item)
            elif isinstance(item, dict):
                self.withDict(item)
            else:
                raise Exception(
                    "unable to encode value of list due to unsupported type"
                )
        self.message.extend("e".encode())
        return self

    def asBytes(self) -> bytes:
        return bytes(self.message)


class BencodeParser:
    def __init__(self, buffer: bytes):
        self.buffer = buffer
        self.pos = 0

    def parse(self) -> dict | list | int | bytes | None:
        char = self._get_char()
        if char == "d":
            return self._parse_dict()
        elif char == "i":
            return self._parse_int()
        elif char.isdigit():
            self.pos -= 1 # already read first digit of length, so back up
            return self._parse_str()
        elif char == "l":
            return self._parse_list()
        elif char == "e":
            return None
        else:
            raise Exception(
                "unable to parse bencoded message due to unsupported type or malformed string"
            )

    def exhausted(self) -> bool:
        return self.pos >= len(self.buffer)

    def _get_char(self) -> str:
        b = self.buffer[self.pos]
        self.pos += 1
        return chr(b)

    def _parse_int(self) -> int:
        start = self.pos
        if not self.exhausted() and self.buffer[self.pos] == ord("-"):
            self.pos += 1
        while not self.exhausted():
            c = self._get_char()
            if c == "e":
                return int(self.buffer[start:self.pos-1])
            if not c.isdigit():
                raise Exception("malformed bencoded int")
        raise Exception("unterminated bencoded int")

    def _parse_str(self) -> bytes:
        len_start = self.pos
        while not self.exhausted():
            if self._get_char() == ":":
                str_len = int(self.buffer[len_start:self.pos-1])
                str_end = self.pos + str_len
                if str_end > len(self.buffer):
                    raise Exception("truncated bencoded str")
                val = self.buffer[self.pos:str_end]
                self.pos = str_end
                return val
        raise Exception("unable to parse bencoded str")

    def _parse_list(self) -> list:
        result = list()
        while not self.exhausted():
            val = self.parse()
            if val is None:
                return result
            result.append(val)
        raise Exception("unable to parse bencoded list")

    def _parse_dict(self) -> dict:
        result = dict()
        current_dict_key: int | bytes | None = None
        while not self.exhausted():
            val = self.parse()
            if val is None:
                if current_dict_key is not None:
                    raise Exception("unable to parse dict from message: dangling key")
                else:
                    return result
            if current_dict_key is None:
                if isinstance(val, bytes):
                    current_dict_key = val
                else:
                    raise Exception("unable to parse dict from message: key must be 'bytes'")
            else:
                result[current_dict_key] = val
                current_dict_key = None
        raise Exception("unable to parse dict from message")


def parse_bencoded_message(input: bytes) -> Iterator[dict | list | int | bytes]:
    parser = BencodeParser(input)
    while not parser.exhausted():
        yield parser.parse()
