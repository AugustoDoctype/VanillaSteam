
from time import monotonic
from collections import OrderedDict


class TTLCache:
    def __init__(self, ttl=300, maxsize=500):
        self.ttl = ttl
        self.maxsize = maxsize
        self._dados = OrderedDict()

    def get(self, chave):
        if chave not in self._dados:
            return None

        valor, expiracao = self._dados[chave]

        if monotonic() >= expiracao:
            del self._dados[chave]
            return None

        self._dados.move_to_end(chave)
        return valor

    def set(self, chave, valor):
        if valor is None:
            return

        expiracao = monotonic() + self.ttl

        self._dados[chave] = (valor, expiracao)
        self._dados.move_to_end(chave)

        while len(self._dados) > self.maxsize:
            self._dados.popitem(last=False)

    def delete(self, chave):
        self._dados.pop(chave, None)

    def clear(self):
        self._dados.clear()


cache_steam = TTLCache(ttl=300, maxsize=500)
cache_cheapshark = TTLCache(ttl=300, maxsize=200)
cache_currency = TTLCache(ttl=900, maxsize=10)
