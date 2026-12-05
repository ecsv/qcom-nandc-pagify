# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Sven Eckelmann <sven@narfation.org>

"""NAND page (data + OOB) in the qcom,nandc format."""

import math

from .chunk import Chunk
from .ecc import EccBch, EccRs, EccType

__all__ = [
    "Page",
]


class Page:
    """NAND page which is split in chunks with their own ECC."""

    __data = None  # type: bytes
    __ecc_codec = None  # type: EccMeta

    def __init__(
        self,
        page_size: int = 2048,
        oob_size: int = 64,
        widebus: bool = False,
        ecc: EccType = EccType.BCH4,
    ) -> None:
        """Select the page layout.

        Raises ValueError when the chunks with the selected ECC don't fit in
        page_size + oob_size.
        """
        self.__page_size = page_size
        self.__oob_size = oob_size
        self.__widebus = widebus
        self.__ecc = ecc

        if self.__ecc in (EccType.RS, EccType.RS_SBL):
            self.__ecc_codec = EccRs()
        elif self.__ecc == EccType.BCH4:
            self.__ecc_codec = EccBch(4)
        elif self.__ecc == EccType.BCH8:
            self.__ecc_codec = EccBch(8)
        else:
            msg = "ecc invalid"
            raise ValueError(msg)

        self.__chunk = Chunk(
            self.__ecc_codec,
            ecc=self.__ecc,
            page_size=self.__page_size,
            widebus=self.__widebus,
        )

        no_chunks = math.ceil(self.__page_size / self.__chunk.data_size)
        required_size = no_chunks * self.__chunk.size
        if required_size > self.__page_size + self.__oob_size:
            msg = "ECC needs more than available OOB size"
            raise ValueError(msg)

    def program(self, data: bytes) -> bytes:
        """Build the page (data + OOB) for data and return it.

        Data shorter than the page size is padded with 0x00.
        """
        if len(data) < self.__page_size:
            needed_padding = self.__page_size - len(data)
            data += b"\x00" * needed_padding

        self.__data = self.__prepare_qca_page(data)

        return self.__data

    def __prepare_qca_page(self, data: bytes) -> bytes:
        page_parts = []

        # split data in smaller portions and convert it to chunks
        page_size = 0
        for i in range(0, len(data), self.__chunk.data_size):
            chunk_data = data[i : i + self.__chunk.data_size]
            self.__chunk.program(chunk_data)
            page_parts.append(self.__chunk.data)
            page_size += self.__chunk.size

        # ensure that the page is completely filled
        if page_size < self.__page_size + self.__oob_size:
            needed_padding = self.__page_size + self.__oob_size - page_size
            page_parts.append(b"\xff" * needed_padding)

        return b"".join(page_parts)

    @property
    def data(self) -> bytes:
        """Page created by the last program()."""
        return self.__data
