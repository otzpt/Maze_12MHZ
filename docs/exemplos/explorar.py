# Explorar um labirinto de quadrados, como no RoboCupJunior Rescue Maze.
#
# Ideia: o robô só conhece os quadrados onde já esteve. Em cada passo vai
# para o quadrado por visitar mais próximo (procura em largura sobre o mapa
# que já conhece). Quando não sobra nenhum, volta à partida.
#
# Funciona em MicroPython e em Python normal. O robô real tem de dar as
# quatro funções da classe Robo; aqui em baixo há um robô simulado para testar.

N, E, S, O = 0, 1, 2, 3          # direções absolutas: norte, este, sul, oeste
DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)
NOMES = ("norte", "este", "sul", "oeste")


def vizinho(q, d):
    return (q[0] + DX[d], q[1] + DY[d])


class Mapa:
    def __init__(self):
        self.paredes = {}        # (x, y) -> [n, e, s, o], True onde há parede
        self.buracos = set()     # quadrados pretos já descobertos

    def abertos(self, q):
        """Direções e vizinhos para onde se pode ir a partir de q."""
        for d in range(4):
            if not self.paredes[q][d]:
                v = vizinho(q, d)
                if v not in self.buracos:
                    yield d, v


def procurar(mapa, inicio, chegou):
    """Procura em largura pelos quadrados conhecidos.
    Devolve a lista de direções até ao primeiro quadrado onde chegou(q) é
    verdade, ou None se não houver nenhum."""
    fila = [inicio]
    veio = {inicio: None}        # quadrado -> (anterior, direção)
    i = 0
    while i < len(fila):
        q = fila[i]
        i += 1
        if chegou(q):
            passos = []
            while veio[q] is not None:
                q, d = veio[q]
                passos.append(d)
            passos.reverse()
            return passos
        if q not in mapa.paredes:
            continue             # ainda não visitado: não sabemos as paredes
        for d, v in mapa.abertos(q):
            if v not in veio:
                veio[v] = (q, d)
                fila.append(v)
    return None


def explorar(robo, partida=(0, 0)):
    mapa = Mapa()
    atual = partida
    while True:
        mapa.paredes[atual] = robo.ler_paredes()
        rota = procurar(mapa, atual, lambda q: q not in mapa.paredes)
        if rota is None:
            break                # nada mais por visitar
        for d in rota:
            destino = vizinho(atual, d)
            robo.andar(d)
            if robo.quadrado_preto():
                robo.recuar(d)   # volta ao quadrado anterior
                mapa.buracos.add(destino)
                break
            atual = destino
    # volta à partida pelo caminho mais curto conhecido
    for d in procurar(mapa, atual, lambda q: q == partida):
        robo.andar(d)
        atual = vizinho(atual, d)
    return mapa


class Robo:
    """O que o robô real tem de saber fazer."""
    def ler_paredes(self):       # [n, e, s, o] com True onde há parede
        raise NotImplementedError
    def andar(self, d):          # virar para d e avançar um quadrado (30 cm)
        raise NotImplementedError
    def quadrado_preto(self):    # sensor de cor por baixo do robô
        raise NotImplementedError
    def recuar(self, d):         # voltar ao quadrado de onde veio
        raise NotImplementedError


class RoboSimulado(Robo):
    """Um labirinto escrito em texto, para testar sem robô.
    '#' parede, '.' chão, 'P' quadrado preto. Cada quadrado ocupa uma célula
    ímpar da grelha."""
    def __init__(self, desenho, partida):
        self.g = [list(l) for l in desenho]
        self.q = partida
        self.passos = 0

    def _celula(self, q):
        return self.g[2 * q[1] + 1][2 * q[0] + 1]

    def ler_paredes(self):
        x, y = self.q
        cx, cy = 2 * x + 1, 2 * y + 1
        return [self.g[cy + DY[d]][cx + DX[d]] == "#" for d in range(4)]

    def andar(self, d):
        assert not self.ler_paredes()[d], "bateu numa parede"
        self.q = vizinho(self.q, d)
        self.passos += 1

    def quadrado_preto(self):
        return self._celula(self.q) == "P"

    def recuar(self, d):
        self.q = vizinho(self.q, (d + 2) % 4)
        self.passos += 1


if __name__ == "__main__":
    LABIRINTO = [
        "#########",
        "#. . .#.#",
        "# ### # #",
        "#.#P . .#",
        "# # ### #",
        "#. .#. .#",
        "#########",
    ]
    robo = RoboSimulado(LABIRINTO, (0, 0))
    mapa = explorar(robo, (0, 0))
    livres = sum(1 for linha in LABIRINTO[1::2] for c in linha[1::2] if c == ".")
    assert len(mapa.paredes) == livres, (len(mapa.paredes), livres)
    assert mapa.buracos == {(1, 1)}
    assert robo.q == (0, 0)
    print("visitados:", len(mapa.paredes), "de", livres, "| buracos:", sorted(mapa.buracos), "| passos:", robo.passos)
