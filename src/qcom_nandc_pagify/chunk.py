# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Sven Eckelmann <sven@narfation.org>

"""Chunk (codeword) of a page in the qcom,nandc format."""

from .ecc import EccMeta, EccType

__all__ = [
    "Chunk",
]


class Chunk:
    """Part of a page with data, bad block marker, ECC and padding."""

    __data = None  # type: bytes
    __ecc_codec = None  # type: EccMeta

    def __init__(
        self,
        ecc_codec: EccMeta,
        ecc: EccType = EccType.BCH4,
        page_size: int = 2048,
        widebus: bool = False,
    ) -> None:
        """Select the chunk layout.

        ecc_codec calculates the ECC bytes and must match ecc. page_size and
        widebus define the position and size of the bad block marker.
        """
        self.__ecc = ecc
        self.__ecc_codec = ecc_codec
        self.__widebus = widebus

        if self.__widebus:
            self.__bbm_size = 2
        else:
            self.__bbm_size = 1

        if self.__ecc == EccType.RS:
            self.__data_size = 516
            self.__oob_per_chunk = 12
        elif self.__ecc == EccType.RS_SBL:
            self.__data_size = 512
            self.__oob_per_chunk = 16
        elif self.__ecc == EccType.BCH4:
            self.__data_size = 516
            self.__oob_per_chunk = 12
        elif self.__ecc == EccType.BCH8:
            self.__data_size = 516
            self.__oob_per_chunk = 16
        else:
            msg = "ecc invalid"
            raise ValueError(msg)

        self.__bbm_pos = page_size % self.size

    def program(self, data: bytes) -> bytes:
        """Build the chunk for data and return it.

        Data shorter than data_size is padded with 0xff.
        """
        # read a full data portion and add necessary padding
        if len(data) < self.__data_size:
            needed_padding = self.__data_size - len(data)
            data += b"\xff" * needed_padding

        self.__data = self.__prepare_qca_chunk(data)

        return self.__data

    def __prepare_qca_chunk(self, data: bytes) -> bytes:
        ecc = self.__ecc_codec.encode(data)

        chunk_parts = [
            data[0 : self.__bbm_pos],
            b"\xff" * self.__bbm_size,
            data[self.__bbm_pos : self.__data_size],
            ecc,
            b"\xff" * (self.__oob_per_chunk - len(ecc) - self.__bbm_size),
        ]

        return b"".join(chunk_parts)

    @property
    def data(self) -> bytes:
        """Chunk created by the last program()."""
        return self.__data

    @property
    def size(self) -> int:
        """Size of a chunk in bytes (data + OOB)."""
        return self.__data_size + self.__oob_per_chunk

    @property
    def data_size(self) -> int:
        """Number of data bytes stored in a chunk."""
        return self.__data_size

    @property
    def oob_size(self) -> int:
        """Number of OOB bytes used by a chunk."""
        return self.__oob_per_chunk
