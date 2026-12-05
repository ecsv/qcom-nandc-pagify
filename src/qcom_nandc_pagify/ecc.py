# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Sven Eckelmann <sven@narfation.org>

"""ECC codecs of the qcom,nandc page format."""

from __future__ import annotations

import math
from abc import ABCMeta, abstractmethod
from enum import Enum

import bchlib
import reedsolo as rs

__all__ = [
    "EccBch",
    "EccRs",
    "EccType",
]


class EccType(Enum):
    """ECC methods of the NAND controller."""

    RS = 1
    RS_SBL = 2
    BCH4 = 3
    BCH8 = 4


class EccMeta(metaclass=ABCMeta):
    @abstractmethod
    def encode(self, data: bytes) -> bytes:
        pass

    @property
    @abstractmethod
    def size(self) -> int:
        pass


class EccBch(EccMeta):
    """BCH ECC as calculated by the NAND controller."""

    def __init__(self, bits: int = 4) -> None:
        """Prepare a BCH codec which corrects up to bits bit errors."""
        self.__bits = bits
        self.__bch = bchlib.BCH(bits, prim_poly=8219)

    def encode(self, data: bytes) -> bytes:
        """Calculate the BCH ECC bytes for data."""
        return self.__bch.encode(data)

    @property
    def size(self) -> int:
        """Number of ECC bytes per chunk."""
        return math.ceil(self.__bits * 13 / 8)


class EccRs(EccMeta):
    """Reed-Solomon ECC as calculated by the NAND controller."""

    __BYTE_BITS = 8
    __SYMBOL_BITS = 10
    __DATA_SYMBOLS = 1015

    def __init__(self) -> None:
        """Prepare a Reed-Solomon codec with 10 bit symbols."""
        rs.init_tables(c_exp=10, prim=0x409)
        self.__gen = rs.rs_generator_poly(8, fcr=1)

    @staticmethod
    def __10bit_ecc_to_bytes(eccpre: list[int]) -> bytes:
        eccbytes = []
        pos = 0
        for i in range(10):
            relpos = i % 5
            if relpos != 0:
                pos += 1

            byte = 0

            shift_cur_byte = 2 * relpos
            if shift_cur_byte != EccRs.__BYTE_BITS:
                byte += eccpre[pos] << shift_cur_byte

            shift_last_byte = EccRs.__SYMBOL_BITS - 2 * relpos
            if shift_last_byte != EccRs.__SYMBOL_BITS:
                byte += eccpre[pos - 1] >> shift_last_byte

            byte &= 0xFF
            eccbytes.append(byte)

        return bytes(eccbytes)

    def encode(self, data: bytes) -> bytes:
        """Calculate the Reed-Solomon ECC bytes for data."""
        if len(data) > self.__DATA_SYMBOLS:
            msg = f"ECC data larger than {self.__DATA_SYMBOLS} bytes"
            raise ValueError(msg)

        padded_data = b"\x00" * (self.__DATA_SYMBOLS - len(data)) + data
        array_data = [int(x) for x in padded_data]
        encoded = rs.rs_encode_msg(array_data, 8, gen=self.__gen)
        eccpre = encoded[self.__DATA_SYMBOLS :]

        return self.__10bit_ecc_to_bytes(eccpre)

    @property
    def size(self) -> int:
        """Number of ECC bytes per chunk."""
        return 10
