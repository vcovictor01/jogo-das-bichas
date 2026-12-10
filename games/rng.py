"""Geradores pseudoaleatorios (padrao Strategy) ligados a jogo_rng.algoritmo_seed."""

from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import hmac
import os
import random
import secrets
from typing import Sequence, TypeVar

T = TypeVar("T")


class GeradorAleatorio(ABC):
    """Interface Strategy para os geradores aleatorios dos jogos."""

    nome_algoritmo: str

    @abstractmethod
    def random_float(self) -> float:
        """Retorna um numero uniforme no intervalo [0.0, 1.0)."""

    def randint(self, a: int, b: int) -> int:
        """Retorna inteiro uniforme no intervalo fechado [a, b]."""
        if b < a:
            raise ValueError("Limite superior deve ser >= limite inferior")
        span = b - a + 1
        return a + int(self.random_float() * span)

    def choice(self, seq: Sequence[T]) -> T:
        """Escolhe um elemento uniforme de uma sequencia nao vazia."""
        if not seq:
            raise ValueError("Sequencia vazia")
        return seq[self.randint(0, len(seq) - 1)]


class MersenneTwisterRNG(GeradorAleatorio):
    """Mersenne Twister baseado em random.Random."""

    nome_algoritmo = "Mersenne Twister"

    def __init__(self, seed: int | str | None = None) -> None:
        self._rng = random.Random(seed)

    def random_float(self) -> float:
        return self._rng.random()

    def randint(self, a: int, b: int) -> int:
        return self._rng.randint(a, b)


class HMACSHA256RNG(GeradorAleatorio):
    """Gerador 'provably fair' com server_seed + client_seed + nonce."""

    nome_algoritmo = "HMAC-SHA256"

    def __init__(
        self,
        server_seed: str | None = None,
        client_seed: str | None = None,
        nonce: int = 0,
    ) -> None:
        self.server_seed = server_seed or secrets.token_hex(32)
        self.client_seed = client_seed or "jogo_das_bichas_client"
        self.nonce = nonce

    @property
    def server_seed_hash(self) -> str:
        return hashlib.sha256(self.server_seed.encode("utf-8")).hexdigest()

    def random_float(self) -> float:
        msg = f"{self.client_seed}:{self.nonce}".encode("utf-8")
        digest = hmac.new(self.server_seed.encode("utf-8"), msg, hashlib.sha256).digest()
        self.nonce += 1
        valor = int.from_bytes(digest[:8], "big")
        return valor / float(1 << 64)


class ChaCha20RNG(GeradorAleatorio):
    """Gerador criptografico baseado em os.urandom/SystemRandom (ou seed deterministica em testes)."""

    nome_algoritmo = "ChaCha20"

    def __init__(self, seed: int | bytes | None = None) -> None:
        self._det_key: bytes | None = None
        self._counter = 0
        self._buf = bytearray()
        self._pos = 0
        if seed is not None:
            raw = str(seed).encode("utf-8") if not isinstance(seed, bytes) else seed
            self._det_key = hashlib.sha256(raw).digest()
        else:
            self._sys = secrets.SystemRandom()

    def _refill(self) -> None:
        if self._det_key is not None:
            blocos = []
            for _ in range(64):
                bloco = hashlib.blake2b(
                    self._det_key + self._counter.to_bytes(8, "little"),
                    digest_size=64,
                ).digest()
                self._counter += 1
                blocos.append(bloco)
            self._buf = bytearray(b"".join(blocos))
        else:
            self._buf = bytearray(os.urandom(4096))
        self._pos = 0

    def random_float(self) -> float:
        if self._det_key is None:
            # Em lote ou direto via buffer de os.urandom para alta performance
            if self._pos + 8 > len(self._buf):
                self._refill()
            valor = int.from_bytes(self._buf[self._pos : self._pos + 8], "big")
            self._pos += 8
            return valor / float(1 << 64)
        if self._pos + 8 > len(self._buf):
            self._refill()
        valor = int.from_bytes(self._buf[self._pos : self._pos + 8], "big")
        self._pos += 8
        return valor / float(1 << 64)


class Xoshiro256RNG(GeradorAleatorio):
    """Implementacao compacta de Xoshiro256** (64 bits)."""

    nome_algoritmo = "Xoshiro256"
    _MASK = (1 << 64) - 1

    def __init__(self, seed: int | str | None = None) -> None:
        if seed is None:
            s = secrets.randbits(64)
        elif isinstance(seed, str):
            s = int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest()[:8], "big")
        else:
            s = int(seed) & self._MASK
        self._s = [self._splitmix64(s := (s + 0x9E3779B97F4A7C15) & self._MASK) for _ in range(4)]

    @classmethod
    def _splitmix64(cls, x: int) -> int:
        z = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9 & cls._MASK
        z = (z ^ (z >> 27)) * 0x94D049BB133111EB & cls._MASK
        return (z ^ (z >> 31)) & cls._MASK

    @classmethod
    def _rotl(cls, x: int, k: int) -> int:
        return ((x << k) | (x >> (64 - k))) & cls._MASK

    def next_u64(self) -> int:
        s = self._s
        result = (self._rotl((s[1] * 5) & self._MASK, 7) * 9) & self._MASK
        t = (s[1] << 17) & self._MASK
        s[2] ^= s[0]
        s[3] ^= s[1]
        s[1] ^= s[2]
        s[0] ^= s[3]
        s[2] ^= t
        s[3] = self._rotl(s[3], 45)
        return result

    def random_float(self) -> float:
        return (self.next_u64() >> 11) * (1.0 / (1 << 53))


def criar_gerador(algoritmo_seed: str, seed: int | str | None = None) -> GeradorAleatorio:
    """Fabrica de geradores conforme a coluna jogo_rng.algoritmo_seed."""
    chave = (algoritmo_seed or "").strip().lower()
    if "mersenne" in chave:
        return MersenneTwisterRNG(seed=seed)
    if "hmac" in chave:
        if seed is not None:
            return HMACSHA256RNG(server_seed=str(seed))
        return HMACSHA256RNG()
    if "chacha" in chave:
        return ChaCha20RNG(seed=seed)
    if "xoshiro" in chave:
        return Xoshiro256RNG(seed=seed)
    return MersenneTwisterRNG(seed=seed)
